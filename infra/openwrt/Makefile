# WiFall Watch OpenWrt package Makefile (#86)
#
# Build from within an OpenWrt SDK:
#   git clone https://github.com/openwrt/openwrt.git
#   cd openwrt && ./scripts/feeds update -a && ./scripts/feeds install -a
#   cp -r <repo>/infra/openwrt package/wifallwatch-sensor
#   make package/wifallwatch-sensor/compile V=s
#
# The resulting .ipk is installable on any compatible router:
#   opkg install wifallwatch-sensor_1.0.0_mipsel_24kc.ipk

include $(TOPDIR)/rules.mk

PKG_NAME:=wifallwatch-sensor
PKG_VERSION:=1.0.0
PKG_RELEASE:=1
PKG_LICENSE:=MIT

PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk

define Package/wifallwatch-sensor
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=WiFall Watch — privacy-first elderly fall detection sensor
  URL:=https://github.com/leonardogouvea/ai-hackathon
  DEPENDS:=+python3 +python3-numpy +ath9k-htc-firmware
endef

define Package/wifallwatch-sensor/description
  Runs the WiFall Watch fall detection model on the router itself.
  Captures WiFi CSI via the ath9k or mt76 driver, runs the CNN-LSTM
  inference locally, and forwards alerts to the caregiver app.
  Zero cloud dependency. Zero cameras. Zero wearables.
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
	$(CP) ./src/* $(PKG_BUILD_DIR)/
endef

define Build/Compile
	# Pure Python — no compilation needed
endef

define Package/wifallwatch-sensor/install
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/main.py $(1)/usr/bin/wifallwatch-sensor

	$(INSTALL_DIR) $(1)/usr/lib/wifallwatch
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/csi_capture.py $(1)/usr/lib/wifallwatch/
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/alert_client.py $(1)/usr/lib/wifallwatch/

	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/wifallwatch-sensor $(1)/etc/init.d/wifallwatch-sensor

	$(INSTALL_DIR) $(1)/etc/config
	$(INSTALL_DATA) ./files/wifallwatch.config $(1)/etc/config/wifallwatch

	$(INSTALL_DIR) $(1)/usr/share/wifallwatch
	# model.onnx installed separately by the auto-installer (#87)
endef

define Package/wifallwatch-sensor/postinst
#!/bin/sh
/etc/init.d/wifallwatch-sensor enable
echo "WiFall Watch sensor installed. Set your account token:"
echo "  uci set wifallwatch.main.account_token=<your-token>"
echo "  uci commit wifallwatch && /etc/init.d/wifallwatch-sensor start"
endef

$(eval $(call BuildPackage,wifallwatch-sensor))
