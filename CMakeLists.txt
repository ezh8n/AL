cmake_minimum_required(VERSION 3.16)
project(ez LANGUAGES CXX)
add_executable(ezc compiler/ezc.cpp)
set_target_properties(ezc PROPERTIES CXX_STANDARD 20 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS NO)
