# Test report — v0.1.0

Environment: Linux, GCC 14.2.0, Python 3. Rust/Cargo absent; network DNS resolution for Rust toolchain download failed.

| Test | Result |
|---|---|
| Bootstrap compiler build (`-std=c++20 -O2 -Wall -Wextra`) | PASS |
| `python tests/test_compiler.py --alc /tmp/al-compiler` | PASS: 1,027 checks |
| Both release and debug generated C++ compiled/run | PASS on tested examples |
| Correct Kadane vs independent brute oracle, seeds 1..10 | PASS 10/10 |
| Deliberately wrong Kadane vs brute, seed 32 | WA detected, reduced from 3 to 1 elements |
| Rust IDE compilation and GUI interaction | NOT TESTED |
| Windows/macOS or Clang portability | NOT TESTED |
| Performance benchmarks vs hand-written C++ | NOT TESTED |

## Actual failure-reduction example

Original input:
```
3
-7 -11 -1
```
Reduced input:
```
1
-1
```
Candidate output `0`, independent brute oracle output `-1`. Seed 32, 3 shrink attempts. The reducer preserves WA for this format; it is not a global minimization algorithm or proof of minimality. A 100-trial standalone stress invocation exceeded this tool session's 20-second execution budget, so the verified standalone pass is reported as 10 trials, not 100. The compiler test suite independently ran 1,000 seeded comparisons across five algorithmic examples and two profiles.

Known limitations: no native memory sandbox; release may produce undefined behavior on invalid arithmetic/indexing; C++ backend uses `__int128`; compiler source spans are line-only. Rust IDE is source only and its dependencies are not vendored or locked. Do not present the whole toolchain as a validated release.

## Codex handoff re-verification — 2026-12-19

Linux, GCC 14.2.0, Python 3.13.5. The original compiler and IDE source files were preserved byte-for-byte.

| Command / check | Result |
|---|---|
| `make` | PASS, bootstrap built with `-std=c++20 -O2 -Wall -Wextra` |
| `make test` | PASS, all 1,027 original checks |
| `make test-cross` | PASS, 20 seeded correct AL vs independent C++ AOT comparisons (10 release, 10 debug), plus 1 deliberately wrong AL case with saved WA, 3-to-1 reduction and replay of reduced input |
| Rust/Cargo availability | BLOCKED, no rustc or cargo on PATH in this environment |
| Native C++ mode inside IDE, mixed AL/C++ source, actual JIT | NOT IMPLEMENTED; C++ oracle test is external native compilation, not a JIT |
| GitHub account connection, remote creation, remote CI | NOT PERFORMED; authentication/owner repository choice required |
| Windows/macOS and actual GUI operation | NOT TESTED |

The archive is a development handoff, not a new AL language release. No compiler/IDE executable, toolchain, personal credentials, git history, or generated caches are included. The new CI configuration has not run on GitHub. The new integration test uses existing stress.py and a new independent C++ O(n²) reference, rather than changing the compiler.
