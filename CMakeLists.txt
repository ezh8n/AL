cmake_minimum_required(VERSION 3.16)
project(AL LANGUAGES CXX)
add_executable(alc compiler/alc.cpp)
set_target_properties(alc PROPERTIES CXX_STANDARD 20 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS NO)
