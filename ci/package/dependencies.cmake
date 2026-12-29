if(DEFINED ENV{DEPENDENCIES_JSON})
    set(dependencies "$ENV{DEPENDENCIES_JSON}")
    string(JSON count LENGTH "${dependencies}")
    if(NOT count EQUAL 2 AND (CPACK_MQTTMCP_AGENT OR NOT count EQUAL 1))
        message(FATAL_ERROR "Unexpected frozen package inputs")
    endif()
    math(EXPR last "${count} - 1")
    foreach(index RANGE ${last})
        string(JSON package GET "${dependencies}" ${index} package)
        string(JSON version GET "${dependencies}" ${index} version)
        string(JSON revision GET "${dependencies}" ${index} revision)
        if(NOT revision MATCHES "^[1-9][0-9]*$")
            message(FATAL_ERROR "Invalid revision for ${package}")
        endif()
        if(package STREQUAL "snodec")
            set(snodec_version "${version}")
            set(snodec_revision "${revision}")
        elseif(package STREQUAL "aisuite")
            set(aisuite_version "${version}")
        endif()
    endforeach()
    if(NOT snodec_version MATCHES "^7[.]"
       OR (count EQUAL 2 AND NOT aisuite_version MATCHES "^4[.]")
    )
        message(
            FATAL_ERROR "Expected SNode.C 7.x and AISuite 4.x for the agent"
        )
    endif()
    if(CPACK_GENERATOR STREQUAL "DEB")
        string(JSON codename GET "$ENV{TARGET_JSON}" codename)
        set(bound " (= ${snodec_version}-${snodec_revision}~${codename})")
    else()
        string(JSON disttag GET "$ENV{TARGET_JSON}" disttag)
        set(bound " = ${snodec_version}-${snodec_revision}.${disttag}")
    endif()
endif()

# A packaged SNode.C supplies exact shlibs records to dpkg-shlibdeps. RPM's
# SONAMEs and unpackaged local SDKs do not identify a package revision.
if(CPACK_GENERATOR STREQUAL "DEB")
    execute_process(
        COMMAND dpkg-query -W "-f=\${db:Status-Status}" snodec-core
        OUTPUT_VARIABLE db_status
        ERROR_QUIET
    )
endif()
foreach(component IN LISTS CPACK_COMPONENTS_ALL)
    set(root "${CPACK_TEMPORARY_DIRECTORY}/${component}")
    file(GLOB_RECURSE binaries "${root}/mqtt*" "${root}/*.so*")
    list(FILTER binaries INCLUDE REGEX "/bin/mqtt[^/]+$|[.]so([.]|$)")
    set(required "")
    if(binaries AND NOT db_status STREQUAL "installed")
        execute_process(
            COMMAND env LC_ALL=C readelf -d ${binaries}
            OUTPUT_VARIABLE dynamic
            RESULT_VARIABLE status
        )
        if(NOT status EQUAL 0)
            message(FATAL_ERROR "Cannot inspect staged ELF dependencies")
        endif()
        string(REGEX MATCHALL
                     "Shared library: \\[libsnodec-[a-z0-9-]+[.]so[.0-9]+\\]"
                     required "${dynamic}"
        )
        list(TRANSFORM required REPLACE ".*lib(snodec-[a-z0-9-]+)[.]so.*"
                                        "\\1${bound}"
        )
        list(REMOVE_DUPLICATES required)
    endif()

    # HTTP loads the upgrade module by name when a subprotocol is installed.
    if("${binaries}" MATCHES "/libsnodec-websocket-mqtt-(client|server)[.]so")
        list(APPEND required "snodec-websocket-${CMAKE_MATCH_1}${bound}")
    endif()
    string(TOUPPER "${component}" upper)
    list(JOIN required ", " CPACK_DEBIAN_${upper}_PACKAGE_DEPENDS)
    if(NOT component STREQUAL "full")
        list(JOIN required ", " CPACK_RPM_${upper}_PACKAGE_REQUIRES)
    endif()
endforeach()
