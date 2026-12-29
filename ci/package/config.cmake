# Evaluated by CPack after release/version overrides have been applied.
list(APPEND CPACK_SOURCE_IGNORE_FILES "/node_modules/" "/[.]angular/")
set(CPACK_IGNORE_FILES "${CPACK_SOURCE_IGNORE_FILES}")
set(names "${CPACK_PACKAGE_NAME}\n")
set(full_requires "")
foreach(component IN LISTS CPACK_COMPONENTS_ALL)
    if(NOT component STREQUAL "full")
        string(TOLOWER "${CPACK_PACKAGE_NAME}-${component}" name)
        string(TOUPPER "${component}" upper)
        string(APPEND names "${name}\n")
        set(CPACK_RPM_${upper}_PACKAGE_NAME "${name}")
        list(APPEND full_requires
             "${name} = ${CPACK_PACKAGE_VERSION}-${CPACK_RPM_PACKAGE_RELEASE}"
        )
    endif()
endforeach()
list(JOIN full_requires ", " CPACK_RPM_FULL_PACKAGE_REQUIRES)
set(CPACK_DEBIAN_PACKAGE_BREAKS
    "${CPACK_PACKAGE_NAME} (<< ${CPACK_PACKAGE_VERSION})"
)
set(CPACK_DEBIAN_PACKAGE_REPLACES
    "${CPACK_PACKAGE_NAME} (<< ${CPACK_PACKAGE_VERSION})"
)
# The native generators stage each package before resolving its requirements.
if(CPACK_GENERATOR MATCHES "^(DEB|RPM)$")
    if(CMAKE_VERSION VERSION_LESS 3.19)
        message(
            FATAL_ERROR
                "Native dependency discovery requires CPack 3.19 or later"
        )
    endif()
    list(APPEND CPACK_PRE_BUILD_SCRIPTS
         "${CMAKE_CURRENT_LIST_DIR}/dependencies.cmake"
    )
endif()

# The worker accepts only package archives at the output root.
if(NOT DEFINED ENV{OUTPUT_DIR})
    file(MAKE_DIRECTORY "${CPACK_OUTPUT_FILE_PREFIX}")
    file(WRITE "${CPACK_OUTPUT_FILE_PREFIX}/${CPACK_PACKAGE_NAME}.packages"
         "${names}"
    )
endif()
