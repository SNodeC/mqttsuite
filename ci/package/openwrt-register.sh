#!/bin/sh
set -eu
recipe="$SDK_DIR/package/mqttsuite"
snodec=$(printf '%s' "$DEPENDENCIES_JSON" | jq -er '
    if (map(.package) | sort) == ["aisuite", "snodec"]
        and all(.[]; (.revision | tostring | test("^[1-9][0-9]*$")))
        and any(.[]; .package == "aisuite" and (.version | test("^4[.][0-9]+[.][0-9]+$")))
        and any(.[]; .package == "snodec" and (.version | test("^7[.][0-9]+[.][0-9]+$"))) then
        .[] | select(.package == "snodec") | "\(.version)-r\(.revision)"
    else error("Expected the resolved snodec and aisuite dependencies") end')
mkdir "$recipe"
cp -R "$CI_DIR/openwrt/." "$recipe/"
{
    printf 'MQTTSUITE_PACKAGE_VERSION:=%s\n' "$PACKAGE_VERSION"
    printf 'MQTTSUITE_PACKAGE_RELEASE:=%s\n' "$PACKAGE_RELEASE"
    printf 'MQTTSUITE_SOURCE_DIR:=%s\n' "$SOURCE_DIR"
    printf 'SNODEC_VERSION:=%s\n' "$snodec"
    cat "$CI_DIR/openwrt/Makefile"
} > "$recipe/Makefile"
