"""WiFall Watch — OpenWrt CSI capture module (#86).

Reads raw CSI frames from the router's WiFi chip via the ath9k or mt76 driver
debug interface, assembles them into 250-timestep windows at ~100 Hz, and
yields numpy arrays of shape (250, 90) ready for the inference pipeline.

Hardware requirements:
  - OpenWrt 21.02+ with ath9k or mt76 driver
  - CSI extraction patch applied to the driver (see infra/openwrt/README.md)
  - Interface in monitor mode: `iw dev wlan0 set type monitor`

The CSI debug interface exposes frames at /sys/kernel/debug/ieee80211/phy0/ath9k/
or via a netlink socket depending on the driver patch used.
"""
import logging
import os
import struct
import time
from pathlib import Path
from typing import Generator

import numpy as np

logger = logging.getLogger(__name__)

WINDOW_SIZE = 250       # timesteps per inference window
N_SUBCARRIERS = 30      # after PCA (server-side); raw is 56 for ath9k, varies for mt76
SAMPLE_RATE_HZ = 100    # target capture rate

# ath9k CSI debug path (applied with the Atheros CSI Tool kernel patch)
_ATH9K_CSI_PATH = Path("/sys/kernel/debug/ieee80211/phy0/ath9k/csi_dump")
# mt76 exposes CSI via a different path (depends on patch version)
_MT76_CSI_PATH = Path("/sys/kernel/debug/ieee80211/phy0/mt76/csi")


class CSICapture:
    """Reads CSI frames from the router's WiFi driver and yields windows."""

    def __init__(self, interface: str = "wlan0", simulation: bool = False):
        self._interface = interface
        self._simulation = simulation
        self._driver = self._detect_driver()

    def _detect_driver(self) -> str:
        """Detect which WiFi driver is in use."""
        if _ATH9K_CSI_PATH.parent.exists():
            return "ath9k"
        if _MT76_CSI_PATH.parent.exists():
            return "mt76"
        if self._simulation:
            return "simulation"
        raise RuntimeError(
            "No CSI-capable driver found. "
            "Ensure ath9k or mt76 CSI patch is applied and the interface is in monitor mode."
        )

    def capture_windows(self) -> Generator[np.ndarray, None, None]:
        """Yield CSI windows of shape (250, 90) continuously."""
        if self._simulation:
            yield from self._simulate_windows()
        elif self._driver == "ath9k":
            yield from self._capture_ath9k()
        else:
            yield from self._capture_mt76()

    def _capture_ath9k(self) -> Generator[np.ndarray, None, None]:
        """Read CSI frames from the ath9k debug interface.

        The Atheros CSI Tool patch writes one CSI record per packet to the
        debug file. Each record is a binary struct with:
          - 4 bytes: timestamp (microseconds)
          - 4 bytes: RSSI
          - 224 bytes: 56 complex subcarriers × 2 bytes (I + Q per subcarrier)
        """
        buffer: list[np.ndarray] = []
        with open(_ATH9K_CSI_PATH, "rb") as f:
            while True:
                raw = f.read(232)
                if len(raw) < 232:
                    time.sleep(0.001)
                    continue

                _ts, _rssi = struct.unpack_from("<II", raw, 0)
                iq = np.frombuffer(raw[8:], dtype=np.int8).reshape(56, 4)
                amplitude = np.sqrt(iq[:, 0].astype(float)**2 + iq[:, 1].astype(float)**2)
                # Repeat across 3 virtual antennas (single-antenna router fallback)
                frame = np.tile(amplitude, 3)[:90]  # shape: (90,) — padded to 90 channels

                buffer.append(frame)
                if len(buffer) == WINDOW_SIZE:
                    yield np.stack(buffer)  # (250, 90)
                    buffer = buffer[WINDOW_SIZE // 2:]  # 50% overlap sliding window

    def _capture_mt76(self) -> Generator[np.ndarray, None, None]:
        """Read CSI frames from the mt76 debug interface (partial support)."""
        # mt76 CSI format varies by patch version; this targets the most common one
        buffer: list[np.ndarray] = []
        with open(_MT76_CSI_PATH, "rb") as f:
            while True:
                raw = f.read(180)
                if len(raw) < 180:
                    time.sleep(0.001)
                    continue

                amplitude = np.frombuffer(raw, dtype=np.uint16).astype(float)[:90]
                buffer.append(amplitude)
                if len(buffer) == WINDOW_SIZE:
                    yield np.stack(buffer)
                    buffer = buffer[WINDOW_SIZE // 2:]

    def _simulate_windows(self) -> Generator[np.ndarray, None, None]:
        """Generate synthetic CSI windows for testing without hardware.

        Generates realistic-looking random CSI data at the correct rate.
        Used in demo_mode and for unit tests.
        """
        logger.warning("[csi_capture] simulation mode — no real CSI hardware")
        interval = 1.0 / SAMPLE_RATE_HZ
        buffer: list[np.ndarray] = []
        while True:
            # Simulate CSI amplitude: correlated noise around realistic values (10–30 dB)
            frame = np.random.normal(loc=20.0, scale=3.0, size=90).clip(0, 50)
            buffer.append(frame)
            if len(buffer) == WINDOW_SIZE:
                yield np.stack(buffer)
                buffer = buffer[WINDOW_SIZE // 2:]
            time.sleep(interval)
