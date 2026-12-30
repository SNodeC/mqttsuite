# MQTTSuite on OpenWrt

Use the [target catalog](https://github.com/SNodeC/Packages/blob/main/ci/targets.json) to select the SDK matching the device release and architecture. The 24.10 SDK builds IPK packages for opkg. The 25.12 SDK builds APK packages. Keep a separate SDK and package root for each target.

## Official builds

The [declaration](../packages.json) requires SNode.C 7.x and AISuite 4.x. The worker registers both dependencies before this recipe, resolves feeds, verifies the frozen packages and builds their SDK files in dependency order. The build hook selects the complete application collection and every transport, including Unix TLS, all WebSocket plugins, both mapping plugins and the MQTTMCP agent. A missing selection fails the build.

Each application binds the SNode.C modules used by its executable, libraries and plugins to the selected framework release and revision. HTTP also loads WebSocket upgrades by name. The package check inspects the final archives, including these upgrade dependencies. The mapping plugins have no SNode.C requirement. Neither a framework demonstration package nor an SDK is required to run an individual application.

With the matching [feed configured](https://github.com/SNodeC/Packages#openwrt-2410-opkg), choose a single application or the collection. Run the command for your package manager.

| Installation | OpenWrt 24.10 | OpenWrt 25.12 |
| --- | --- | --- |
| Broker | `opkg install mqttsuite-broker` | `apk add mqttsuite-broker` |
| MQTTMCP | `opkg install mqttsuite-mcp` | `apk add mqttsuite-mcp` |
| All applications and mapping plugins | `opkg install mqttsuite` | `apk add mqttsuite` |

MQTTMCP links the static AISuite SDK into the executable. A separately managed bridge may run on another host. Install `aisuite` on the router only when it also hosts the bridge or controller. The agent requires an explicit configuration, a reachable bridge and a working provider. Follow the [MQTTMCP guide](../../mqttmcp/README.md) to choose endpoints and grants.

Upgrade the selected applications and matching framework modules together. Retain any intentionally installed `snodec` package. Review orphaned dependencies separately after the upgrade, and keep the existing service configuration and mapping files.

## Custom SDK builds

Use a fresh SDK. Set `SDK_DIR`, `SNODEC_SOURCE_DIR` and `MQTTSUITE_SOURCE_DIR` to absolute paths. Initialize the MQTTSuite submodules and use matching release sources. For the agent, also set `AISUITE_SOURCE_DIR` to an AISuite 4.x checkout with OpenWrt support. Leave it unset for a standalone MQTTMCP build.

```sh
cd "$SDK_DIR"
mkdir -p package/local
printf '# CONFIG_ALL is not set\n# CONFIG_ALL_NONSHARED is not set\n# CONFIG_ALL_KMODS is not set\n' > .config
cp -R "$SNODEC_SOURCE_DIR/ci/openwrt" package/local/snode.c
cp -R "$MQTTSUITE_SOURCE_DIR/ci/openwrt" package/local/mqttsuite
set -- "$SNODEC_SOURCE_DIR/ci/packages.json" "$MQTTSUITE_SOURCE_DIR/ci/packages.json"
if [ -n "${AISUITE_SOURCE_DIR:-}" ]; then
    cp -R "$AISUITE_SOURCE_DIR/ci/openwrt" package/local/aisuite
    set -- "$@" "$AISUITE_SOURCE_DIR/ci/packages.json"
    export AISUITE_SOURCE_DIR
    printf 'CONFIG_PACKAGE_aisuite=m\nCONFIG_MQTTMCP_AGENT=y\n' >> .config
fi
export SNODEC_SOURCE_DIR MQTTSUITE_SOURCE_DIR
./scripts/feeds update -a
./scripts/feeds install $(jq -r '.build_dependencies.openwrt[]' "$@" | sort -u)
printf 'CONFIG_PACKAGE_mqttsuite=y\n' >> .config
make defconfig
make menuconfig
make package/local/mqttsuite/compile V=s
```

Select individual applications under Network → MQTTSuite. The complete `mqttsuite` package installs all six applications and both mapping plugins at its own version and revision. Upgrade the collection and its members together. The agent option requires both MQTTMCP and the AISuite package to be selected for compilation. The recipe maps this selection to `MQTTMCP_AGENT`. Selecting `aisuite` as a module (`m`) stages the SDK and builds the separate bridge package. Select `y` to include the bridge and controller in a firmware image.

MQTT transport switches are application-specific. MQTTBridge and MQTTIntegrator also need TLS for their administration endpoints. MQTTMCP supports HTTPS independently of those switches. MQTTStore uses the MariaDB client. The `mqttsuite-mapping-storage` plugin keeps values in memory and needs no database package.

For source builds without the worker, export `SNODEC_VERSION` in the form `7.0.4-r1` when binding to a particular SDK release and package revision. A custom build without this value keeps component dependencies unversioned. Rebuild consumers after changing the SDK or transport selection.
