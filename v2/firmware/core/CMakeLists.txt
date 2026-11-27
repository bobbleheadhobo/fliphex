cmake_minimum_required(VERSION 3.16)
project(fliphex_core CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
add_library(fliphex_core STATIC
  src/layout.cpp src/encoder.cpp src/electrical.cpp src/calibration.cpp
  src/engine.cpp src/canvas.cpp src/scenes.cpp)
target_include_directories(fliphex_core PUBLIC include)
target_compile_options(fliphex_core PRIVATE -Wall -Wextra -Wno-unused-parameter)
