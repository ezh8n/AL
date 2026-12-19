# AL — repository instructions for Codex

## Mission
Build AL (Algorithm Language), a competitive-programming-first language and a standalone desktop IDE implemented in Rust. Preserve C++ performance, let users reuse existing C++ team-note code, and make local testing and debugging substantially easier. The finished tools must run offline without GPT or a paid API. Windows is the first desktop target; Linux is a continuous verification target, macOS is secondary.

## Read before editing
- `docs/HANDOFF.md` — verified state, decisions, ordered next tasks.
- `docs/SPEC.md` — implemented AL v0.1.0 semantics. Do not treat proposed syntax as implemented.
- `docs/CPP_INTEGRATION.md` — C++ native runner, hybrid source and optional JIT plan.
- `docs/ROADMAP.md`, `docs/ARCHITECTURE.md` — long-term plan and architecture. Handoff addenda supersede older scheduling assumptions only.
- `docs/TEST_REPORT.md` — evidence and remaining blockers.

## Non-negotiable constraints
- Keep IDE in Rust. Initial GUI uses eframe/egui; a framework change needs a documented reason.
- Keep the working C++20 bootstrap compiler until a Rust frontend reaches regression parity. AL emits deterministic standalone GNU/Clang-compatible C++20; no AL install, network or AI required for the generated program.
- Distinguish native AL, native C++ compile/run, hybrid AL+C++, and optional incremental C++ JIT. Never label compile/run an interpreter. Do not make LLVM mandatory for basic use.
- CP first: predictable complexity, explicit ownership/copy costs, index-domain consistency, i64 default, precise diagnostics; support i128, bitwise operations, strings, functions and recursion before exotic syntax.
- Validate changes against independent oracles; add negative tests and regression fixtures. A sampled law test is not a proof. Do not claim AC, speed, memory or supported platforms without evidence.
- Run user code in isolated child processes with limits where possible. Until OS isolation is implemented, support trusted local source only and say so. Do not execute arbitrary code in the IDE process. No silent network downloads or remote judge submission.
- Do not add credentials, binaries, generated caches, unrelated personal files or copied problem statements with unclear redistribution rights to Git. Do not force-push, overwrite unrelated repositories, publish the repository, or choose a license without owner approval. Repository target proposal: `ezh8n/AL` (private by default); see `docs/GITHUB.md`.

## Development process
1. Read the current implementation and run the baseline before changing it. Record actual toolchain versions and any blocked commands.
2. Work on one milestone at a time. Write a short plan, define interfaces and acceptance tests, then implement and execute tests. Use small coherent commits after testing if the user authorizes commits; ask before remote publishing or visibility changes.
3. Preserve existing `alc check`, `alc emit`, `--debug`, `--release` interfaces and their tests. Version any intentional breaking changes; update SPEC and examples in the same change.
4. Update `docs/HANDOFF.md` and the test report with the actual commands, results, limitations and exact next task; keep roadmap statuses truthful.
5. Prefer simple explicit interfaces and minimal dependencies. Keep UI, compiler frontend, native process runner, judge, and optional JIT separated. Parallel work only after shared interfaces and fixtures are defined.

## Verification commands
Linux: `make test` (1,027 baseline checks), `make test-cross` (C++ oracle integration), then `cargo check --workspace` and `cargo test --workspace` once Rust and dependencies are installed. Windows: follow README, use GCC/Clang rather than MSVC for this backend; `python tests/test_cpp_oracle.py --alc build/alc.exe` is the cross-language test. GUI interaction must be tested separately on Windows. GitHub Actions is provided but has not run remotely.

Never invent successful tests. Keep prototype/planned/verified statuses distinct. The first Codex sprint is toolchain and baseline verification followed by native C++ mode through a common runner; Clang-Repl integration comes later.
