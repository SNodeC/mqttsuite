#!/bin/sh
set -eu
family=$(printf '%s' "$TARGET_JSON" | jq -r .family)
if [ "$(printf '%s' "$TARGET_JSON" | jq -r '.distribution + "-" + .release')" = rocky-9 ]; then
    . /opt/rh/gcc-toolset-14/enable
fi
build=/tmp/codex/build/mqttsuite/wave
mkdir -p "$build" "$OUTPUT_DIR"
export TMPDIR="$build"
set -- -DMQTTMCP_AGENT=ON
for app in BROKER BRIDGE CLI INTEGRATOR STORE; do
    for transport in TCP_IPV4 TLS_IPV4 TCP_IPV6 TLS_IPV6 UNIX UNIX_TLS WS WSS; do
        set -- "$@" "-DCONFIG_MQTTSUITE_${app}_${transport}=ON"
    done
done
cmake -S "$SOURCE_DIR" -B "$build" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_PACKAGING_TESTS=ON -DBUILD_DEVELOPMENT_TESTS=OFF \
    -DCMAKE_INSTALL_PREFIX=/usr "$@"
# A frozen source revision must implement the selected test suite.
grep -qx 'BUILD_PACKAGING_TESTS:BOOL=ON' "$build/CMakeCache.txt" || {
    echo 'Source revision does not support packaging tests' >&2
    exit 1
}
cmake --build "$build" --parallel "$(nproc)"

ctest --test-dir "$build" --no-tests=error --output-on-failure
case "$family" in
    deb) set -- -G DEB -D "CPACK_PACKAGE_VERSION=$PACKAGE_VERSION-$PACKAGE_RELEASE" ;;
    rpm) set -- -G RPM -D "CPACK_PACKAGE_VERSION=$PACKAGE_VERSION" \
                -D "CPACK_RPM_PACKAGE_RELEASE=$PACKAGE_RELEASE" ;;
esac
cpack --config "$build/CPackConfig.cmake" -B "$build" -D "CPACK_OUTPUT_FILE_PREFIX=$OUTPUT_DIR" \
    -D "CPACK_PROJECT_CONFIG_FILE=$CI_DIR/package/config.cmake" "$@"
python3 "$CI_DIR/package/check-packages.py" "$build"
