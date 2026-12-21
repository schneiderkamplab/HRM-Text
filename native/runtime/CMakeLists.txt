cmake_minimum_required(VERSION 3.20)
project(MimirRuntime VERSION 0.1.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
option(MIMIR_DYNAMIC_BACKENDS "Package independently loadable desktop backends" OFF)
if(MIMIR_DYNAMIC_BACKENDS)
    set(BUILD_SHARED_LIBS ON CACHE BOOL "" FORCE)
    set(GGML_BACKEND_DL ON CACHE BOOL "" FORCE)
else()
    set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
    set(GGML_BACKEND_DL OFF CACHE BOOL "" FORCE)
endif()
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
option(MIMIR_BUILD_TESTS "Build runtime integration tests" OFF)
if(MIMIR_BUILD_TESTS)
    enable_testing()
endif()
set(GGML_METAL_EMBED_LIBRARY ON CACHE BOOL "" FORCE)
add_subdirectory(../mimir mimir)
if(GGML_VULKAN)
    # ggml includes SPIR-V types directly. SDKs with separate Vulkan/SPIR-V
    # include roots (notably Android cross-builds) need this usage requirement.
    find_package(SPIRV-Headers CONFIG REQUIRED)
    target_link_libraries(ggml-vulkan PRIVATE SPIRV-Headers::SPIRV-Headers)
endif()
add_library(MimirRuntime SHARED mimir_ffi.cpp)
target_include_directories(MimirRuntime PRIVATE ../mimir/tools ../../llama.cpp/vendor)
target_link_libraries(MimirRuntime PRIVATE mimir-chat-lib)
if(APPLE)
    set_target_properties(MimirRuntime PROPERTIES FRAMEWORK TRUE FRAMEWORK_VERSION A
        MACOSX_FRAMEWORK_IDENTIFIER dk.sdu.mimir.runtime PUBLIC_HEADER mimir_ffi.h
        MACOSX_FRAMEWORK_SHORT_VERSION_STRING "${PROJECT_VERSION}"
        MACOSX_FRAMEWORK_BUNDLE_VERSION "1"
        XCODE_ATTRIBUTE_DEBUG_INFORMATION_FORMAT "dwarf-with-dsym"
        XCODE_ATTRIBUTE_GCC_GENERATE_DEBUGGING_SYMBOLS YES
        XCODE_ATTRIBUTE_CODE_SIGNING_ALLOWED NO INSTALL_NAME_DIR "@rpath")
endif()

if(MIMIR_DYNAMIC_BACKENDS)
    target_compile_definitions(MimirRuntime PRIVATE MIMIR_DYNAMIC_BACKENDS)
    target_link_libraries(MimirRuntime PRIVATE ${CMAKE_DL_LIBS})
endif()
