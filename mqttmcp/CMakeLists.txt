cmake_minimum_required(VERSION 3.18)

find_package(
    snodec 5.0.1 REQUIRED
    COMPONENTS mqtt-client
               net-in-stream-legacy
               net-in-stream-tls
               net-stdio-stream
               mcp-server
               mcp-server-http
               http-server-express-legacy-in
               http-server-express-tls-in
)
find_package(nlohmann_json 3.11 REQUIRED)

# Released and development SDKs can report the same version. Compile and link
# against the selected targets on every configure, including restaging.
include(CheckCXXSourceCompiles)
include(CMakePushCheckState)
cmake_push_check_state(RESET)
set(CMAKE_REQUIRED_LIBRARIES snodec::mqtt-client snodec::mcp-server
                             nlohmann_json::nlohmann_json
)
unset(MQTTMCP_MATCHING_SDK CACHE)
check_cxx_source_compiles(
    [[
    #include <iot/mqtt/client/Mqtt.h>
    #include <mcp/server/Server.h>
    #include <mcp/Types.h>
    int main() {
        static_assert(mcp::Completion::Rejected != mcp::Completion::Accepted);
        mcp::server::Server server("mqttmcp", "probe");
        iot::mqtt::client::Mqtt client("probe", "", 0, "", {});
        const iot::mqtt::Mqtt::Submission result = client.sendPublish("probe", "", 0, false);
        return client.pendingTransactions() == 0 && !result.packetIdentifier ? 0 : 1;
    }
    ]]
    MQTTMCP_MATCHING_SDK
)
cmake_pop_check_state()
if(NOT MQTTMCP_MATCHING_SDK)
    message(
        FATAL_ERROR
            "MQTTMCP needs matching SNode.C development headers and libraries with MQTT Submission, pendingTransactions, session-store error reporting and MCP Completion::Rejected. Released 5.0.1 is insufficient. Set snodec_DIR to the matching stage described in docs/guides/mqttmcp.md."
    )
endif()

add_executable(
    mqttmcp
    mqttmcp.cpp
    SocketContextFactory.cpp
    SocketContextFactory.h
    lib/ConfigSections.cpp
    lib/ConfigSections.h
    lib/Mqtt.cpp
    lib/Mqtt.h
    lib/MqttMcp.cpp
    lib/MqttMcp.h
)
target_compile_definitions(
    mqttmcp PRIVATE MQTTSUITE_VERSION="${MQTTSuite_VERSION}"
)
target_link_libraries(
    mqttmcp
    PRIVATE snodec::mqtt-client
            snodec::net-in-stream-legacy
            snodec::net-in-stream-tls
            snodec::net-stdio-stream
            snodec::mcp-server
            snodec::mcp-server-http
            snodec::http-server-express-legacy-in
            snodec::http-server-express-tls-in
            nlohmann_json::nlohmann_json
)
install(TARGETS mqttmcp RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
                                COMPONENT mcp
)
