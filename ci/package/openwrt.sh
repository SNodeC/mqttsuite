#!/bin/sh
set -eu
mkdir -p "$OUTPUT_DIR"
cd "$SDK_DIR"
# All recipe options are booleans. Fail if Kconfig cannot enable one.
options=$(awk '$1 == "config" {print "CONFIG_" $2 "=y"}' "$CI_DIR/openwrt/Config.in")
printf '%s\n' CONFIG_PACKAGE_mqttsuite=y "$options" >> .config
make defconfig
for option in $options; do
    grep -Fqx "$option" .config || { echo "Unavailable build option: $option" >&2; exit 1; }
done
make package/mqttsuite/compile CMAKE_BUILD_TYPE=Release V=s -j"$(nproc)"
find bin/packages -type f \( -name 'mqttsuite*.ipk' -o -name 'mqttsuite*.apk' \) \
    -exec cp '{}' "$OUTPUT_DIR/" \;
python3 "$CI_DIR/package/check-packages.py"
