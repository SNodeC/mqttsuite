find_package(Python3 REQUIRED COMPONENTS Interpreter)

foreach(program mqttbroker mqttbridge mqttintegrator mqttstore mqttcli mqttmcp)
    if(TARGET ${program})
        add_test(
            NAME smoke_${program}_help
            COMMAND
                ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/help_smoke.py
                $<TARGET_FILE:${program}>
        )
        set_tests_properties(smoke_${program}_help PROPERTIES TIMEOUT 10)
    endif()
endforeach()

foreach(application bridge integrator)
    if(TARGET mqtt${application})
        add_test(
            NAME smoke_${application}_web_ui
            COMMAND
                ${Python3_EXECUTABLE}
                ${CMAKE_CURRENT_SOURCE_DIR}/web_ui_smoke.py
                $<TARGET_FILE:mqtt${application}> ${application}
                ${PROJECT_SOURCE_DIR}/mqtt${application}/html
                ${CMAKE_INSTALL_PREFIX}/var/www/mqttsuite/mqtt${application}
        )
        set_tests_properties(smoke_${application}_web_ui PROPERTIES TIMEOUT 45)
    endif()
endforeach()

if(TARGET mqttbroker AND CONFIG_MQTTSUITE_BROKER_TCP_IPV4)
    add_test(
        NAME smoke_broker_pubsub
        COMMAND
            ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/broker_smoke.py
            $<TARGET_FILE:mqttbroker> ${CONFIG_MQTTSUITE_BROKER_WS}
    )
    set_tests_properties(smoke_broker_pubsub PROPERTIES TIMEOUT 30)
endif()

if(TARGET mqttbroker
   AND TARGET mqttcli
   AND CONFIG_MQTTSUITE_BROKER_TCP_IPV4
   AND CONFIG_MQTTSUITE_CLI_TCP_IPV4
   AND CONFIG_MQTTSUITE_BROKER_WS
   AND CONFIG_MQTTSUITE_CLI_WS
)
    add_test(
        NAME broker_cli
        COMMAND
            ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/broker_cli.py
            $<TARGET_FILE:mqttbroker> $<TARGET_FILE:mqttcli>
    )
    set_tests_properties(broker_cli PROPERTIES TIMEOUT 90)
endif()

# Release SNode.C uses its installation path. Only the broker and CLI test
# processes need the MQTT plugins from this build tree.
if(CMAKE_SYSTEM_NAME STREQUAL "Linux"
   AND TEST smoke_broker_pubsub
   AND CONFIG_MQTTSUITE_BROKER_WS
)
    find_package(snodec 7.0.0 REQUIRED COMPONENTS core)
    add_library(test-websocket MODULE WebSocketPluginPath.cpp)
    target_link_libraries(test-websocket PRIVATE snodec::core ${CMAKE_DL_LIBS})

    foreach(test smoke_broker_pubsub broker_cli)
        if(TEST ${test})
            set_tests_properties(
                ${test}
                PROPERTIES
                    ENVIRONMENT
                    "MQTTSUITE_TEST_PRELOAD=$<TARGET_FILE:test-websocket>"
            )
        endif()
    endforeach()
endif()

if(TARGET mqttbroker
   AND TARGET mqttcli
   AND TARGET mqttintegrator
   AND TARGET mqttbridge
   AND CONFIG_MQTTSUITE_BROKER_TCP_IPV4
   AND CONFIG_MQTTSUITE_CLI_TCP_IPV4
   AND CONFIG_MQTTSUITE_INTEGRATOR_TCP_IPV4
   AND CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4
)
    add_test(
        NAME routing
        COMMAND
            ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/routing.py
            --broker $<TARGET_FILE:mqttbroker> --cli $<TARGET_FILE:mqttcli>
            --integrator $<TARGET_FILE:mqttintegrator> --bridge
            $<TARGET_FILE:mqttbridge>
    )
    set_tests_properties(routing PROPERTIES TIMEOUT 120)
endif()

if(TARGET mqttmcp
   AND TARGET mqttbroker
   AND CONFIG_MQTTSUITE_BROKER_TCP_IPV4
)
    add_test(
        NAME mqttmcp_claude_channels
        COMMAND
            ${Python3_EXECUTABLE} -B
            ${CMAKE_CURRENT_SOURCE_DIR}/mqttmcp_test.py
            $<TARGET_FILE:mqttbroker> $<TARGET_FILE:mqttmcp> channels
    )
    set_tests_properties(mqttmcp_claude_channels PROPERTIES TIMEOUT 35)

    foreach(transport stdio http https)
        foreach(revision 2025-11-25 2026-07-28)
            set(test mqttmcp_${transport}_${revision})
            add_test(
                NAME ${test}
                COMMAND
                    ${Python3_EXECUTABLE} -B
                    ${CMAKE_CURRENT_SOURCE_DIR}/mqttmcp_test.py
                    $<TARGET_FILE:mqttbroker> $<TARGET_FILE:mqttmcp>
                    ${transport} ${revision}
            )
            set_tests_properties(${test} PROPERTIES TIMEOUT 40)
        endforeach()
    endforeach()
endif()

if(TARGET mqttmcp)
    add_test(
        NAME mqttmcp_acknowledgements
        COMMAND
            ${Python3_EXECUTABLE} -B
            ${CMAKE_CURRENT_SOURCE_DIR}/mqttmcp_test.py unused
            $<TARGET_FILE:mqttmcp> controlled
    )
    set_tests_properties(mqttmcp_acknowledgements PROPERTIES TIMEOUT 35)
endif()

if(MQTTMCP_AGENT
   AND TARGET mqttbroker
   AND CONFIG_MQTTSUITE_BROKER_TCP_IPV4
)
    add_test(
        NAME mqttmcp_agent
        COMMAND
            ${Python3_EXECUTABLE} -B
            ${CMAKE_CURRENT_SOURCE_DIR}/mqttmcp_agent.py
            $<TARGET_FILE:mqttbroker> $<TARGET_FILE:mqttmcp>
    )
    # The complete series of provider scenarios can take over two minutes under
    # emulation.
    set_tests_properties(mqttmcp_agent PROPERTIES TIMEOUT 300)
    set(MQTTMCP_TEST_BRIDGE
        ""
        CACHE FILEPATH "Bridge for isolated agent loopback qualification"
    )
    set(MQTTMCP_TEST_CODEX
        ""
        CACHE FILEPATH
              "Codex executable for isolated agent loopback qualification"
    )
    if(MQTTMCP_TEST_BRIDGE AND MQTTMCP_TEST_CODEX)
        foreach(suite controllers specialization)
            add_test(
                NAME mqttmcp_${suite}
                COMMAND
                    ${Python3_EXECUTABLE} -B
                    ${CMAKE_CURRENT_SOURCE_DIR}/mqttmcp_${suite}.py
                    $<TARGET_FILE:mqttbroker> $<TARGET_FILE:mqttmcp>
                    ${MQTTMCP_TEST_BRIDGE} ${MQTTMCP_TEST_CODEX}
            )
            set_tests_properties(mqttmcp_${suite} PROPERTIES TIMEOUT 120)
        endforeach()
    endif()
endif()
