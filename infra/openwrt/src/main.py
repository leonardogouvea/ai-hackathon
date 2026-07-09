"""WiFall Watch OpenWrt sensor — entry point (#86).

Runs on the router itself: captures CSI → runs inference → forwards events.

Usage (on the router, after opkg install wifallwatch-sensor):
    wifallwatch-sensor [--simulation] [--interface wlan0]

Environment variables (set via UCI or /etc/wifallwatch/config):
    WIFALLWATCH_API_URL       default: https://api.wifallwatch.com
    WIFALLWATCH_ACCOUNT_TOKEN required: account token from the app
"""
import argparse
import logging
import os
import sys
import uuid
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("wifallwatch")


def main() -> None:
    parser = argparse.ArgumentParser(description="WiFall Watch sensor daemon")
    parser.add_argument("--simulation", action="store_true",
                        help="Run in simulation mode without real CSI hardware")
    parser.add_argument("--interface", default="wlan0", help="WiFi interface to monitor")
    parser.add_argument("--api-url", default=os.getenv("WIFALLWATCH_API_URL", "https://api.wifallwatch.com"))
    parser.add_argument("--token", default=os.getenv("WIFALLWATCH_ACCOUNT_TOKEN", ""))
    args = parser.parse_args()

    if not args.token and not args.simulation:
        logger.error("WIFALLWATCH_ACCOUNT_TOKEN is required. Set it via 'uci set wifallwatch.main.account_token=<token>'")
        sys.exit(1)

    try:
        import numpy as np
        import onnxruntime as ort
    except ImportError as e:
        logger.error("Missing dependency: %s. Run: opkg install python3-numpy python3-onnxruntime", e)
        sys.exit(1)

    from csi_capture import CSICapture
    from alert_client import AlertClient, SensorEvent

    # Load ONNX model (lighter than TorchScript for MIPS/ARM routers)
    model_path = os.getenv("WIFALLWATCH_MODEL_PATH", "/usr/share/wifallwatch/model.onnx")
    if not os.path.exists(model_path):
        logger.error("Model not found at %s", model_path)
        sys.exit(1)

    session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    labels = ["bed", "fall", "pickup", "run", "sitdown", "standup", "walk"]

    capture = CSICapture(interface=args.interface, simulation=args.simulation)
    client = AlertClient(api_base=args.api_url, token=args.token)
    session_id = str(uuid.uuid4())

    logger.info("WiFall Watch sensor started (mode=%s interface=%s api=%s)",
                "simulation" if args.simulation else "live", args.interface, args.api_url)

    immobility_start: float | None = None
    last_class: str | None = None

    for window in capture.capture_windows():
        # Normalise + flatten for ONNX (preprocessing baked into export)
        x = window.astype("float32")[None]          # (1, 250, 90)
        logits = session.run(None, {input_name: x})[0]

        import numpy as np
        probs = _softmax(logits[0])
        label_idx = int(probs.argmax())
        activity_class = labels[label_idx]
        confidence = float(probs[label_idx])

        # Track immobility
        if activity_class in ("fall", "lying"):
            if last_class not in ("fall", "lying"):
                immobility_start = _now_s()
            immobility_s = _now_s() - (immobility_start or _now_s())
        else:
            immobility_start = None
            immobility_s = None

        last_class = activity_class

        event = SensorEvent(
            activity_class=activity_class,
            confidence=round(confidence, 4),
            immobility_duration_seconds=round(immobility_s, 1) if immobility_s else None,
            session_id=session_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        client.send_event(event)
        logger.debug("[sensor] %s conf=%.3f immobility=%s", activity_class, confidence, immobility_s)


def _softmax(x):
    import numpy as np
    e = np.exp(x - x.max())
    return e / e.sum()


def _now_s() -> float:
    import time
    return time.monotonic()


if __name__ == "__main__":
    main()
