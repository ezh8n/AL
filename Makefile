CXX ?= g++
CXXFLAGS ?= -O2 -std=c++20 -Wall -Wextra
.PHONY: all test clean
all: build/alc
build/alc: compiler/alc.cpp $(wildcard compiler/*.hpp)
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
test: build/alc
	$(CXX) $(CXXFLAGS) tests/test_pipeline.cpp -o build/test_pipeline
	build/test_pipeline
	$(CXX) $(CXXFLAGS) -pthread tests/test_runner.cpp -o build/test_runner
	build/test_runner
	$(CXX) $(CXXFLAGS) tests/test_shrink.cpp -o build/test_shrink
	build/test_shrink
	python3 tests/test_cases.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_witnesses.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_checker.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_verify.py --alc build/alc --cxx "$(CXX)"
	$(CXX) $(CXXFLAGS) tests/test_cpp_source.cpp -o build/test_cpp_source
	build/test_cpp_source
	python3 tests/test_ps_runtime.py --cxx "$(CXX)"
	python3 tests/test_ps.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_mixed.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_interop.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_native.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_jobs.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_compiler.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_cli.py --alc build/alc
	python3 tests/test_spans.py --alc build/alc
	python3 tests/test_functions.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_numbers.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_export.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_optimization.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_release.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_differential.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_problem.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_generate.py --alc build/alc
	python3 tests/test_domains.py --alc build/alc --cxx "$(CXX)"
	python3 tests/test_dimensions.py --alc build/alc --cxx "$(CXX)"
clean:
	rm -rf build

.PHONY: test-cross
test-cross: build/alc
	python3 tests/test_cpp_oracle.py --alc build/alc --cxx "$(CXX)"
