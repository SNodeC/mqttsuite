# Repository-owned package builds

[Schema 2](packages.json) requires SNode.C 7.x and AISuite 4.x for distribution builds starting with MQTTSuite 2.0.0, the first release with the agent option. Core-ci freezes the compatible releases and revisions for each target. Build SNode.C first, then AISuite, then MQTTSuite. The worker installs the exact native closure or registers and stages the corresponding SDK recipes. Each hook consumes the tagged source (including submodules) from `SOURCE_DIR` and the selected CI tree from `CI_DIR`.

The native and [OpenWrt](openwrt/README.md) hooks enable the agent, all six programs, all supported transports and both mapping plugins. A package check compares the emitted requirements with the installed ELF files and WebSocket upgrade modules. Only the complete `mqttsuite` package selects the entire collection. The agent links the AISuite C++ SDK statically. Running a bridge on the same system is optional.

Local CPack uses the same component rules without requiring worker variables. Native DEB and RPM packaging requires CPack 3.19+ and binutils. Automatic library discovery remains enabled. The worker supplies the precise release and package revision in `DEPENDENCIES_JSON`. Rebuild consumers when the selected framework changes. For custom builds see [build from source](../docs/guides/build-from-source.md#banner).

## Test selection

Both CMake switches default to `OFF`. DEB and RPM hooks set
`-DBUILD_PACKAGING_TESTS=ON -DBUILD_DEVELOPMENT_TESTS=OFF` and run the entire
selected suite with `ctest --no-tests=error --output-on-failure`. An older
source without the packaging selector needs its matching CI revision.
OpenWrt cross-builds leave both suites off. Package and SDK validation still
runs on the build host.
