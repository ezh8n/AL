# C++ compatibility design — proposed, not yet implemented except external oracle testing

AL의 차별화는 기존 C++ 사용자를 단절시키지 않는 데 있다. C++ 소스 실행 지원, C++ 함수 재사용, 실제 C++ JIT 인터프리터는 서로 다른 기능이다. 각각 독립적으로 구현한다.

## 1. 네 가지 모드

| 모드 | 처리 | 채점/성능 측정 | 구현 상태 |
|---|---|---|---|
| AL native (AOT) | `alc emit` → C++20 compiler → executable | 적합 | CLI 구현됨; IDE 미빌드 |
| C++ native (AOT) | 기존 `.cpp` → GCC/Clang → executable | 적합 | 외부 stress CLI에서 실행 가능; IDE 모드 계획 |
| AL + C++ hybrid | 명시적 C++ bridge → 단일 C++20 translation unit | 적합 | 계획 |
| C++ JIT/REPL | optional Clang-Repl/Cling worker process | 실험용, 공식 timing 비교 아님 | 계획 |

기본 IDE는 AL과 C++ 둘 다 동일한 문제 workspace에서 편집·실행·스트레스 테스트를 제공한다. 사용자는 현재 C++ 팀노트를 계속 사용할 수 있다. GPT나 네트워크 연결은 실행 조건이 아니다.

## 2. M1: common runner contract (draft)

Cargo workspace에 `al-runner` crate를 추가하는 제안. UI/언어 frontend와 독립적으로 유지한다. API 초안:

```rust
// proposal, not compiled in v0.1
pub enum Language { Al, Cpp }
pub enum Profile { Debug, Release }
pub enum Verdict { Ac, Wa, Ce, Re, Tle, Ole, Mle, Cancelled, ToolError }
// MLE may only be reported when a supported memory limit is enforced/measured.
```

- BuildRequest: language, source path or snapshot, compiler path/version, profile, argument vector, workspace root. Output includes artifact path, diagnostics and tool identity. AL emission is separate from C++ AOT compilation, with source map preserved.
- RunRequest: artifact, input bytes, wall timeout, stdout/stderr caps, cancellation, optional expected bytes or custom checker. Run result includes raw stdout/stderr (bounded), verdict, exit status, wall time, memory only when supported and measured.
- Comparator: whitespace token equality by default; exact bytes / user-provided checker opt-in. Missing expected output means finished, not AC; model comparison as optional verdict.
- Never interpolate commands into a shell. Use argument vectors, private temp directories, per-run outputs, cleanup after process tree termination. Protect source files and never expose credentials in logs. Direct child kill alone is not sandboxing. Initial implementation trusted local code only; process tree and memory controls platform-specific.
- Compile candidate and oracle once per configuration before a stress loop; compilation is not counted as solver runtime. Cache key includes source, relevant includes, flags and compiler identity, or keep cache disabled until correctness is tested.

Acceptance: AL and hand-written C++ solutions to the same small problems pass identical sample sets; wrong output, compile error, nonzero exit, timeout and output-limit cases yield correct distinct results; cancellation/cleanup are verified. Regression fixtures include `examples/stress_demo/oracle.cpp`.

## 3. M4: hybrid source (draft syntax only)

```text
# Proposed AL syntax, not accepted by the current compiler.
import cpp "teamnote/dsu.hpp"
extern cpp fn gcd_cpp(a: int, b: int) -> int
read a,b: int
print gcd_cpp(a,b)
```

`extern cpp` binds to an explicitly declared C++ wrapper. First support only i64, bool, explicit value/borrowed slices and plain return values with documented lifetime. No automatic conversion of arbitrary templates/classes, no unchecked implicit ownership transfer. Require typed signatures checked against generated C++ compilation. Decide exact syntax in SPEC before implementation.

- User-owned headers are local project files; permit standard includes and explicit declared source roots. Reject paths outside allowed roots by default. Resolve imports, include guards and duplicate definitions deterministically. Do not fetch arbitrary dependencies from the internet.
- For submission export, bundle permitted local dependencies into one translation unit, do not require AL runtime or user-specific filesystem paths; fail with a diagnostic when a dependency cannot be exported. Track source origin, licensing and line mapping. Do not assume all arbitrary preprocessor constructions can be safely flattened.
- Raw C++ blocks are later opt-in escape hatches, with a defined lexer boundary and clear diagnostics. Mixed source bypasses some AL debug guarantees; document this.

Acceptance: basic numeric wrappers, vectors/slices, small DSU/HLD headers (user-owned or explicitly licensed), type mismatch and duplicate import tests; generated release source builds after copying just that file to a fresh directory; AL-only test suite still passes. No direct online judge submission in this milestone.

## 4. M5: actual C++ interpreter/JIT

Candidate engines: LLVM Clang-Repl or Cling. Evaluate availability and packaging on Windows and Linux before choosing, including STL support, C++20 subset, licensing, binary size, startup time and maintenance. Useful upstream references: https://clang.llvm.org/docs/ClangRepl.html and https://root.cern/cling/ . Check the currently supported versions in the development environment; do not pin an arbitrary release from this design.

- Start as a separate worker process talking to Rust via a small versioned request/response protocol; probe installed tool/version at startup. Do not load untrusted JIT code into the IDE address space.
- Persistent snippets share session state; provide reset, clear diagnostics, history and cancellation. Evaluate expressions, declarations and small function calls. Explicitly label unsupported/redefinition cases. Never silently reinterpret a full contest `main()` as a snippet.
- If an installed engine is absent or fails compatibility tests, native C++ compile/run remains fully functional. Do not market AOT fallback as JIT. Optional packaging requires independent license review.
- Compare judge results and performance using fresh AOT executable processes. JIT latency is a separate metric.

Acceptance: declaration/expression reuse across snippets, vector/STL, error recovery and session reset; timeout/cancellation and separate worker lifecycle; no basic IDE dependency on LLVM. Windows compatibility or its specific blocker must be recorded.

## 5. CP evaluation

Maintain independent C++ reference code, AL solution and seeds for each problem. For same-algorithm benchmarks record toolchain, flags, hardware, sample distributions, build/run time, median and tails, memory if measured, and code token count. Stress checks can reveal errors but do not prove correctness. Keep interactive problems as explicit local simulator protocols with flush/timeout/transcript; follow competition rules about tool use and generated code.
