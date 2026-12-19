# Architecture and contracts

> Codex handoff addendum (2026-12-19): `HANDOFF.md` defines the updated milestone order and `CPP_INTEGRATION.md` defines the native C++ runner, explicit C++ bridge and optional C++ JIT plan. These do not change implemented v0.1 language semantics.

## Current

```
AL source → line/token lexer → scoped recursive-descent/Pratt parser
          → immediate type checking + C++ emission → GCC/Clang → executable
```

`compiler/alc.cpp` is a single-file, bootstrap frontend. It performs lexical analysis, parsing, scope lookup, basic type checking, and code generation. It does not yet construct a persistent AST, HIR, or optimization pass. Generated code contains the small runtime needed for domain arrays and checks; unused runtime routines can be removed by the C++ toolchain. No GPT, network calls, or external AL runtime at execution.

`studio/` is a Rust/egui desktop prototype. It communicates with the compiler through a versioned CLI boundary rather than embedding it. It is designed to invoke alc, compile generated C++, run a local sample, compare whitespace-delimited output, and export release C++. This is source-only until Rust builds are verified. The IDE checks direct-child timeout/output caps; no memory isolation, process-tree containment, or sandbox is implemented. It should only run trusted local code. `tools/stress.py` is an optional Python prototype with the same whitespace comparator; it is not a runtime dependency of AL programs.

## Planned modular architecture

```
lexer → parser → AST → name resolver → typed HIR → analysis/lowering → backend
                       │                  │                            │
                       └─ diagnostics     ├─ cost metadata             ├─ C++ source map
                                          └─ debug/trace              └─ module selection

Rust IDE → workspace model → compiler client → CLI/LSP
        → runner → comparator → stress/shrink engine → regression store
        → visualization ← trace events
```

- CLI diagnostics: preserve human-readable AL:line format while adding `--diagnostics=json` in v0.2 (span, error code, severity, help). CLI schema changes must be versioned.
- `emit` must remain deterministic. No clocks/randomness or machine-specific absolute paths in submission source. No generated code dependencies other than selected C++ standard and documented compiler extensions.
- Source paths and input files are separate from generated artifacts. IDE uses a unique temporary working directory; explicit Save writes only the selected source path. Future work: robust atomic writes and multi-file workspace model.
- Test case files: input, expected output, optional checker, metadata including seed and problem identifier. Runtime result: AC/WA/RE/TLE/OLE/MLE, time and memory (only when measured), diagnostics and exact seed; initial runner supports subset and wall time only.
- Debug trace uses bounded structured events with source locations; release has no trace events. Visualizations consume recorded events and are not coupled to solver execution.
- Rust IDE version locks and Cargo.lock generated at first verified build. Build matrices should cover Windows (MinGW-w64 GCC or Clang), Linux GCC/Clang; macOS remains a target pending verification.
