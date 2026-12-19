# AL — Codex 개발 인수인계

기준일: 2026-12-19. 소스 기준: AL v0.1.0 부트스트랩. 이 패키지는 Codex용 개발 체크포인트이며 새 언어 릴리스가 아니다.

## 확정된 사용자 요구

- 프로젝트 및 언어 이름 AL (Algorithm Language), PS/CP에 특화.
- Rust로 구현하는 독립 데스크톱 IDE. 별도 VS Code 확장으로 대체하지 않는다.
- 실제 알고리즘 대회에서 유용한 차별화: index domain, input schema, differential testing/반례 축소, 알고리즘 계약, trace/replay, 복잡도와 성능 분석, interactive judge simulator.
- C++ 생태계 호환: 기존 C++ 코드 작성/실행, AL에서 팀노트 재사용, C++ 인터프리터(JIT) 기능 검토·통합. AL과 C++ 풀이를 같은 테스트 환경에서 비교한다.
- 체계적인 설계·단계별 검증을 선행. 최종 실행 과정에 GPT가 필요하지 않게 한다.
- GitHub 사용자명: `ezh8n`. 실제 연결·저장소 생성·업로드는 이 패키지에서 수행되지 않았다.

## 설계 선택 (사용자가 아직 별도로 확정하지 않은 제안)

- IDE 가칭 AL Studio; 현 초기 프레임워크 Rust + egui/eframe. Windows 우선, Linux 회귀 검사, macOS 후속.
- 컴파일러 `alc`, `.al` 확장자, indentation syntax, `int` = i64, C++20 backend. 동명의 Microsoft AL과 무관하다. 확장자·프로젝트명·상표는 출시 전 확인한다.
- 장기 Rust 컴파일러 전환 목표. 현재 C++20 부트스트랩은 회귀 기준으로 유지한다. Rust frontend를 별도 경로에서 개발하고 동등성 검증 뒤 전환한다.
- GitHub 저장소 `ezh8n/AL`을 비공개로 시작하는 안. 이름/공개 여부/라이선스는 소유자가 결정한다. CI는 읽기 권한만 사용한다.
- AL-C++ 혼합은 제한된 명시적 브리지부터. C++ 템플릿/클래스/예외/수명 전체의 자동 타입 변환은 초기 범위 밖이다. 상세 계획은 CPP_INTEGRATION.md.

## 검증된 체크포인트

| 컴포넌트 | 상태 | 증거/제한 |
|---|---|---|
| AL frontend/emit | 구현됨 | C++20 단일 파일 compiler/alc.cpp, line-based diagnostics; lexer/parser/type checker/emitter 결합 |
| 핵심 AL 문법 | 구현됨 | SPEC.md 기준: int/bool, 입출력, if/while/for/repeat, 1차원 domain 배열, assert, 기본 연산 |
| AL → C++20 | 구현됨 | GNU/Clang 계열 `__int128` 의존; Linux GCC 테스트; MSVC 미지원 |
| 컴파일러 회귀 테스트 | 재검증 완료 | `make test`: 1,027 checks 통과 |
| C++ 독립 oracle 비교 | 이 패키지에 테스트 추가 | `make test-cross`: 정확한 AL과 오류 AL에 대해 C++ oracle, WA 저장 및 배열 축소 |
| Python stress runner | 구현됨 | n + integer array 전용 reducer; full sandbox 아님 |
| Rust IDE | 소스 존재, 미빌드 | 현재 환경에 cargo/rustc 없음. GUI 실행·Windows 미검증 |
| Native C++ IDE 모드 | 계획 | 외부 C++ executable을 CLI stress tool로 비교하는 것은 이미 가능, IDE 직접 모드는 미구현 |
| AL/C++ 혼합 문법, JIT | 계획 | 설계 문서만 제공; 현재 parser가 지원하지 않음 |
| 원격 GitHub/CI | 미연결 | 사용자 OAuth/CLI 인증 및 repo 선택 필요. CI 파일은 추가했으나 실행 전 |

상세 재실행 결과는 TEST_REPORT.md를 참고한다. 기존 핵심 컴파일러와 Rust IDE 소스는 수정하지 않았다.

## 개발 마일스톤 (ROADMAP 일정에 대한 추가 우선순위)

| 단계 | 범위 | 종료 조건 |
|---|---|---|
| M0 기준선 고정 | Git 초기화, Windows Rust/GCC 준비, IDE 빌드/실행, 테스트 재실행 | compiler baseline + Rust build/test 및 IDE 실제 샘플 실행·export 증거; 원격 연결 별도 확인 |
| M1 공통 실행 엔진 | Rust runner/judge 분리, AL 및 C++ native 모드, 다중 샘플·timeout·비교·취소 | 같은 입력에서 AL/C++ 결과 비교; CE/RE/TLE/WA/AC/OLE 분리, process cleanup 검증 |
| M2 언어 코어 확장 | AST/HIR/span, 함수·재귀·반환, 문자열·튜플·다차원 배열·bit ops, i128, fmt | 의미론/오류/독립 oracle 테스트, Rust frontend parity 달성 후 이식 결정 |
| M3 입력 스키마/검증 | schema AST와 parser/validator/generator/shrinker, seed replay, 문제 workspace | 배열·순열·트리·그래프 유효성 및 shrink 보존 테스트; native Rust stress engine |
| M4 C++ 브리지 및 CP stdlib | 명시적 C++ imports/wrappers, standalone bundling, DSU, Fenwick, segtree, modint, 그래프·문자열 | 헤더 없는 standalone export, AL-only 회귀, 교차 언어 테스트; 최소 100문제 corpus |
| M5 선택적 C++ JIT | Clang-Repl/Cling 기능 탐색·incremental worker | SDK 미설치 시 graceful fallback, persistent session/ reset/diagnostics, Windows 가능성 검증; benchmark는 AOT |
| M6 고급 CP 기능 | HLD/LCA/LCT/PST/NTT/SCC/maxflow/geometry, 계약, profiler, trace, interactive simulator | 개별 oracle·프로토콜·회귀·성능 tests; 코퍼스 300문제 |
| M7 제품화 | 1,000문제 코퍼스, 성능 평가, IDE LSP/패키징, 문서·배포 | 독립 baseline/측정 공개, Windows/Linux 검증, 버전·라이선스·상표·대회 규정 점검 |

일정은 작업시간을 약속하지 않고 완료 게이트로 관리한다. M1의 구현 순서는 `docs/CPP_INTEGRATION.md`를 우선한다. 기본 언어 및 IDE에 LLVM 필수 의존성을 도입하지 않는다.

## 첫 Codex 작업 지시

1. 루트 AGENTS.md부터 읽는다. zip에 담긴 상태를 변경하기 전에 소스 및 툴체인 확인. Git 연결은 GITHUB.md에 따라 소유자가 인증·승인할 때 진행한다.
2. `make test`, `make test-cross` 및 `cargo check/test --workspace`를 각 환경에서 실행. Windows에 make가 없다면 README의 명령 사용. 실패 시 정확한 원인 기록. IDE UI는 별도로 실행 확인.
3. 현재 `studio/src/main.rs`에서 프로세스 실행과 비교 로직을 UI에서 분리할 Rust crate/interface를 설계한다. AL/C++ 모드에 공통으로 적용될 CLI 계약과 결과 타입을 먼저 작성한다.
4. 작은 첫 구현: C++ native runner와 IDE 언어 모드 전환을 구현하고 실제 C++ 샘플 실행을 검증한다. 기존 AL 기능이 깨지지 않았는지 회귀 검사한다. 모든 구현을 완료 전으로 과장하지 않는다.
5. 진행 상황·실행 명령·검증 결과·다음 순서를 이 문서에 갱신한다. JIT와 혼합 문법은 선행 게이트 이후 착수한다.
