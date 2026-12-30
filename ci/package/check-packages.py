"""Audit the packaged payload and requirements after the distribution build."""

import email
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def unpack(path, root):
    if path.suffix in {".deb", ".ipk"}:
        if path.suffix == ".deb":
            control = subprocess.check_output(["dpkg-deb", "-f", path])
            subprocess.run(["dpkg-deb", "-x", path, root], check=True)
        else:
            archive = subprocess.check_output(["tar", "xOzf", path, "./control.tar.gz"])
            control = subprocess.check_output(["tar", "xOzf", "-", "./control"], input=archive)
            data = subprocess.check_output(["tar", "xOzf", path, "./data.tar.gz"])
            subprocess.run(["tar", "xzf", "-", "-C", root], check=True, input=data)

        info = email.message_from_bytes(control)
        name, version, arch = info["Package"], info["Version"], info["Architecture"]
        requires = re.split(r",\s*", info.get("Depends", ""))
    elif path.suffix == ".rpm":
        fmt = "%{NAME} %{VERSION}-%{RELEASE} %{ARCH}"
        name, version, arch = subprocess.check_output(["rpm", "-qp", "--qf", fmt, path], text=True).split()
        requires = subprocess.check_output(["rpm", "-qp", "--requires", path], text=True).splitlines()
        modes = subprocess.check_output(["rpm", "-qp", "--qf", "[%{FILEMODES:perms} %{FILENAMES}\n]", path], text=True)
        for entry in modes.splitlines():
            if entry.startswith("d") and (entry[5] == "w" or entry[8] == "w"):
                raise SystemExit(f"Unexpected writable package directory: {entry}")
        data = subprocess.check_output(["rpm2cpio", path])
        subprocess.run(["cpio", "--quiet", "-id", "--no-absolute-filenames"], cwd=root, input=data, check=True)
    else:
        apk = sdk / "staging_dir/host/bin/apk"
        info = json.loads(subprocess.check_output([apk, "adbdump", "--format", "json", path]))["info"]
        name, version, arch = info["name"], info["version"], info["arch"]
        requires = info["depends"]
        subprocess.run([apk, "extract", "--allow-untrusted", "--no-chown", "--destination", root, path], check=True)

    universal = name == "mqttsuite" and arch in {"all", "noarch"}
    if version != expected_version or (arch != target["arch"] and not universal):
        raise SystemExit(f"Unexpected package identity: {name} {version} {arch}")

    return name, requires


target = json.loads(os.environ["TARGET_JSON"])
family = target["family"]
sdk = Path(os.environ["SDK_DIR"]) if family in {"ipk", "apk"} else None
framework, = [item for item in json.loads(os.environ["DEPENDENCIES_JSON"]) if item["package"] == "snodec"]
version = f"{framework['version']}-{framework['revision']}"
if sdk:
    pin = f"={framework['version']}-r{framework['revision']}"
else:
    pin = f"={version}~{target['codename']}" if family == "deb" else f"={version}.{target['disttag']}"

cache = sdk / "tmp/mqttsuite.cache" if sdk else Path(sys.argv[1]) / "CMakeCache.txt"
enabled = {line.split(":", 1)[0] for line in cache.read_text().splitlines() if line.endswith(":BOOL=ON")}
options = (Path(__file__).parents[1] / "openwrt/Config.in").read_text()
required = set(re.findall(r"^config (\w+)", options, re.MULTILINE))
required = {"CONFIG_" + name if name.startswith("MQTTSUITE_") else name for name in required}
if missing := required - enabled:
    raise SystemExit(f"Missing distribution features in {cache}: {sorted(missing)}")

expected_version = os.environ["PACKAGE_VERSION"] + ("-r" if sdk else "-") + os.environ["PACKAGE_RELEASE"]
packages = {}
for path in Path(os.environ["OUTPUT_DIR"]).glob("*." + family):
    with tempfile.TemporaryDirectory(dir=sdk / "tmp" if sdk else None) as directory:
        root = Path(directory)
        name, requires = unpack(path, root)
        packages[name] = requires
        files = [p for p in (root / "usr").rglob("*") if p.is_file() and not p.is_symlink()
                 and (p.parent.name == "bin" or ".so" in p.suffixes)]
        dynamic = subprocess.check_output(["readelf", "-d", *files], text=True, env=dict(os.environ, LC_ALL="C")) if files else ""
        if sdk and any(os.fsencode(sdk) in file.read_bytes() for file in files):
            raise SystemExit(f"{name} embeds the SDK path")
        modules = set(re.findall(r"\(NEEDED\).*?\[lib(snodec-[-a-z0-9]+)\.so\.", dynamic))
        if name.startswith("mqttsuite-") and not name.startswith("mqttsuite-mapping-"):
            app = "mqtt" + name.removeprefix("mqttsuite-")
            if not os.access(root / "usr/bin" / app, os.X_OK):
                raise SystemExit(f"Missing executable: {app}")

        if name == "mqttsuite-mcp":
            if b"--agent-config" not in (root / "usr/bin/mqttmcp").read_bytes():
                raise SystemExit("Packaged MQTTMCP lacks agent support")
        elif name.startswith("mqttsuite-mapping-"):
            plugin = name.replace("mqttsuite-mapping-", "libmqtt-mapping-plugin-") + ".so"
            if {file.name for file in files} != {plugin} or modules:
                raise SystemExit(f"{name} must contain a standalone mapping plugin")
        elif name != "mqttsuite":
            role = "server" if app == "mqttbroker" else "client"
            abi = framework["version"].rsplit(".", 1)[0]
            soname = f"libsnodec-websocket-mqtt-{role}.so.{abi}"
            plugin, = (root / "usr").rglob(f"{app}/{soname}")
            if not plugin.is_file() or f"[{soname}]" not in dynamic:
                raise SystemExit(f"Missing WebSocket plugin or ABI symlink for {name}")
            modules.add("snodec-websocket-" + role)

        if any(dep.startswith("aisuite") for dep in requires):
            raise SystemExit(f"{name} must not require the static SDK or a local bridge")

        actual = sorted(re.sub(r"[()\s]", "", dep) for dep in requires if dep.startswith("snodec"))
        expected = sorted(module + pin for module in modules)
        if actual != expected:
            raise SystemExit(f"{name} requires {actual}, expected {expected}")

if sdk:
    config = (sdk / ".config").read_text().splitlines()
    selected = {line.removeprefix("CONFIG_PACKAGE_").removesuffix("=y") for line in config
                if line.startswith("CONFIG_PACKAGE_mqttsuite") and line.endswith("=y")}
    if packages.keys() != selected:
        raise SystemExit("The generated packages disagree with the SDK selection")

collection = [dep for dep in packages["mqttsuite"] if dep.startswith("mqttsuite-")]
members = {"broker", "cli", "integrator", "bridge", "store", "mcp", "mapping-double", "mapping-storage"}
expected = {"mqttsuite-" + member for member in members}
if expected != packages.keys() - {"mqttsuite"}:
    raise SystemExit("Missing or unexpected application or mapping package")
if sorted(re.sub(r"[()\s]", "", dep) for dep in collection) != sorted(name + "=" + expected_version for name in expected):
    raise SystemExit("The collection must pin the exact version and revision of every member")
