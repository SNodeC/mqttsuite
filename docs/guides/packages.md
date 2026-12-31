<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Install signed packages

**Package selection.** These instructions describe the [target definitions](../../ci/packages.json), [native build](../../ci/package/native.sh) and [OpenWrt recipe](../../ci/openwrt/Makefile) for this source tree. Use these commands only with a matching release. For a specific checkout, [build from source](build-from-source.md#native-linux-build).

Start with two programs on a test host. The broker routes messages and the command-line client proves a publication arrived. Core CI builds packages for distribution through the configured feeds. Choose the feed matching the installed OS, release **and** package architecture. An ARM CPU name alone cannot identify its user-space ABI.

[Match the source, dependencies and examples](../../README.md#install) before choosing a feed. The [VERSION file](../../VERSION) describes this source tree. Check the package version and origin in the selected distribution. A release badge cannot establish availability in that feed.

## Match an installed package

Use the row for your system. For a first installation inspect the candidate after verifying the feed, before accepting the transaction.

| System | Installed packages | Candidate |
| --- | --- | --- |
| APT | `dpkg-query -W 'mqttsuite*'` | `apt-cache policy mqttsuite-cli` |
| RPM | `rpm -qa 'mqttsuite*'` | `dnf info mqttsuite-cli` |
| opkg | `opkg list-installed 'mqttsuite*'` | `opkg info mqttsuite-cli` |
| apk | `apk info -v | grep mqttsuite` | `apk policy mqttsuite-cli` |

Keep the full package revision for diagnostics. For example, both `1.5.0-5~trixie` and `1.5.0-r5` point to upstream [v1.5.0](https://github.com/SNodeC/mqttsuite/tree/v1.5.0) and its [MQTTMCP guide](https://github.com/SNodeC/mqttsuite/blob/a5857bbf3a883ff79394407a893aa5e8e48cde3d/docs/guides/mqttmcp.md). Follow links from that revision because the guide layout changes. Confirm any distributor patches separately. Run `command -v mqttmcp` and `mqttmcp --config-file /dev/null mcp --help 2>&1 | grep -E -- '--agent-(config|token-file)'`. If either switch is missing, stop before agent setup. Use the [matching source build](build-from-source.md#build-one-suite-configuration) for this tour.

## Choose a feed

These distribution directories correspond to the configured build targets. Use the raw URLs in the commands for the package manager.

| Feed | Release directory | Architecture |
| --- | --- | --- |
| [Debian](https://github.com/SNodeC/Packages/tree/feed/apt/debian) | trixie, forky, sid | amd64, arm64, armhf, riscv64 |
| [Ubuntu](https://github.com/SNodeC/Packages/tree/feed/apt/ubuntu) | noble, resolute | amd64, arm64 |
| [Raspberry Pi OS](https://github.com/SNodeC/Packages/tree/feed/apt/raspberrypios) | bookworm, trixie | arm64 |
| [Fedora](https://github.com/SNodeC/Packages/tree/feed/rpm/fedora) | 43, 44 | x86_64, aarch64 |
| [Rocky Linux](https://github.com/SNodeC/Packages/tree/feed/rpm/rocky) | 9, 10 | x86_64, aarch64 |
| [OpenWrt with opkg](https://github.com/SNodeC/Packages/tree/feed/openwrt/24.10) | 24.10 | See the seven targets below |
| [OpenWrt with apk](https://github.com/SNodeC/Packages/tree/feed/openwrt/25.12) | 25.12 | Same seven targets |

The two OpenWrt target sets include `aarch64_cortex-a53`, `aarch64_generic`, `arm_cortex-a7_neon-vfpv4`, `arm_cortex-a9`, `mips_24kc`, `mipsel_24kc` and `x86_64`. For another target use the [SDK build](build-from-source.md#openwrt-cross-compilation). Keep the distribution’s normal feeds enabled for system libraries.

| Package | What to use it for |
| --- | --- |
| `mqttsuite-broker` | MQTTBroker, including its web interface |
| `mqttsuite-cli` | MQTTCLI for publishing and subscribing |
| `mqttsuite-integrator` | MQTTIntegrator mapping service |
| `mqttsuite-bridge` | MQTTBridge between brokers |
| `mqttsuite-store` | MQTTStore database client. Provision MariaDB separately |
| `mqttsuite-mcp` | MQTTMCP tools for MCP clients |
| `mqttsuite-mapping-double` | Numeric mapping extension |
| `mqttsuite-mapping-storage` | Mapping storage extension |
| `mqttsuite` | Full collection including the mapping extensions |

**Agent support.** The distribution recipes in this 2.0.0 tree enable [MQTTMCP_AGENT](../../mqttmcp/CMakeLists.txt). The agent stays inactive until configured. Only MQTTMCP links the static AISuite SDK. Install the AISuite bridge separately if you plan to run it locally. For a build without the agent, leave the [source option](build-from-source.md#optional-aisuite-and-graphical-client) off.

Each application requires the framework modules it uses, including its WebSocket upgrades. The mapping extensions have no SNode.C dependency. The [native hook](../../ci/package/dependencies.cmake) and [OpenWrt recipe](../../ci/openwrt/README.md) bind modules to the selected framework version and package revision. Upgrade them together through the package manager. An explicitly installed `snodec` collection remains installed.

## Verify the key on native Linux

Read `os-release` in the system configuration directory (`etc`). At the prompt below enter that directory’s full name on this host. Check that it belongs to the system before using it with administrator privileges. Install `curl`, CA certificates and GnuPG from the OS first, for example `sudo apt-get install curl ca-certificates gnupg` or `sudo dnf install curl ca-certificates gnupg2`. Use Bash in a private `mqtt-work` folder. Compare the fingerprint with the one approved for your deployment through a trusted channel. Stop on mismatch, even when the file downloads successfully. These commands apply to both APT and RPM.

### Verify the signing identity

The [published descriptions](https://github.com/SNodeC/Packages#key-fingerprints) identify three different things. GnuPG identifies the primary signing key by its full fingerprint. The short usign ID names a key file. The APK fingerprint hashes the binary DER public key, so hashing its PEM text gives a different result. The public listing helps compare representations. It cannot independently approve a download from the same project.

If your organisation has no approved value, use the [SNode.C maintainer contact](https://github.com/SNodeC/.github/blob/main/SECURITY.md) to request the full key fingerprint or the OpenWrt key digest for your feed, release and signing date. Authenticate the response through an established independent channel, such as a contact you already verified or a signature from a previously trusted key. An email address alone does not authenticate a key. If you have no such channel, stop before importing anything. On rotation, obtain independent approval for the replacement and verify it again. Never take the expected value from the download you are checking.

Obtain the **full primary fingerprint** from an independently authenticated release contact or your organisation’s approved key register before downloading. A value from the same feed cannot establish trust in it. The procedure accepts exactly one approved primary key and its subkeys. A rotation, a second primary key or a mismatch requires a fresh approval. Stop and repeat in a new directory after confirmation. Check expiry and revocation as well. Never import an unverified download into a system keyring.

```bash
set -euo pipefail
umask 077
read -r -p 'System configuration directory: ' sysconf
test -f "$sysconf/os-release"
read -r -p 'Approved primary fingerprint in uppercase without spaces: ' trusted
[[ $trusted =~ ^([A-F0-9]{40}|[A-F0-9]{64})$ ]]
base=https://raw.githubusercontent.com/SNodeC/Packages/feed
keydir=$(mktemp -d "$PWD/keycheck.XXXXXXXX")
curl -fsSL "$base/keys/packages-gpg.asc" -o "$keydir/download.asc"
keyring=(gpg --no-options --homedir "$keydir" --batch)
"${keyring[@]}" --import "$keydir/download.asc"
"${keyring[@]}" --list-keys --with-fingerprint
primary=$("${keyring[@]}" --with-colons --list-keys |
    awk -F: '$1=="pub" {want=1} want && $1=="fpr" {print $10; want=0}')
test "$primary" = "$trusted"
"${keyring[@]}" --armor --export "$trusted" > "$keydir/verified.asc"
test -s "$keydir/verified.asc"
```

Continue in this shell only after all checks pass. Both package managers receive the public export of the selected key. Keep the downloaded file separate. During replacement, check the existing APT keyring and RPM trust database for keys whose approval has ended. Retire those through your system’s key management process.

### Debian, Ubuntu and Raspberry Pi OS

Set both variables from the table. On Raspberry Pi OS use `raspberrypios` even if the device reports Debian. APT verifies the InRelease signature and the hashes down to each DEB.

```bash
distribution=debian
codename=trixie
dpkg --print-architecture
sudo install -Dm644 "$keydir/verified.asc" "$sysconf/apt/keyrings/snodec.asc"
printf 'deb [signed-by=%s/apt/keyrings/snodec.asc] %s/apt/%s %s main\n' \
    "$sysconf" "$base" "$distribution" "$codename" |
    sudo tee "$sysconf/apt/sources.list.d/snodec.list"
sudo apt-get update
apt-cache policy mqttsuite-broker mqttsuite-cli snodec
sudo apt-get -s install mqttsuite-broker mqttsuite-cli
sudo apt-get install mqttsuite-broker mqttsuite-cli
dpkg-query -W mqttsuite-broker mqttsuite-cli
```

Check the candidate origin and the proposed removals before accepting. A missing candidate usually means a wrong codename, failed index verification or unsupported architecture.

### Fedora and Rocky Linux

Select the major release directory explicitly. Check both the repository signature and each RPM. DNF may ask to import the key separately for metadata. Compare that fingerprint too.

```bash
distribution=fedora
release=44
arch=$(rpm --eval '%{_arch}')
sudo install -Dm644 "$keydir/verified.asc" "$sysconf/pki/rpm-gpg/RPM-GPG-KEY-snodec"
sudo rpm --import "$sysconf/pki/rpm-gpg/RPM-GPG-KEY-snodec"
sudo tee "$sysconf/yum.repos.d/snodec.repo" <<EOF
[snodec]
name=SNode.C
baseurl=$base/rpm/$distribution/$release/$arch
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=file://$sysconf/pki/rpm-gpg/RPM-GPG-KEY-snodec
EOF
sudo dnf --refresh info mqttsuite-broker mqttsuite-cli
sudo dnf install mqttsuite-broker mqttsuite-cli
rpm -q mqttsuite-broker mqttsuite-cli
```

## OpenWrt

Use a device administration shell, with working HTTPS, a correct clock, free overlay space and a configuration backup. Check `ubus call system board` and `df -h` to inspect available overlay space. Use only one block. The example architecture for opkg must appear in its output with the appropriate priority. Verify the approved public key checksum before trusting its contents. Add each feed once. Inspect existing entries before repeating registration.

Follow [Verify the signing identity](#verify-the-signing-identity) first. Use an independently approved SHA-256 value in 64 lower-case hexadecimal digits. For **opkg** require the digest of the complete downloaded file, including its comment and line endings. If you have only the published short ID, stop and request a full file digest. For **apk** request the DER digest and install OpenSSL from the trusted OS repository on the device first. If the approved digest covers the exact APK file, choose `file` instead of `der` at the prompt. Verify the input in the approved form and install only the public key exported from it. Never substitute one representation for the other.

Start in a private `mqtt-work` folder on the test device. Set `sysconf` to the system configuration directory (`etc`) on this device. Check the directory before proceeding. Run only the section for your package manager.

```sh
set -e
umask 077
printf 'System configuration directory: '
read -r sysconf
test -f "$sysconf/openwrt_release"
```

### 24.10 with opkg

```sh
set -e
opkg print-architecture
arch=aarch64_cortex-a53
base=https://raw.githubusercontent.com/SNodeC/Packages/feed
wget -O snodec.pub "$base/keys/openwrt-usign.pub"
printf 'Approved SHA-256 of exact usign file: '
read -r trusted
test "${#trusted}" -eq 64
actual=$(sha256sum snodec.pub)
test "${actual%% *}" = "$trusted"
keyid=$(usign -F -p snodec.pub)
test -n "$keyid"
cp snodec.pub "$sysconf/opkg/keys/$keyid"
printf 'src snodec %s/openwrt/24.10/%s\n' "$base" "$arch" >> "$sysconf/opkg/customfeeds.conf"
opkg update
opkg info mqttsuite-cli
opkg install mqttsuite-broker mqttsuite-cli
opkg list-installed | grep mqttsuite
```

### 25.12 with apk

```sh
set -e
arch=$(apk --print-arch)
base=https://raw.githubusercontent.com/SNodeC/Packages/feed
wget -O snodec.pub "$base/keys/openwrt-apk.pub"
printf 'Approved APK representation (der or file): '
read -r form
printf 'Approved SHA-256 of that representation: '
read -r trusted
test "${#trusted}" -eq 64
case "$form" in
    der)
        openssl pkey -pubin -in snodec.pub -outform DER -out key.der
        actual=$(sha256sum key.der) ;;
    file) actual=$(sha256sum snodec.pub) ;;
    *) exit 1 ;;
esac
test "${actual%% *}" = "$trusted"
openssl pkey -pubin -in snodec.pub -out verified.pub
cp verified.pub "$sysconf/apk/keys/snodec.pub"
printf '%s/openwrt/25.12/%s/packages.adb\n' "$base" "$arch" > "$sysconf/apk/repositories.d/snodec.list"
apk update
apk policy mqttsuite-cli
apk add mqttsuite-broker mqttsuite-cli
apk info | grep mqttsuite
```

OpenWrt installs procd scripts for broker, bridge and integrator. Check listener settings before starting them. Keep signature checks enabled. A failed check calls for reviewing the release, key, time and index before proceeding.

## Verify, update or remove

Run `command -v mqttbroker mqttcli` and inspect `mqttbroker --help` and `mqttcli in-mqtt --help=expanded`. If a local prefix shadows the packages, select the packaged executables explicitly. The [first exchange](../../README.md#first-success) tests a real subscription and publication. Check which listeners your build provides first. `--version` can report the framework version. Use the package queries above to identify the application release.

Stop affected services gracefully, [save their state](deployment.md#persistent-data) and review the transaction. Apply the same operation to any additional installed components. On routers update only the selected applications and matching dependencies on the same firmware. Follow the platform’s firmware upgrade process across releases.

| Manager | Refresh and update the example pair | Remove the pair |
| --- | --- | --- |
| APT | `sudo apt-get update && sudo apt-get install --only-upgrade mqttsuite-broker mqttsuite-cli` | `sudo apt-get remove mqttsuite-broker mqttsuite-cli` |
| DNF | `sudo dnf --refresh upgrade mqttsuite-broker mqttsuite-cli` | `sudo dnf remove mqttsuite-broker mqttsuite-cli` |
| opkg | `opkg update && opkg upgrade mqttsuite-broker mqttsuite-cli` | `opkg remove mqttsuite-broker mqttsuite-cli` |
| apk | `apk update && apk upgrade mqttsuite-broker mqttsuite-cli` | `apk del mqttsuite-broker mqttsuite-cli` |

If installed, remove the `mqttsuite` metapackage before trimming its required components. Check reverse dependencies first. Keep the key and feed while other SNode.C software uses them. To deregister, remove only the entry and dedicated key created above and refresh indexes. Preserve configuration, databases and recovery copies separately. After an upgrade repeat the exchange and check each enabled downstream effect.
