include $(TOPDIR)/rules.mk

PKG_NAME:=mqttsuite
PKG_VERSION:=$(or $(MQTTSUITE_PACKAGE_VERSION),$(shell cat "$(MQTTSUITE_SOURCE_DIR)/VERSION"))
PKG_RELEASE:=$(or $(MQTTSUITE_PACKAGE_RELEASE),1)
PKG_MAINTAINER:=Volker Christian <me@vchrist.at>
PKG_LICENSE:=GPL-3.0-or-later
PKG_LICENSE_FILES:=LICENSE
PKG_BUILD_DEPENDS:=nlohmannjson pcre2 snode.c $(if $(wildcard $(CURDIR)/../aisuite/Makefile),MQTTMCP_AGENT:aisuite)
PKG_BUILD_PARALLEL:=1

MQTTSUITE_APPS:=broker integrator bridge cli store mcp
MQTTSUITE_TRANSPORTS:=TCP_IPV4 TLS_IPV4 TCP_IPV6 TLS_IPV6 UNIX UNIX_TLS WS WSS
PKG_CONFIG_DEPENDS:=CONFIG_MQTTMCP_AGENT CONFIG_AISUITE_ENABLE_CODEX_FRONTEND_WEBSOCKET \
  CONFIG_AISUITE_ENABLE_ANTHROPIC $(foreach app,$(MQTTSUITE_APPS),CONFIG_PACKAGE_mqttsuite-$(app)) \
  $(foreach app,BROKER INTEGRATOR BRIDGE CLI STORE,$(foreach transport,$(MQTTSUITE_TRANSPORTS),CONFIG_MQTTSUITE_$(app)_$(transport)))
# In-source builds let lib/Log.h shadow SNode.C's public Log.h.
CMAKE_BINARY_SUBDIR:=openwrt-build
CMAKE_INSTALL:=1

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/cmake.mk

# The SDK remaps the build tree. Also remap __FILE__ in staged headers.
TARGET_CXXFLAGS+= -ffile-prefix-map=$(STAGING_DIR)=

# Drop unused links, including libatomic when the target provides native atomics.
TARGET_LDFLAGS+= -Wl,--as-needed
CMAKE_OPTIONS += -DBUILD_PACKAGING_TESTS=OFF -DBUILD_DEVELOPMENT_TESTS=OFF \
  -DCMAKE_SKIP_RPATH=FALSE -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY \
  -DCMAKE_CXX_STANDARD_LIBRARIES=-latomic $(call cmake_bool,CONFIG_MQTTMCP_AGENT,MQTTMCP_AGENT)
CMAKE_OPTIONS += $(foreach app,BROKER INTEGRATOR BRIDGE CLI STORE,$(foreach transport,$(MQTTSUITE_TRANSPORTS),-DCONFIG_MQTTSUITE_$(app)_$(transport)=$(if $(CONFIG_MQTTSUITE_$(app)_$(transport)),ON,OFF)))

# Use the frozen source checkout, including its submodules.
JSON_CMAKE_STAGE:=$(PKG_BUILD_DIR)/.ci/nlohmann_json
CMAKE_OPTIONS += -Dnlohmann_json_DIR="$(JSON_CMAKE_STAGE)/share/cmake/nlohmann_json"

define Build/Configure
	sh ./stage-nlohmann-json.sh "$(STAGING_DIR)" "$(JSON_CMAKE_STAGE)"
	$(call Build/Configure/Default)
	# The SDK may remove the cache immediately after compilation.
	$(if $(MQTTSUITE_PACKAGE_VERSION),$(INSTALL_DATA) "$(CMAKE_BINARY_DIR)/CMakeCache.txt" "$(TOPDIR)/tmp/mqttsuite.cache")
endef

define Build/Prepare
	test -d "$(MQTTSUITE_SOURCE_DIR)"
	mkdir -p "$(PKG_BUILD_DIR)"
	bash -o pipefail -c 'tar -C "$(MQTTSUITE_SOURCE_DIR)" --exclude=.git -cf - . | tar -C "$(PKG_BUILD_DIR)" -xf -'
endef

define Package/mqttsuite/Default
  SECTION:=net
  CATEGORY:=Network
  SUBMENU:=MQTTSuite
  URL:=https://github.com/SNodeC/mqttsuite
endef

define Package/mqttsuite/config
  source "$(CURDIR)/Config.in"
endef

# Dependency conditions must survive DUMP=1, where .config is not loaded.

define Package/mqttsuite-broker
  $(call Package/mqttsuite/Default)
  TITLE:=MQTT broker
  DEPENDS:=+libstdcpp +libgcc +libpcre2 +snodec-mqtt-server \
    +MQTTSUITE_BROKER_TCP_IPV4:snodec-net-in-stream-legacy \
    +MQTTSUITE_BROKER_TCP_IPV4:snodec-http-server-express-legacy-in \
    +MQTTSUITE_BROKER_TLS_IPV4:snodec-net-in-stream-tls \
    +MQTTSUITE_BROKER_TLS_IPV4:snodec-http-server-express-tls-in \
    +MQTTSUITE_BROKER_TCP_IPV6:snodec-net-in6-stream-legacy \
    +MQTTSUITE_BROKER_TCP_IPV6:snodec-http-server-express-legacy-in6 \
    +MQTTSUITE_BROKER_TLS_IPV6:snodec-net-in6-stream-tls \
    +MQTTSUITE_BROKER_TLS_IPV6:snodec-http-server-express-tls-in6 \
    +MQTTSUITE_BROKER_UNIX:snodec-net-un-stream-legacy \
    +MQTTSUITE_BROKER_UNIX:snodec-http-server-express-legacy-un \
    +MQTTSUITE_BROKER_UNIX_TLS:snodec-net-un-stream-tls \
    +MQTTSUITE_BROKER_UNIX_TLS:snodec-http-server-express-tls-un \
    +MQTTSUITE_BROKER_WS:snodec-mqtt-server-websocket \
    +MQTTSUITE_BROKER_WS:snodec-websocket-server \
    +MQTTSUITE_BROKER_WSS:snodec-mqtt-server-websocket
endef

define Package/mqttsuite-integrator
  $(call Package/mqttsuite/Default)
  TITLE:=MQTT integrator
  DEPENDS:=+libstdcpp +libgcc +libpcre2 +snodec-mqtt-client \
    +snodec-http-server-express-legacy-in \
    +snodec-http-server-express-tls-in \
    +MQTTSUITE_INTEGRATOR_TCP_IPV4:snodec-net-in-stream-legacy \
    +MQTTSUITE_INTEGRATOR_TLS_IPV4:snodec-net-in-stream-tls \
    +MQTTSUITE_INTEGRATOR_TCP_IPV6:snodec-net-in6-stream-legacy \
    +MQTTSUITE_INTEGRATOR_TLS_IPV6:snodec-net-in6-stream-tls \
    +MQTTSUITE_INTEGRATOR_UNIX:snodec-net-un-stream-legacy \
    +MQTTSUITE_INTEGRATOR_UNIX_TLS:snodec-net-un-stream-tls \
    +MQTTSUITE_INTEGRATOR_WS:snodec-mqtt-client-websocket \
    +MQTTSUITE_INTEGRATOR_WS:snodec-websocket-client \
    +MQTTSUITE_INTEGRATOR_WSS:snodec-mqtt-client-websocket
endef

define Package/mqttsuite-bridge
  $(call Package/mqttsuite/Default)
  TITLE:=MQTT bridge
  DEPENDS:=+libstdcpp +libgcc +libpcre2 +snodec-mqtt-client \
    +snodec-http-server-express-legacy-in \
    +snodec-http-server-express-tls-in \
    +MQTTSUITE_BRIDGE_TCP_IPV4:snodec-net-in-stream-legacy \
    +MQTTSUITE_BRIDGE_TLS_IPV4:snodec-net-in-stream-tls \
    +MQTTSUITE_BRIDGE_TCP_IPV6:snodec-net-in6-stream-legacy \
    +MQTTSUITE_BRIDGE_TLS_IPV6:snodec-net-in6-stream-tls \
    +MQTTSUITE_BRIDGE_UNIX:snodec-net-un-stream-legacy \
    +MQTTSUITE_BRIDGE_UNIX_TLS:snodec-net-un-stream-tls \
    +MQTTSUITE_BRIDGE_WS:snodec-mqtt-client-websocket \
    +MQTTSUITE_BRIDGE_WS:snodec-websocket-client \
    +MQTTSUITE_BRIDGE_WSS:snodec-mqtt-client-websocket
endef

define Package/mqttsuite-cli
  $(call Package/mqttsuite/Default)
  TITLE:=MQTT cli
  DEPENDS:=+libstdcpp +libgcc +snodec-mqtt-client \
    +MQTTSUITE_CLI_TCP_IPV4:snodec-net-in-stream-legacy \
    +MQTTSUITE_CLI_TLS_IPV4:snodec-net-in-stream-tls \
    +MQTTSUITE_CLI_TCP_IPV6:snodec-net-in6-stream-legacy \
    +MQTTSUITE_CLI_TLS_IPV6:snodec-net-in6-stream-tls \
    +MQTTSUITE_CLI_UNIX:snodec-net-un-stream-legacy \
    +MQTTSUITE_CLI_UNIX_TLS:snodec-net-un-stream-tls \
    +MQTTSUITE_CLI_WS:snodec-mqtt-client-websocket \
    +MQTTSUITE_CLI_WS:snodec-websocket-client \
    +MQTTSUITE_CLI_WSS:snodec-mqtt-client-websocket
endef

define Package/mqttsuite-store
  $(call Package/mqttsuite/Default)
  TITLE:=MQTT store
  DEPENDS:=+libstdcpp +libgcc +libpcre2 +snodec-mqtt-client \
    +libmariadb +snodec-db-mariadb \
    +MQTTSUITE_STORE_TCP_IPV4:snodec-net-in-stream-legacy \
    +MQTTSUITE_STORE_TLS_IPV4:snodec-net-in-stream-tls \
    +MQTTSUITE_STORE_TCP_IPV6:snodec-net-in6-stream-legacy \
    +MQTTSUITE_STORE_TLS_IPV6:snodec-net-in6-stream-tls \
    +MQTTSUITE_STORE_UNIX:snodec-net-un-stream-legacy \
    +MQTTSUITE_STORE_UNIX_TLS:snodec-net-un-stream-tls \
    +MQTTSUITE_STORE_WS:snodec-mqtt-client-websocket \
    +MQTTSUITE_STORE_WS:snodec-websocket-client \
    +MQTTSUITE_STORE_WSS:snodec-mqtt-client-websocket
endef

define Package/mqttsuite-mcp
  $(call Package/mqttsuite/Default)
  TITLE:=MQTT MCP server
  DEPENDS:=+libstdcpp +libgcc +snodec-mqtt-client +snodec-net-in-stream-legacy +snodec-net-in-stream-tls \
    +snodec-net-stdio-stream +snodec-mcp-server-http \
    +snodec-http-server-express-legacy-in +snodec-http-server-express-tls-in \
    +MQTTMCP_AGENT:snodec-net-un-stream-legacy +MQTTMCP_AGENT:snodec-net-in6-stream-legacy \
    +MQTTMCP_AGENT:snodec-net-in6-stream-tls \
    +MQTTMCP_AGENT&&AISUITE_ENABLE_CODEX_FRONTEND_WEBSOCKET:snodec-websocket-client
endef

# Keep each plugin's SNode.C ABI symlink alongside the MQTTSuite release file.
define Package/mqttsuite/install-app
	$(INSTALL_DIR) $(1)/usr/bin $(1)/usr/lib
	$(CP) $(PKG_INSTALL_DIR)/usr/bin/mqtt$(2) $(1)/usr/bin/
	$(if $(filter-out mcp,$(2)),$(CP) $(PKG_INSTALL_DIR)/usr/lib/libmqtt-$(2).so.* $(1)/usr/lib/)
	$(if $(CONFIG_MQTTSUITE_$(3)_WS),$(INSTALL_DIR) $(1)/usr/lib/snode.c/web/http/upgrade/websocket/mqtt$(2))
	$(if $(CONFIG_MQTTSUITE_$(3)_WS),$(CP) $(PKG_INSTALL_DIR)/usr/lib/snode.c/web/http/upgrade/websocket/mqtt$(2)/*.so.* $(1)/usr/lib/snode.c/web/http/upgrade/websocket/mqtt$(2)/)
	$(if $(filter broker bridge integrator,$(2)),$(INSTALL_DIR) $(1)/usr/var/www/mqttsuite/mqtt$(2))
	$(if $(filter broker bridge integrator,$(2)),$(CP) $(PKG_INSTALL_DIR)/usr/var/www/mqttsuite/mqtt$(2)/* $(1)/usr/var/www/mqttsuite/mqtt$(2)/)
	$(if $(filter broker integrator bridge,$(2)),$(INSTALL_DIR) $(1)/etc/init.d)
	$(if $(filter broker integrator bridge,$(2)),$(INSTALL_BIN) ./files/mqtt$(2).init $(1)/etc/init.d/mqtt$(2))
	bash ./files/normalize-rpath.sh "$(STAGING_DIR_HOST)/bin/patchelf" "$(TARGET_CROSS)readelf" "$(STAGING_DIR)" "$(1)/usr"
endef

define Package/mqttsuite-broker/install
	$(call Package/mqttsuite/install-app,$(1),broker,BROKER)
endef

define Package/mqttsuite-integrator/install
	$(call Package/mqttsuite/install-app,$(1),integrator,INTEGRATOR)
endef

define Package/mqttsuite-bridge/install
	$(call Package/mqttsuite/install-app,$(1),bridge,BRIDGE)
endef

define Package/mqttsuite-cli/install
	$(call Package/mqttsuite/install-app,$(1),cli,CLI)
endef

define Package/mqttsuite-store/install
	$(call Package/mqttsuite/install-app,$(1),store,STORE)
endef

define Package/mqttsuite-mcp/install
	$(call Package/mqttsuite/install-app,$(1),mcp,MCP)
endef

define MQTTSuiteMappingPlugin
  define Package/mqttsuite-mapping-$(1)
    $$(call Package/mqttsuite/Default)
    TITLE:=MQTT mapping plugin: $(1)
    DEPENDS:=+libstdcpp +libgcc
  endef
  define Package/mqttsuite-mapping-$(1)/install
	$$(INSTALL_DIR) $$(1)/usr/lib
	$$(CP) $$(PKG_INSTALL_DIR)/usr/lib/libmqtt-mapping-plugin-$(1).so $$(1)/usr/lib/
	bash ./files/normalize-rpath.sh "$$(STAGING_DIR_HOST)/bin/patchelf" "$$(TARGET_CROSS)readelf" "$$(STAGING_DIR)" "$$(1)/usr"
  endef
  $$(eval $$(call BuildPackage,mqttsuite-mapping-$(1)))
endef

define Package/mqttsuite
  $(call Package/mqttsuite/Default)
  TITLE:=All MQTTSuite applications and mapping plugins
  DEPENDS:=$(foreach app,$(MQTTSUITE_APPS),+mqttsuite-$(app)) +mqttsuite-mapping-double +mqttsuite-mapping-storage
endef

define Package/mqttsuite/install
	true
endef

$(foreach app,$(MQTTSUITE_APPS),$(eval $(call BuildPackage,mqttsuite-$(app))))
$(eval $(call MQTTSuiteMappingPlugin,double))
$(eval $(call MQTTSuiteMappingPlugin,storage))
$(eval $(call BuildPackage,mqttsuite))

# Use the SDK's per-package staging tree, including dynamically loaded plugins.
# Both packers consume Package/.../DEPENDS. EXTRA_DEPENDS would leave duplicate
# unversioned entries in 24.10 IPKs, unlike the 25.12 APK formatter.
ifndef DUMP
# Keep the SDK's libc dependency and bind only the collection's own members.
Package/mqttsuite/DEPENDS := $(shell printf '%s\n' '$(Package/mqttsuite/DEPENDS)' | \
  sed 's/mqttsuite-[a-z-]*/& (=$(VERSION))/g')

define BindSNodeC
$(PACK_$(1)) $(PKG_INFO_DIR)/$(1).provides: $(PKG_BUILD_DIR)/.pkgdir/$(1).depends
$(PKG_BUILD_DIR)/.pkgdir/$(1).depends: $(PKG_BUILD_DIR)/.pkgdir/$(1).installed
	bash ./snodec-depends.sh "$(TARGET_CROSS)readelf" "$$(@:.depends=)" "$(SNODEC_VERSION)" "$(Package/$(1)/DEPENDS)" > "$$@.tmp"
	mv "$$@.tmp" "$$@"
Package/$(1)/DEPENDS = $$(file <$(PKG_BUILD_DIR)/.pkgdir/$(1).depends)
endef
$(foreach app,$(MQTTSUITE_APPS),$(eval $(call BindSNodeC,mqttsuite-$(app))))
endif
