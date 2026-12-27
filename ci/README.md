# Repository-owned package builds

Schema 2 declares the stable releases built by this CI tree and their SNode.C requirement. The native hooks build the tagged source and use the frozen `DEPENDENCIES_JSON` selections to record exact dependencies in package metadata.

The SNode.C dependency range is `>=7.0.0,<8.0.0`; selection uses the latest eligible 7.x release. For MQTTMCP use the [matching framework stage](../mqttmcp/docs/reference/tools.md#build-from-the-matching-sources) with its headers and libraries together. Rebuild applications, libraries and transport plugins when the selected framework changes. SNode.C 5.x packages lack the required interfaces.

The OpenWrt registration hook installs the recipe from `CI_DIR` into the shared SDK before feed resolution. Each recipe builds the tagged `SOURCE_DIR`, including its submodules. MQTTSuite uses the SNode.C development files in the SDK staging directory. The recipe's `EXTRA_DEPENDS` records the bound SNode.C version/revision in both IPK and APK metadata.

Before CMake configures, each recipe checks the SDK feed’s nlohmann_json version using pkg-config and stages the upstream CMake files in its package build directory. The imported target uses the SDK’s headers.
