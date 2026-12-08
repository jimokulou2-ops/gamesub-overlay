# GameSubOverlay.exe: a tiny no-console launcher for the portable build.
#   cmake -S launcher -B build/launcher -DAPP_VERSION=0.2.0 && cmake --build build/launcher --config Release
cmake_minimum_required(VERSION 3.20)
project(gamesub_launcher C RC)

set(APP_VERSION "0.0.0" CACHE STRING "version shown in the file properties")
string(REGEX MATCH "^([0-9]+)\.([0-9]+)\.([0-9]+)" _ "${APP_VERSION}")
set(V_MAJOR ${CMAKE_MATCH_1})
set(V_MINOR ${CMAKE_MATCH_2})
set(V_PATCH ${CMAKE_MATCH_3})
file(TO_CMAKE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/../assets/icon.ico" ICON_PATH)
file(TO_CMAKE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/launcher.manifest" MANIFEST_PATH)
configure_file(launcher.rc.in "${CMAKE_CURRENT_BINARY_DIR}/launcher.rc" @ONLY)

add_executable(GameSubOverlay WIN32 launcher.c "${CMAKE_CURRENT_BINARY_DIR}/launcher.rc")
target_compile_definitions(GameSubOverlay PRIVATE UNICODE _UNICODE)
set_property(TARGET GameSubOverlay PROPERTY MSVC_RUNTIME_LIBRARY "MultiThreaded")   # no VC runtime needed
if(MSVC)
  target_compile_options(GameSubOverlay PRIVATE /W4 /O2)
  target_link_options(GameSubOverlay PRIVATE /MANIFEST:NO)   # ours comes from the .rc
endif()
