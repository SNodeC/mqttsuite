// Release builds of SNode.C ignore the subprotocol directory override.
// Resolve the requested MQTT plugin in the build tree for these test processes.
#include <cstdlib>
#include <filesystem>
#include <snode.c/core/system/dlfcn.h>
#include <string>

namespace core::system {

    void* dlopen(const char* filename, int flags) {
        const std::filesystem::path library(filename);
        const std::string name = library.filename().string();
        const char* directory = std::getenv("WEBSOCKET_SUBPROTOCOL_INSTALL_LIBDIR");
        const bool plugin =
            name.starts_with("libsnodec-websocket-mqtt-client.so.") || name.starts_with("libsnodec-websocket-mqtt-server.so.");
        const std::filesystem::path path = directory != nullptr && plugin ? directory / library.filename() : library;

        dlerror();

        return ::dlopen(path.c_str(), flags);
    }

} // namespace core::system
