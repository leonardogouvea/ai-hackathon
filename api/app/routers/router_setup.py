"""Router setup endpoints (#85 + #87).

POST /router/check   — check if the customer's router supports native install
POST /router/install — install WiFall Watch sensor on a compatible router (SSE)
"""
import asyncio
import json
import logging
from typing import Literal

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.services.router_compat import check_compatibility

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/router", tags=["router-setup"])

# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class RouterCheckRequest(BaseModel):
    model: str


class RouterCheckResponse(BaseModel):
    compatible: bool
    model_input: str
    chipset: str | None
    csi_driver: str | None
    openwrt_url: str | None
    reason: str
    action: Literal["install", "buy_hub"]
    hub_recommended: bool
    notes: list[str] = []


class RouterInstallRequest(BaseModel):
    router_ip: str
    router_user: str = "root"
    router_password: str
    account_token: str
    demo_mode: bool = False   # True → simulate install without real SSH


# ---------------------------------------------------------------------------
# POST /router/check
# ---------------------------------------------------------------------------

@router.post("/check", response_model=RouterCheckResponse)
async def router_check(body: RouterCheckRequest):
    """Check if a router model is compatible with native WiFall Watch installation."""
    result = check_compatibility(body.model)
    return RouterCheckResponse(
        compatible=result.compatible,
        model_input=result.model_input,
        chipset=result.chipset,
        csi_driver=result.csi_driver,
        openwrt_url=result.openwrt_url,
        reason=result.reason,
        action=result.action,
        hub_recommended=result.hub_recommended,
        notes=result.notes,
    )


# ---------------------------------------------------------------------------
# POST /router/install  (returns SSE progress stream)
# ---------------------------------------------------------------------------

_INSTALL_STEPS = [
    "Connecting to router via SSH...",
    "Updating package lists (opkg update)...",
    "Installing WiFall Watch sensor package...",
    "Configuring account token...",
    "Running CSI capture self-test...",
]


@router.post("/install")
async def router_install(body: RouterInstallRequest):
    """Install WiFall Watch on a compatible router.

    Returns a Server-Sent Events stream with per-step progress.
    Use fetch() with a ReadableStream on the client side (EventSource only supports GET).

    If demo_mode=true or router_ip='demo', simulates the installation without SSH.
    """
    return StreamingResponse(
        _install_generator(body),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _install_generator(body: RouterInstallRequest):
    is_demo = body.demo_mode or body.router_ip.lower() in ("demo", "localhost", "127.0.0.1")

    if is_demo:
        async for event in _simulate_install(body):
            yield event
    else:
        async for event in _real_install(body):
            yield event


async def _simulate_install(body: RouterInstallRequest):
    """Simulated install for demo purposes — no real SSH connection."""
    logger.info("[router/install] demo mode for %s", body.router_ip)
    total = len(_INSTALL_STEPS)

    for i, message in enumerate(_INSTALL_STEPS, start=1):
        yield _sse({"type": "step", "step": i, "total": total, "message": message, "status": "running"})
        await asyncio.sleep(1.2)
        yield _sse({"type": "step", "step": i, "total": total, "message": message, "status": "done"})

    yield _sse({
        "type": "done",
        "success": True,
        "message": "WiFall Watch sensor installed and active. Monitoring has started.",
        "sensor_version": "1.0.0",
    })


async def _real_install(body: RouterInstallRequest):
    """Attempt real SSH installation. Falls back to error event on failure."""
    try:
        import paramiko  # optional dep — only needed for real installs
    except ImportError:
        yield _sse({
            "type": "error",
            "message": "SSH client not available on this server. Use demo_mode=true to test the flow.",
        })
        return

    total = len(_INSTALL_STEPS)
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        # Step 1 — connect
        yield _sse({"type": "step", "step": 1, "total": total, "message": _INSTALL_STEPS[0], "status": "running"})
        client.connect(
            hostname=body.router_ip,
            username=body.router_user,
            password=body.router_password,
            timeout=10,
            look_for_keys=False,
            allow_agent=False,
        )
        yield _sse({"type": "step", "step": 1, "total": total, "message": _INSTALL_STEPS[0], "status": "done"})

        # Steps 2–5 — opkg commands
        commands = [
            "opkg update",
            "opkg install wifallwatch-sensor",
            f"uci set wifallwatch.main.account_token='{body.account_token}' && uci commit wifallwatch",
            "/etc/init.d/wifallwatch start && /etc/init.d/wifallwatch enable && wifallwatch-test",
        ]
        for step_idx, (message, command) in enumerate(zip(_INSTALL_STEPS[1:], commands), start=2):
            yield _sse({"type": "step", "step": step_idx, "total": total, "message": message, "status": "running"})
            _, stdout, stderr = client.exec_command(command, timeout=60)
            exit_code = stdout.channel.recv_exit_status()
            if exit_code != 0:
                error_output = stderr.read().decode().strip()
                yield _sse({"type": "error", "step": step_idx, "message": f"Command failed: {error_output}"})
                return
            yield _sse({"type": "step", "step": step_idx, "total": total, "message": message, "status": "done"})

        yield _sse({
            "type": "done",
            "success": True,
            "message": "WiFall Watch sensor installed and active. Monitoring has started.",
            "sensor_version": "1.0.0",
        })

    except Exception as exc:
        logger.exception("[router/install] SSH install failed: %s", exc)
        yield _sse({"type": "error", "message": f"Installation failed: {exc}"})
    finally:
        client.close()


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"
