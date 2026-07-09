"""Router compatibility detection service (#85).

Checks whether a customer's existing router can run the WiFall Watch sensor
natively (OpenWrt + CSI-capable WiFi chipset), or whether the WiFall Watch Hub
is recommended instead.

CSI extraction requires a WiFi chipset with a driver that exposes raw CSI data.
Confirmed working drivers: ath9k (Qualcomm Atheros), mt76 (MediaTek, partial).
Broadcom-based routers (most ISP-provided and consumer Asus/Netgear models) are
not supported — their drivers are closed-source and do not expose CSI.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Compatibility database
# Keys are lowercase, whitespace-normalised model name fragments.
# ---------------------------------------------------------------------------
_COMPATIBLE: list[dict] = [
    # ── Qualcomm Atheros (ath9k) ───────────────────────────────────────────
    {
        "patterns": ["archer c7", "archer c5"],
        "chipset": "Qualcomm Atheros AR9344 + AR9580",
        "csi_driver": "ath9k",
        "openwrt_url": "https://openwrt.org/toh/tp-link/archer-c7",
    },
    {
        "patterns": ["wr1043nd", "wr1043n"],
        "chipset": "Qualcomm Atheros AR9132",
        "csi_driver": "ath9k",
        "openwrt_url": "https://openwrt.org/toh/tp-link/tl-wr1043nd",
    },
    {
        "patterns": ["wndr3700", "wndr3800"],
        "chipset": "Qualcomm Atheros AR7161",
        "csi_driver": "ath9k",
        "openwrt_url": "https://openwrt.org/toh/netgear/wndr3700",
    },
    {
        "patterns": ["gl-ar750", "gl ar750", "slate"],
        "chipset": "Qualcomm Atheros QCA9531 + QCA9887",
        "csi_driver": "ath9k",
        "openwrt_url": "https://openwrt.org/toh/gl.inet/gl-ar750",
    },
    {
        "patterns": ["gl-ar300m", "gl ar300m", "shadow"],
        "chipset": "Qualcomm Atheros QCA9531",
        "csi_driver": "ath9k",
        "openwrt_url": "https://openwrt.org/toh/gl.inet/gl-ar300m",
    },
    {
        "patterns": ["wr841nd", "wr841n"],
        "chipset": "Qualcomm Atheros AR9341",
        "csi_driver": "ath9k",
        "openwrt_url": "https://openwrt.org/toh/tp-link/tl-wr841nd",
    },
    {
        "patterns": ["dir-825", "dir-615"],
        "chipset": "Qualcomm Atheros AR7161",
        "csi_driver": "ath9k",
        "openwrt_url": "https://openwrt.org/toh/d-link/dir-825",
    },
    # ── MediaTek (mt76, partial CSI support) ──────────────────────────────
    {
        "patterns": ["gl-mt1300", "beryl"],
        "chipset": "MediaTek MT7621 + MT7615",
        "csi_driver": "mt76",
        "openwrt_url": "https://openwrt.org/toh/gl.inet/gl-mt1300",
    },
    {
        "patterns": ["archer ax23", "archer ax20"],
        "chipset": "MediaTek MT7621 + MT7905",
        "csi_driver": "mt76",
        "openwrt_url": "https://openwrt.org/toh/tp-link/archer_ax23",
    },
]

_INCOMPATIBLE_PATTERNS: list[str] = [
    # Broadcom — closed-source drivers, no CSI
    "rt-ac", "rt-n", "dsl-ac", "gt-ax",   # Asus Broadcom
    "r7000", "r8000", "r6400", "r6700",   # Netgear Broadcom
    "ea", "wrt",                           # Linksys Broadcom (most models)
    "orbi",                                # Netgear Orbi — mesh, no CSI
    "deco",                                # TP-Link Deco — mesh, no CSI
    "eero", "velop",                       # ISP/mesh — closed firmware
]


@dataclass
class CompatibilityResult:
    compatible: bool
    model_input: str
    chipset: str | None
    csi_driver: str | None
    openwrt_url: str | None
    reason: str
    action: str          # "install" | "buy_hub"
    hub_recommended: bool
    notes: list[str] = field(default_factory=list)


def check_compatibility(model: str) -> CompatibilityResult:
    """Check whether a router model supports WiFall Watch native installation."""
    normalised = _normalise(model)

    # 1. Check confirmed-compatible list
    for entry in _COMPATIBLE:
        if any(p in normalised for p in entry["patterns"]):
            return CompatibilityResult(
                compatible=True,
                model_input=model,
                chipset=entry["chipset"],
                csi_driver=entry["csi_driver"],
                openwrt_url=entry["openwrt_url"],
                reason=(
                    f"OpenWrt-compatible router with CSI-capable "
                    f"{entry['chipset']} chipset ({entry['csi_driver']} driver)"
                ),
                action="install",
                hub_recommended=False,
            )

    # 2. Check known-incompatible patterns
    for pattern in _INCOMPATIBLE_PATTERNS:
        if pattern in normalised:
            return CompatibilityResult(
                compatible=False,
                model_input=model,
                chipset=None,
                csi_driver=None,
                openwrt_url=None,
                reason=(
                    "This router uses a Broadcom or closed-source chipset that does "
                    "not expose CSI data. The WiFall Watch Hub works with any router."
                ),
                action="buy_hub",
                hub_recommended=True,
                notes=["Broadcom drivers are closed-source and do not support CSI extraction."],
            )

    # 3. Unknown model — safe default: recommend Hub
    return CompatibilityResult(
        compatible=False,
        model_input=model,
        chipset=None,
        csi_driver=None,
        openwrt_url=None,
        reason=(
            "Router model not in the confirmed-compatible list. "
            "The WiFall Watch Hub is guaranteed to work with any router."
        ),
        action="buy_hub",
        hub_recommended=True,
        notes=[
            "If your router runs OpenWrt with an Atheros or MediaTek chipset, "
            "contact support — it may be compatible but not yet in our database."
        ],
    )


def _normalise(text: str) -> str:
    return re.sub(r"[\s\-_]+", " ", text.lower()).strip()
