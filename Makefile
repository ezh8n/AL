CXX ?= g++
CXXFLAGS ?= -O2 -std=c++20 -Wall -Wextra
.PHONY: all test clean
all: build/alc
build/alc: compiler/alc.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
test: build/alc
	python3 tests/test_compiler.py --alc build/alc
clean:
	rm -rf build

.PHONY: test-cross
test-cross: build/alc
	python3 tests/test_cpp_oracle.py --alc build/alc --cxx "$(CXX)"
