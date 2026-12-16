cmake_minimum_required(VERSION 3.18)

find_package(
    snodec 6.0.0 REQUIRED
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
