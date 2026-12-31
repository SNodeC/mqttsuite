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

**[Install signed binaries](packages.md#banner)** for a packaged system. Build locally for a particular feature set, for development or to run the autonomous MQTTMCP examples.

## Native Linux build

Use a clean Linux development machine and a private prefix. This example uses Debian trixie with a C++20 compiler, CMake 3.18 or newer, Ninja, nlohmann JSON 3.11 or newer, OpenSSL, MariaDB Connector/C, PCRE2, c-ares, file identification, Bluetooth and terminal libraries. The database server is needed only for storage exercises. Use a recent Node.js with npm for AISuite and browser development. For rebuilding the web UIs choose Node 22.12+ on the 22 line or Node 24.

```bash
sudo apt-get update
sudo apt-get install build-essential cmake ninja-build git pkg-config \
    curl ca-certificates openssl libssl-dev libc-ares-dev libmagic-dev \
    libbluetooth-dev libmariadb-dev libncurses-dev libpcre2-dev \
    nlohmann-json3-dev python3 python3-jsonschema jq nodejs npm
```

Run the build and all exercises as an ordinary user with a writable home directory. In a root container SNode.C can report `Error: Can not find group 'snodec'` when creating its system directories. The framework checks group ownership there before opening a listener. Switch to an unprivileged user with a private home and a writable prefix, then restart the exercise there. Check `id -u` for a nonzero value. Changing ports will not fix this startup error.

### Choose compatible revisions

The dependency range in [the package definition](../../ci/packages.json) is SNode.C 7.0.0 through 7.x. Use a matching patch level with MQTT, MCP, stdio and HTTP(S) enabled. The native multiline examples require the framework’s indented command output. The reference configuration uses SNode.C 7.0.4 with that formatter, MQTTSuite 2.0.0 sources and AISuite 4.0.0 for the optional agent. A release number alone cannot identify unmerged changes. Use matching source revisions, including this checkout for unreleased features. Record each SHA and recursive submodule status so another installation can reproduce your choices.

```bash
set -e
umask 077
workspace="$PWD/mqtt-build"
mkdir "$workspace"
cd "$workspace"
git clone https://github.com/SNodeC/snode.c.git
git -C snode.c checkout --detach 61b453dbe6de809203883853c0fb3333c9fabd04
git -C snode.c submodule update --init --recursive
git clone --branch master --recurse-submodules https://github.com/SNodeC/mqttsuite.git
git -C mqttsuite rev-parse HEAD
git -C mqttsuite submodule status --recursive
```

If you already have the sources, set `workspace` to their parent and skip cloning. Use `git -C mqttsuite submodule update --init --recursive` after selecting the desired revision. The validator under `lib/` is a submodule. Check `cat snode.c/VERSION mqttsuite/VERSION` and `git -C mqttsuite rev-parse HEAD` before continuing. Use sibling build directories and run these blocks in the same Bash shell from `$workspace`.

The commands follow `master`. For a release, replace `master` with the matching release tag and use the examples from that checkout. Record the exact commit so you can reproduce the build after the branch advances. Expect validator `f032e8fb00000e22856a0c945115d7e315506e94` under `mqttsuite/lib` and `733e91ee2f0e24af6e3888ff14d98387ed2292f0` under `snode.c/src/mcp`. Resolve a missing or modified checkout before compiling.

The pinned dependency revisions below use their original test switches.
When using current sources, configure each with `-DBUILD_PACKAGING_TESTS=ON`
for the functional suite. Leave `BUILD_DEVELOPMENT_TESTS` off for that run.

### Install the framework

```bash
prefix=$workspace/sdk
build=$workspace/build
export PATH="$prefix/bin:$PATH"
export LD_LIBRARY_PATH="$prefix/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
common=(-G Ninja -DCMAKE_BUILD_TYPE=Release
        -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib
        -DCMAKE_PREFIX_PATH="$prefix")
cmake -S snode.c -B "$build/framework" "${common[@]}" \
    -DSNODEC_BUILD_TESTS=ON -DSNODEC_BUILD_APPS=ON
cmake --build "$build/framework" --parallel 4
ctest --test-dir "$build/framework" -LE mariadb --output-on-failure
cmake --install "$build/framework"
test -f "$prefix/lib/cmake/snodec/snodecConfig.cmake"
```

CTest excludes tests labeled `mariadb` here. Run those separately only with the isolated database fixture that the tests expect. Inspect failures before installing. The server and client components, headers, plugin loaders and CMake imports must come from the same SDK. The prefix tells CMake where to look. The environment tells the loader where to find the libraries in this shell.

### Optional AISuite and graphical client

For standalone tools skip this entire section. For the agent build and test AISuite 4 first. Leave application targets enabled for `codex-bridge`.

```bash
git clone https://github.com/SNodeC/AISuite.git
git -C AISuite checkout --detach 688180d6d64118fc637844a22d5478f69caa8979
git -C AISuite submodule update --init --recursive
cmake -S AISuite -B "$build/ai" "${common[@]}" \
    -DAISUITE_BUILD_APPS=ON -DAISUITE_BUILD_CODEX_TESTS=ON
cmake --build "$build/ai" --parallel 4
ctest --test-dir "$build/ai" -LE mariadb --output-on-failure
cmake --install "$build/ai"
command -v codex-bridge
grep -R -F 'hasObservationControl' "$prefix/include" | head
codex-bridge --help=expanded 2>&1 | grep -F -- --bridge-shared-control
```

Confirm both the SDK observation-control method and the bridge switch before configuring the agent. Empty output means you should inspect the selected headers, executable and library search path. Help can exit with status 2. A bridge without shared control cannot support the human and agent sharing this example.

For the shared graphical conversation install Qt 6.6+ Widgets and Network, KF6 Sonnet 6.13+, libgit2 and CMake 3.20+ on a desktop that offers these versions. Check the installed versions before configuring, particularly on stable distributions with older KDE libraries. This builds the native desktop. Leave web installation off unless you have also built the separate browser distribution. The desktop and the broker can run on separate hosts with an appropriate protected bridge connection.

```bash
sudo apt-get install qt6-base-dev libkf6sonnet-dev libgit2-dev
git clone https://github.com/SNodeC/CodexUI.git
git -C CodexUI checkout --detach 04b4eb773152737afd5bb114ad6267cf6f51742a
git -C CodexUI submodule update --init --recursive
cmake -S CodexUI -B "$build/ui" "${common[@]}" \
    -DBUILD_TESTING=ON -DCODEXUI_INSTALL_WEB=OFF
cmake --build "$build/ui" --parallel 4
QT_QPA_PLATFORM=offscreen ctest --test-dir "$build/ui" --output-on-failure
cmake --install "$build/ui"
command -v codex-ui
```

The [complete deployment](../../mqttmcp/docs/quickstart.md) also uses a Codex CLI providing `codex app-server`, a separate signed-in profile, an account with model access, Python 3.11+, Bash, jq and OpenSSL. Install the CLI using the [provider’s distribution](https://github.com/openai/codex) and check `codex app-server --help`. Setup sends a real first turn. Never use a personal profile for a test. MQTTBroker and MQTTCLI work independently of these AI components.

### Build one suite configuration

Choose `agent=OFF` for ordinary tools. Set `agent=ON` instead after installing AISuite to include observation commissions and conversation binding. The same six programs build in both configurations. Use a separate prefix for another installation if you need both variants side by side.

```bash
agent=OFF
suite=$build/suite-$agent
cmake -S mqttsuite -B "$suite" "${common[@]}" \
    -DBUILD_PACKAGING_TESTS=ON -DMQTTMCP_AGENT="$agent"
cmake --build "$suite" --parallel 4
cmake --install "$suite"
ctest --test-dir "$suite" -N
ctest --test-dir "$suite" --no-tests=error --output-on-failure
```

Both MQTTSuite test switches default to `OFF`. Enable
`-DBUILD_DEVELOPMENT_TESTS=ON` for checks of the guide examples, scheduled
delivery, channel timing and agent startup. Enable both switches for their union.
The [optional controller fixtures](../../mqttmcp/docs/reference/agent.md#build-and-stage)
require explicit bridge and Codex paths.

Install into the disposable SDK **before testing the installed WebSocket clients**. With both WebSocket targets enabled, the build supplies a test-only loader for CTest (`test-websocket`) to select build-tree plugins. Check an installed pair separately using the [WebSocket reader](../../mqttcli/docs/operator-guide.md) and a native sender. A Release build of SNode.C loads each MQTT subprotocol from its installation directory. The environment override for a development build has no effect on that Release loader. A passing TCP test alongside a failed `broker_cli` WebSocket exchange is a reason to check that the broker and CLI plugins are installed in the same private prefix as the framework. Keep this installation isolated until the checks pass.

Inspect `cmake -LAH -N "$suite"` for application-specific TCP IPv4, TCP IPv6, Unix, TLS, WS and WSS options. For example `-DCONFIG_MQTTSUITE_BROKER_WS=OFF` also removes broker WSS. Check `snodec_DIR` and, for the agent, `AISuite_DIR` in `CMakeCache.txt`. To resolve multiple SDKs, pass `-Dsnodec_DIR="$prefix/lib/cmake/snodec"` and `-DAISuite_DIR="$prefix/lib/cmake/AISuite"` to a fresh configure as appropriate. Rebuild consumers when changing framework headers or ABI.

### Verify the installation

In **each fresh Bash terminal**, enter the `mqtt-build` directory you created above. Set the runtime search path there before changing to the checkout or a private runtime directory. CMake’s prefix search has no effect on a new shell.

```bash
prefix="$PWD/sdk"
export PATH="$prefix/bin:$PATH"
export LD_LIBRARY_PATH="$prefix/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
command -v mqttmcp
```

```bash
for program in mqttbroker mqttcli mqttintegrator mqttbridge mqttstore mqttmcp; do
    command -v "$program"
    ldd "$prefix/bin/$program" | grep -E 'snodec|not found'
done
mqttmcp mcp --help
```

Expect paths under the chosen prefix, no unresolved libraries and `--agent-config` only with agent support. Help and configuration inspection can return a nonzero status even on success. Read diagnostics. Run the [first exchange](../../README.md#first-success) before moving a service. Set the same loader environment in its supervisor or register a trusted system library directory with the platform loader. Plugins must also be present under their installed component paths.

For an update record revisions with `git rev-parse HEAD` and `git submodule status --recursive` in each checkout. Back up state, select the new compatible revisions, update their submodules and build in dependency order into a fresh prefix. Verify with a private broker, then switch the service paths together. Keep the previous prefix until the restore test succeeds.

## OpenWrt cross-compilation

Build MQTTSuite packages with an official OpenWrt SDK matching the device's release, target and ABI. Use the [MQTTSuite recipe](../../ci/openwrt/Makefile) in this repository’s `ci/openwrt/` directory. The recipe uses the upstream build system without source patches. OpenWrt package selections are separate from native CMake options.

### Prepare the SDK

Use the [OpenWrt release directory](https://downloads.openwrt.org/releases/) for the firmware release and the target/subtarget from `ubus call system board`. For example, a device reporting `25.12.7` and `x86/64` needs the [25.12.7 x86/64 SDK](https://downloads.openwrt.org/releases/25.12.7/targets/x86/64/). Under `targets/<target>/<subtarget>/` download the matching Linux SDK tarball, `sha256sums` and `sha256sums.asc`. With the trusted OpenWrt release key already imported, run `gpg --verify sha256sums.asc sha256sums` and `sha256sum --ignore-missing -c sha256sums`. Require an OK result for the SDK itself.

Install host tools including make, GCC, g++, file, patch, rsync, gawk, gettext, zstd, unzip, patchelf, Python 3 and ncurses development headers. Work as a regular user in a private `mqtt-work` directory. Open a shell for the SDK and run `umask 022` there before extracting the archive with `tar -xf` followed by its filename. Keep this shell for the feed and build commands. The SDK checks the mask because it affects permissions in the packages. Close this shell before preparing private keys.

The recipes are included in the upstream checkouts. Clone whichever checkout you do not already have:

```text
git clone https://github.com/SNodeC/snode.c.git
git -C snode.c checkout --detach 61b453dbe6de809203883853c0fb3333c9fabd04
git -C snode.c submodule update --init --recursive
git clone --branch master --recurse-submodules https://github.com/SNodeC/mqttsuite.git
git -C mqttsuite rev-parse HEAD
git -C mqttsuite submodule status --recursive
```

### Register the recipes in the SDK

Enter the extracted SDK directory containing `scripts/feeds` alongside `snode.c` and `mqttsuite`. The following commands locate the sibling checkouts.

```text
./scripts/feeds update base packages
./scripts/feeds install nlohmannjson libopenssl libmagic bluez-libs libmariadb c-ares pcre2
mkdir -p package/local
export SNODEC_SOURCE_DIR="$(realpath ../snode.c)"
export MQTTSUITE_SOURCE_DIR="$(realpath ../mqttsuite)"
export SNODEC_PACKAGE_VERSION=$(cat "$SNODEC_SOURCE_DIR/VERSION")
export MQTTSUITE_PACKAGE_VERSION=$(cat "$MQTTSUITE_SOURCE_DIR/VERSION")
cp -R "$SNODEC_SOURCE_DIR/ci/openwrt" package/local/snode.c
cp -R "$MQTTSUITE_SOURCE_DIR/ci/openwrt" package/local/mqttsuite
```

Run the copy commands once in a fresh SDK. Keep the two recipe directories separate. OpenWrt uses their names to track staged files. Linking both directories to folders named `openwrt` can cause the second build to remove the first project's headers. The recipes still read the application sources from your checkouts. Keep the exported variables set for every `make` command and refresh the recipe copies when you change revisions.

Choose compatible source revisions with their submodules. Record their commit IDs, the package versions read above and any numeric package releases you supply so that you can reproduce the build.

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
make -j16 package/local/mqttsuite/compile CMAKE_BUILD_TYPE=Release V=s
```

OpenWrt builds and stages SNode.C before compiling MQTTSuite. The example uses standalone MQTTMCP. To include agent support, register the AISuite recipe before running `make defconfig` and enable `CONFIG_MQTTMCP_AGENT` as shown in the [OpenWrt build instructions](../../ci/openwrt/README.md). Distribution builds always include this feature.

This example creates unsigned packages for local use. Adjust the parallel job count to the build host. In an existing SDK, retain your `.config` and change selections through `make menuconfig` instead of replacing it.

Use **Network / MQTTSuite** in `make menuconfig`. `CONFIG_PACKAGE_<package>=m` builds an installable package; `y` also selects it for an image build; `n` omits it unless required by a selected consumer. `mqttsuite` selects all six applications and both mapping plugins. Required SNode.C layers are selected automatically. See the [package catalog](packages.md#choose-a-feed) for contents.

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

Look in `bin/packages` and `bin/targets` beneath the SDK. Copy the application packages and their missing dependencies, including the selected SNode.C modules, to an otherwise empty directory on a matching test device. The `mqttsuite` package itself lists dependencies. Copying that file alone leaves the applications behind. Keep the device isolated while checking the listeners, as installing a package can start a service.

From that directory use `apk add --no-network --allow-untrusted ./*.apk` on OpenWrt 25.12 or `opkg install ./*.ipk` on 24.10. Limit the signature exception to your own verified local builds. If the package manager reports an unsatisfied dependency, supply the matching package from the same SDK build and repeat the installation. Keep signature checks enabled for feeds.

On the target, procd runs `mqttbroker`, `mqttintegrator` and `mqttbridge` in the foreground and sends their logs to logd. Each service reads `snode.c/<application>.conf` under the system configuration directory. The `snodec-common` package declares that directory as configuration data. The bridge init script skips startup unless `snode.c/mqttbridge.conf` has content. Set `bridge.definition` there to a valid bridge JSON file describing your brokers. MQTTBridge uses the web directory compiled into the executable, `usr/var/www/mqttsuite/mqttbridge` relative to the target filesystem root. Set `bridge.html-dir` only if you move the web assets.

MQTTStore and the CLI are independent executable packages. Configure database credentials/storage projections and MQTT endpoints before running MQTTStore. TLS endpoints need suitable certificates, keys and trust settings.

Check the installed transports with `mqttcli --config-file "" --command-line=complete`. For a service test on an isolated device, use [private.conf](../../mqttbroker/docs/examples/private.conf) as `snode.c/mqttbroker.conf` under the system configuration directory. Before the first start, add `in-mqtt.socket.reuse-address=true` to allow immediate restarts after TCP connections. Apply the same setting to each additional TCP listener you need to restart.

From the target filesystem root, run `etc/init.d/mqttbroker restart`. Use `netstat -lnt` to check for `127.0.0.1:18883`. Then run only the subscriber and publisher from the [first exchange](../../README.md#first-success). The service already runs the broker. Repeat the exchange after another restart. A new process ID alone cannot show whether the broker has bound the port. If `logread` reports `Address in use`, check for another listener first.

Verify WS and WSS connections, bridge forwarding, integrator mappings and MQTTStore writes separately for the features you selected.

### Next step

Configure the applications you installed, then start the packaged procd services for MQTTBroker, MQTTBridge or MQTTIntegrator as appropriate. Review listener bindings, administrative access and logs before opening firewall access.

Continue with [deployment](deployment.md#banner).
