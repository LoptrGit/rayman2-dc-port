dreamcomp_add_port(rayman2
  TITLE "Rayman 2: The Great Escape"
  OUTPUT_NAME rayman2-recomp
  ICON_ICO ${CMAKE_CURRENT_SOURCE_DIR}/icon.ico
  SOURCES ${PROJECT_SOURCE_DIR}/src/rayman2.cpp)

# A console application on purpose: a double-click opens a console, which shows the startup messages
# ("No game data found...", a Vulkan error, --help) and then closes itself once the first frame is
# presented; the rest of the run logs to rayman2-log.txt. Started from a terminal it keeps that
# terminal, and a redirected handle is left alone. See hide_own_console()/console_when_running() in
# boot_main.cpp.
