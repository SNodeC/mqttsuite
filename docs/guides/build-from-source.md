<a id="banner"></a>

<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Build and install MQTTSuite from source

<!-- snodec:begin menu -->
<p>
  <a href="#native-linux-build" title="Native Linux build"><img src="../media/menu/native-linux.svg" alt="Native Linux build" width="160" height="28"></a>
  <a href="#openwrt-cross-compilation" title="OpenWrt cross-compilation"><img src="../media/menu/openwrt.svg" alt="OpenWrt cross-compilation" width="160" height="28"></a>
</p>
<!-- snodec:end menu -->

**Prefer prebuilt binaries?** See [Packages](https://github.com/SNodeC/Packages#banner) for supported distributions and installation instructions.

## Native Linux build

Build and install on the Linux machine that will run the software.

### Requirements

Install **SNode.C before configuring MQTTSuite**. Use [SNode.C’s prebuilt DEB/RPM packages](https://github.com/SNodeC/Packages#banner) (which include headers and CMake files), or follow the [SNode.C → Build → Native Linux build](https://github.com/SNodeC/snode.c#banner). OpenWrt runtime packages do not provide the development files needed for a native build.

For this development branch, [build a matching SNode.C stage](../../mqttmcp/docs/reference/tools.md#build-from-the-matching-sources) with MQTT and MCP support. The released 5.0.1 SDK lacks the MQTT and MCP interfaces used by this branch. Keep headers and libraries together from the same build.

The suite requires C++20 and CMake 3.18+. The full build also needs the SNode.C components for the chosen transports and MariaDB integration. On Debian/Ubuntu:

```text
sudo apt-get update
sudo apt-get install git cmake ninja-build g++ pkg-config \
  nlohmann-json3-dev libssl-dev libmariadb-dev libpcre2-dev python3 openssl
```

### Build and install

```text
git clone --recurse-submodules https://github.com/SNodeC/mqttsuite.git
cd mqttsuite
cmake -S . -B build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=/usr/local
cmake --build build --parallel
sudo cmake --install build
sudo ldconfig
```

If SNode.C is in a custom prefix, add `-DCMAKE_PREFIX_PATH=/path/to/prefix`. Database server provisioning is separate from installing the connector library and MQTTStore executable.

### Select build features

Transport options are application-specific, such as `CONFIG_MQTTSUITE_BROKER_TCP_IPV4`, `CONFIG_MQTTSUITE_BROKER_TLS_IPV4` and `CONFIG_MQTTSUITE_BROKER_WS`. For example, append `-DCONFIG_MQTTSUITE_BROKER_WS=OFF` to the configure command to omit the broker’s WebSocket component; its dependent WSS option is disabled too. Use `cmake -LAH -N build` to inspect the configured options and consult each application’s CMake file before reducing other transports. Examples using an omitted instance will not work unchanged.

### Verify the installation

```text
mqttbroker --help
mqttcli --help
mqttbridge bridge --help
mqttstore in-mqtt --help=expanded
mqttmcp mcp --help
```

Run the checks for the applications you installed. Keep source installations and package-managed installations separate; stale libraries or WebSocket plugins can otherwise be selected at runtime.

### Next step

Run the [loopback publish/subscribe example](../../README.md#publish-your-first-message).

## OpenWrt cross-compilation

Build MQTTSuite packages with an official OpenWrt SDK matching the device's release, target and ABI. Use the [MQTTSuite recipe](../../ci/openwrt/Makefile) in this repository’s `ci/openwrt/` directory. The recipe uses the upstream build system without source patches. OpenWrt package selections are separate from native CMake options.

### Prepare the SDK

Follow [SNode.C → Build → OpenWrt cross-compilation → Prepare the SDK](https://github.com/SNodeC/snode.c#banner) to choose, verify and extract the official SDK. Continue below in that SDK; OpenWrt will build SNode.C automatically as MQTTSuite's dependency. No published SNode.C SDK archive is required.

The recipes are included in the upstream checkouts. Clone whichever checkout you do not already have:

```text
git clone https://github.com/SNodeC/snode.c.git
git clone https://github.com/SNodeC/mqttsuite.git
```

### Link the recipes into the SDK

Run the following inside the extracted SDK. Replace `/path/to/snode.c` and `/path/to/mqttsuite` with the absolute paths of your checkouts:

```text
./scripts/feeds update base packages
./scripts/feeds install nlohmannjson libopenssl libmagic bluez-libs libmariadb
mkdir -p package/local
ln -s /path/to/snode.c/ci/openwrt package/local/snode.c
ln -s /path/to/mqttsuite/ci/openwrt package/local/mqttsuite
```

The symlinks use the recipes from your current checkouts and reflect recipe changes automatically. Keep the checkouts at those locations while using the SDK.

After the coordinated CI conversion, recipes build from local source checkouts. Check out compatible release tags with their submodules, then export `SNODEC_SOURCE_DIR=/path/to/snode.c` and `MQTTSUITE_SOURCE_DIR=/path/to/mqttsuite`. Set `SNODEC_PACKAGE_VERSION` and `MQTTSUITE_PACKAGE_VERSION` from the respective `VERSION` files, and pass numeric package releases as needed. Record the source commits, recipe commits and versions to reproduce the build; no source archive is downloaded.

### Select and compile MQTTSuite

In a fresh SDK, initialize the package selection:

```text
cat > .config <<'EOF'
# CONFIG_ALL is not set
# CONFIG_ALL_NONSHARED is not set
# CONFIG_ALL_KMODS is not set
# CONFIG_SIGNED_PACKAGES is not set
# CONFIG_AUTOREMOVE is not set
CONFIG_PACKAGE_mqttsuite=m
EOF
make defconfig
make -j16 package/local/mqttsuite/compile V=s
```

OpenWrt builds and stages SNode.C before compiling MQTTSuite. The example uses standalone MQTTMCP. To include agent support, register the AISuite recipe before running `make defconfig` and enable `CONFIG_MQTTMCP_AGENT` as shown in the [OpenWrt build instructions](../../ci/openwrt/README.md). Distribution builds always include this feature.

This example creates unsigned packages for local use. Adjust the parallel job count to the build host. In an existing SDK, retain your `.config` and change selections through `make menuconfig` instead of replacing it.

Use **Network / MQTTSuite** in `make menuconfig`. `CONFIG_PACKAGE_<package>=m` builds an installable package; `y` also selects it for an image build; `n` omits it unless required by a selected consumer. `mqttsuite` selects all six applications and both mapping plugins. Required SNode.C layers are selected automatically. See the [package catalog](https://github.com/SNodeC/Packages/blob/main/docs/catalogs/mqttsuite.md#banner) for contents.

The `mqttsuite-mcp` package includes IPv4 MQTT with TCP or TLS and MCP over stdio, HTTP or HTTPS. The other five applications have eight transport options each. Disabling WS omits the corresponding WebSocket plugin from both the build and the installation. TLS requires its base socket family; WSS requires WS and an enabled TLS family. WS requires a socket family. IPv4 TCP is retained when both IPv6 and Unix sockets are disabled. Unix-socket TLS defaults to disabled. Mapping plugins are selected separately for packaging.

<details>
<summary>MQTTSuite transport defaults</summary>

For source builds, package selection uses `CONFIG_PACKAGE_<name>` with ordinary n/m/y semantics and automatic dependency selection. Build defaults do not replace package selectors.

All rows have the `CONFIG_` prefix in `.config`. Enabling a row compiles that application's endpoint support and selects the matching SNode.C packages. WS/WSS select the appropriate client/server WebSocket MQTT modules. Both share one application plugin; it is absent when WS is disabled.

| Config.in symbol | Default | Required options |
| --- | --- | --- |
| `MQTTSUITE_BROKER_TCP_IPV4` | `y` | None |
| `MQTTSUITE_BROKER_TLS_IPV4` | `y` | MQTTSUITE_BROKER_TCP_IPV4 |
| `MQTTSUITE_BROKER_TCP_IPV6` | `y` | None |
| `MQTTSUITE_BROKER_TLS_IPV6` | `y` | MQTTSUITE_BROKER_TCP_IPV6 |
| `MQTTSUITE_BROKER_UNIX` | `y` | None |
| `MQTTSUITE_BROKER_UNIX_TLS` | `n` | MQTTSUITE_BROKER_UNIX |
| `MQTTSUITE_BROKER_WS` | `y` | MQTTSUITE_BROKER_TCP_IPV4 or MQTTSUITE_BROKER_TCP_IPV6 or MQTTSUITE_BROKER_UNIX |
| `MQTTSUITE_BROKER_WSS` | `y` | MQTTSUITE_BROKER_WS; MQTTSUITE_BROKER_TLS_IPV4 or MQTTSUITE_BROKER_TLS_IPV6 or MQTTSUITE_BROKER_UNIX_TLS |
| `MQTTSUITE_INTEGRATOR_TCP_IPV4` | `y` | None |
| `MQTTSUITE_INTEGRATOR_TLS_IPV4` | `y` | MQTTSUITE_INTEGRATOR_TCP_IPV4 |
| `MQTTSUITE_INTEGRATOR_TCP_IPV6` | `y` | None |
| `MQTTSUITE_INTEGRATOR_TLS_IPV6` | `y` | MQTTSUITE_INTEGRATOR_TCP_IPV6 |
| `MQTTSUITE_INTEGRATOR_UNIX` | `y` | None |
| `MQTTSUITE_INTEGRATOR_UNIX_TLS` | `n` | MQTTSUITE_INTEGRATOR_UNIX |
| `MQTTSUITE_INTEGRATOR_WS` | `y` | MQTTSUITE_INTEGRATOR_TCP_IPV4 or MQTTSUITE_INTEGRATOR_TCP_IPV6 or MQTTSUITE_INTEGRATOR_UNIX |
| `MQTTSUITE_INTEGRATOR_WSS` | `y` | MQTTSUITE_INTEGRATOR_WS; MQTTSUITE_INTEGRATOR_TLS_IPV4 or MQTTSUITE_INTEGRATOR_TLS_IPV6 or MQTTSUITE_INTEGRATOR_UNIX_TLS |
| `MQTTSUITE_BRIDGE_TCP_IPV4` | `y` | None |
| `MQTTSUITE_BRIDGE_TLS_IPV4` | `y` | MQTTSUITE_BRIDGE_TCP_IPV4 |
| `MQTTSUITE_BRIDGE_TCP_IPV6` | `y` | None |
| `MQTTSUITE_BRIDGE_TLS_IPV6` | `y` | MQTTSUITE_BRIDGE_TCP_IPV6 |
| `MQTTSUITE_BRIDGE_UNIX` | `y` | None |
| `MQTTSUITE_BRIDGE_UNIX_TLS` | `n` | MQTTSUITE_BRIDGE_UNIX |
| `MQTTSUITE_BRIDGE_WS` | `y` | MQTTSUITE_BRIDGE_TCP_IPV4 or MQTTSUITE_BRIDGE_TCP_IPV6 or MQTTSUITE_BRIDGE_UNIX |
| `MQTTSUITE_BRIDGE_WSS` | `y` | MQTTSUITE_BRIDGE_WS; MQTTSUITE_BRIDGE_TLS_IPV4 or MQTTSUITE_BRIDGE_TLS_IPV6 or MQTTSUITE_BRIDGE_UNIX_TLS |
| `MQTTSUITE_CLI_TCP_IPV4` | `y` | None |
| `MQTTSUITE_CLI_TLS_IPV4` | `y` | MQTTSUITE_CLI_TCP_IPV4 |
| `MQTTSUITE_CLI_TCP_IPV6` | `y` | None |
| `MQTTSUITE_CLI_TLS_IPV6` | `y` | MQTTSUITE_CLI_TCP_IPV6 |
| `MQTTSUITE_CLI_UNIX` | `y` | None |
| `MQTTSUITE_CLI_UNIX_TLS` | `n` | MQTTSUITE_CLI_UNIX |
| `MQTTSUITE_CLI_WS` | `y` | MQTTSUITE_CLI_TCP_IPV4 or MQTTSUITE_CLI_TCP_IPV6 or MQTTSUITE_CLI_UNIX |
| `MQTTSUITE_CLI_WSS` | `y` | MQTTSUITE_CLI_WS; MQTTSUITE_CLI_TLS_IPV4 or MQTTSUITE_CLI_TLS_IPV6 or MQTTSUITE_CLI_UNIX_TLS |
| `MQTTSUITE_STORE_TCP_IPV4` | `y` | None |
| `MQTTSUITE_STORE_TLS_IPV4` | `y` | MQTTSUITE_STORE_TCP_IPV4 |
| `MQTTSUITE_STORE_TCP_IPV6` | `y` | None |
| `MQTTSUITE_STORE_TLS_IPV6` | `y` | MQTTSUITE_STORE_TCP_IPV6 |
| `MQTTSUITE_STORE_UNIX` | `y` | None |
| `MQTTSUITE_STORE_UNIX_TLS` | `n` | MQTTSUITE_STORE_UNIX |
| `MQTTSUITE_STORE_WS` | `y` | MQTTSUITE_STORE_TCP_IPV4 or MQTTSUITE_STORE_TCP_IPV6 or MQTTSUITE_STORE_UNIX |
| `MQTTSUITE_STORE_WSS` | `y` | MQTTSUITE_STORE_WS; MQTTSUITE_STORE_TLS_IPV4 or MQTTSUITE_STORE_TLS_IPV6 or MQTTSUITE_STORE_UNIX_TLS |

The IPv4 TCP switch is mandatory when both IPv6 TCP and Unix sockets are off. Integrator and bridge have upstream unconditional IPv4 HTTP and HTTPS admin servers, so disabling MQTT TLS does not remove their admin TLS dependency.

All 40 transport symbols and the six application selectors participate in recipe reconfiguration. Mapping plugin selectors govern separate package emission. SNode.C is a build/runtime dependency.

</details>

For plugin layout, ABI naming and RPATH handling, see [OpenWrt packaging internals](../openwrt-packaging.md).

### Install and verify on the device

On the matching router firmware, install the desired APKs with their dependencies (`apk add --allow-untrusted ./<package>.apk` for these unsigned local builds). Supply all referenced local SNode.C packages or a local feed; installing a single meta-package alone cannot discover unpublished packages.

The three existing services (`mqttbroker`, `mqttintegrator`, `mqttbridge`) run in the foreground under procd and send logs to logd. They load SNode.C's existing `/etc/snode.c/<application>.conf` configuration files. The recipe preserves `/etc/snode.c/` across upgrades. The bridge service starts only once `/etc/snode.c/mqttbridge.conf` exists; configure its `bridge.definition` with a valid bridge JSON file. Its packaged web assets are supplied through `bridge --html-dir /usr/var/www/mqttsuite/mqttbridge`. No site-specific remote brokers are built into the service.

MQTTStore and the CLI are independent executable packages. Configure database credentials/storage projections and MQTT endpoints before running MQTTStore. TLS endpoints need suitable certificates, keys and trust settings.

Then check application help/configuration, native MQTT, WS and WSS connections, service restart/logging, bridge forwarding, integrator mappings, and MQTTStore writes.

### Next step

Configure the applications you installed, then start the packaged procd services for MQTTBroker, MQTTBridge or MQTTIntegrator as appropriate. Review listener bindings, administrative access and logs before opening firewall access.

Next: [deployment](deployment.md#banner).
