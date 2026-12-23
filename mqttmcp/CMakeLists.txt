cmake_minimum_required(VERSION 3.18)

find_package(
    snodec 7.0.0 REQUIRED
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
    lib/SubscriptionRegistry.h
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

option(MQTTMCP_AGENT "Enable MQTTMCP agent support" OFF)
if(MQTTMCP_AGENT)
    find_package(AISuite 4.0.0 CONFIG REQUIRED)
    # TODO Raise the agent minimum here when SNode.C releases bf8e22e48.
    find_package(snodec 7.0.0 REQUIRED COMPONENTS net-in6-stream-tls)
    target_sources(mqttmcp PRIVATE lib/AgentObserver.cpp lib/AgentObserver.h)
    target_compile_definitions(mqttmcp PRIVATE MQTTMCP_AGENT=1)
    target_link_libraries(
        mqttmcp
        PRIVATE AISuite::OpenAICodex snodec::net-un-stream-legacy
                snodec::net-in6-stream-legacy snodec::net-in6-stream-tls
    )
endif()
