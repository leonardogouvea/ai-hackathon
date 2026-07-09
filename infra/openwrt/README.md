# WiFall Watch — OpenWrt Sensor Package

Runs the fall detection model directly on a compatible router.
No extra hardware. No cloud dependency. Full privacy.

## Compatible hardware

| Router | Chipset | Driver | Notes |
|---|---|---|---|
| TP-Link Archer C7 v2 | QCA9344 + QCA9580 | ath9k | Recommended — widely available |
| GL.iNet GL-AR750 (Slate) | QCA9531 + QCA9887 | ath9k | Compact, travel-friendly |
| GL.iNet GL-AR300M (Shadow) | QCA9531 | ath9k | Budget option |
| Netgear WNDR3700 v1 | AR7161 | ath9k | Older but solid |
| TP-Link TL-WR1043ND v1/v2 | AR9132 | ath9k | Single-band, still works |
| GL.iNet GL-MT1300 (Beryl) | MT7621 + MT7615 | mt76 | Partial CSI support |

**Not compatible:** Asus RT-AC/RT-N series, Netgear R6/R7/R8 series, TP-Link Deco, Eero, Orbi — all use Broadcom or closed-source chipsets.

## Prerequisites

1. Router running **OpenWrt 21.02 or later**
2. ath9k CSI patch applied to the kernel (see [Atheros CSI Tool](https://github.com/xieyaxiongfly/Atheros-CSI-Tool))
3. WiFi interface in monitor mode:
   ```sh
   iw dev wlan0 set type monitor
   ip link set wlan0 up
   ```

## Installation (auto — recommended)

Use the WiFall Watch app. It installs everything automatically via `POST /router/install`.

## Installation (manual)

```sh
# On the router
opkg update
opkg install python3 python3-numpy

# Copy the .ipk built from this Makefile
opkg install wifallwatch-sensor_1.0.0_*.ipk

# Set your account token (from the WiFall Watch app → Settings → Account)
uci set wifallwatch.main.account_token=YOUR_TOKEN_HERE
uci commit wifallwatch

# Copy the ONNX model (exported from model/export_onnx.py)
scp model/exports/cnn_lstm.onnx root@192.168.1.1:/usr/share/wifallwatch/model.onnx

# Start the service
/etc/init.d/wifallwatch-sensor enable
/etc/init.d/wifallwatch-sensor start
```

## Building the package

Requires the OpenWrt SDK for your router's architecture (MIPS for most Atheros, ARM for MT7621).

```sh
# From the OpenWrt SDK root
cp -r <repo>/infra/openwrt package/wifallwatch-sensor
make package/wifallwatch-sensor/compile V=s
# Output: bin/packages/<arch>/base/wifallwatch-sensor_1.0.0_*.ipk
```

## How it works

```
Router WiFi chip
   │ CSI frames (ath9k debug interface)
   ▼
csi_capture.py
   │ (250, 90) windows at 100 Hz
   ▼
ONNX model (cnn_lstm.onnx, runs on CPU)
   │ activity_class + confidence
   ▼
alert_client.py
   │ POST /sensor/event
   ▼
WiFall Watch API → Gemma reasoning → caregiver alert
```

## Testing without hardware (simulation mode)

```sh
wifallwatch-sensor --simulation --token test123
```

Generates synthetic CSI data at the correct rate and forwards events to the API.
Useful for validating the network/API connection before deploying on real hardware.
