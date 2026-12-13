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
            $<TARGET_FILE:mqttbroker>
    )
    set_tests_properties(smoke_broker_pubsub PROPERTIES TIMEOUT 30)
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
