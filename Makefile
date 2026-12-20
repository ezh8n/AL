CXX ?= g++
CXXFLAGS ?= -O2 -std=c++20 -Wall -Wextra
.PHONY: all test clean
all: build/ezc
build/ezc: compiler/ezc.cpp $(wildcard compiler/*.hpp)
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
test: build/ezc
	python3 tools/embed_stdlib.py --check
	python3 -B tools/algorithm_coverage.py --check >build/algorithm-check.json
	python3 -B tests/test_m14_coverage.py
	python3 -B tools/boj_progress.py --check >build/boj-check.json
	python3 -B tools/boj_exports.py --ezc build/ezc
	python3 -B tools/plan_exports.py --ezc build/ezc
	python3 -B tools/check_measured.py --ezc build/ezc
	python3 -B tools/check_followup.py --ezc build/ezc --corpus
	python3 -B benchmarks/m2_portability.py --ezc build/ezc
	python3 tests/test_practice.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_fixed.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B benchmarks/interval/verify.py --ezc build/ezc
	python3 -B tests/test_matrix_cost.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B benchmarks/interval/check.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_container_widths.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_composition.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_traits_choices.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_streams.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_custom_scope.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_adapters.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_visibility.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_bounds.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_multi_yield.py --ezc build/ezc --verify benchmarks/results/multi-yield-gcc.json
	python3 -B tests/test_multi_yield.py --ezc build/ezc --verify benchmarks/results/multi-yield-clang.json
	python3 -B tests/test_multi_yield.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_dynamic_dp.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_window_dp.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_forward_dp.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_perf_next.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_static_functions.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_algorithm_bodies.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_algorithm.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_dp_expansion.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_dp_plans.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_outcomes.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_history.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_plan_verification.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_escaping.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_lifetimes.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_captures.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_box.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_generics.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_sequences.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_numeric_types.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_scope.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_m14.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_locations.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_local_checks.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_aggregates.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_lazy_action.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_lazy_laws.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_poly.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_dp_math.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_graph_library.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_string_geometry.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_dp_reference.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_dp_strategies.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_toolchain.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_dialogue.py --ezc build/ezc --cxx "$(CXX)"
	python3 benchmarks/m7_interact.py --quick --ezc build/ezc --cxx "$(CXX)" --out build/m7.json
	$(CXX) $(CXXFLAGS) -pthread tests/duplex.cpp -o build/duplex
	build/duplex
	$(CXX) $(CXXFLAGS) tests/protocol.cpp -o build/protocol
	build/protocol
	python3 tests/test_interactive.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_axes.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_cost_inference.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_cost.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_contracts.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_trace.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_instrumentation.py --ezc build/ezc --cxx "$(CXX)"
	$(CXX) $(CXXFLAGS) tests/test_pipeline.cpp -o build/test_pipeline
	build/test_pipeline
	$(CXX) $(CXXFLAGS) -pthread tests/test_runner.cpp -o build/test_runner
	build/test_runner
	$(CXX) $(CXXFLAGS) tests/test_shrink.cpp -o build/test_shrink
	build/test_shrink
	python3 tests/test_cases.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_witnesses.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_checker.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_verify.py --ezc build/ezc --cxx "$(CXX)"
	$(CXX) $(CXXFLAGS) tests/test_cpp_source.cpp -o build/test_cpp_source
	build/test_cpp_source
	python3 tests/test_ps_runtime.py --cxx "$(CXX)"
	python3 tests/test_ps.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_mixed.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_interop.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_native.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_jobs.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_compiler.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_cli.py --ezc build/ezc
	python3 tests/test_spans.py --ezc build/ezc
	python3 tests/test_functions.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_numbers.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_export.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_optimization.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_descending.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_release.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_differential.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_problem.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_generate.py --ezc build/ezc
	python3 tests/test_domains.py --ezc build/ezc --cxx "$(CXX)"
	python3 tests/test_dimensions.py --ezc build/ezc --cxx "$(CXX)"
clean:
	rm -rf build

.PHONY: test-ps
test-ps: build/ezc
	python3 -B tests/test_algorithm_cases.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_35159.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_m14_applications.py --ezc build/ezc --cxx "$(CXX)" --out "$$(mktemp -d build/apps-XXXXXX)/report.json"

.PHONY: test-composition
test-composition: build/ezc
	python3 -B tests/test_traversal.py --ezc build/ezc --cxx "$(CXX)" --limits
	python3 -B tests/test_aggregation.py --ezc build/ezc --cxx "$(CXX)"
	python3 -B tests/test_schedules.py --ezc build/ezc --cxx "$(CXX)" --limits

.PHONY: test-cross
test-cross: build/ezc
	python3 tests/test_cpp_oracle.py --ezc build/ezc --cxx "$(CXX)"
