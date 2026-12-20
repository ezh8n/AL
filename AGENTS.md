# ez 개발 규칙

## 입력 크기, 행 재사용, 모듈, 설치

- [비용](docs/MULTIVARIATE.md)은 독립 축의 상대 크기를 가정하지 않는다. 기존 N 기준 결과와 새 전체 결과를 따로 대조한다. [행 의존성](docs/DYNAMIC_DP.md)은 거리가 같아지거나 서로 바뀌는 경우에도 기준 구현과 실패 위치까지 일치해야 한다.
- [모듈](docs/MODULE_VISIBILITY.md) 변경은 공개 제약 누출, 별칭, 다이아몬드 가져오기, 간접 구현의 활성화와 같은 이름의 서로 다른 트레이트를 확인한다.
- 일반 사용자 설치 검사는 GitHub의 일회성 Windows VM에서만 시험 계정을 만든다. 개발자 PC에서는 기존 `/ISOLATED` 경로를 쓴다. 창 응답·복원과 세션 표식 검사를 구분한다.

## 합성 기능 변경 기준

[새 M9~M23](docs/ROADMAP.md)을 사용한다. 과거 번호를 가진 스크립트와 검증 기록의 의미는 보존한다.
읽기·쓰기 권한과 순서를 바꾸는 규칙은 최소한의 잘못된 예제, 원본 위치, Debug 및 Release의
추적 유무를 확인한다. 문제별 정책은 순수 ez 모듈에서 시작한다. 새 모듈은 stdlib/catalog.json에
등록하고 tools/embed_stdlib.py, tools/algorithm_coverage.py --write, tools/boj_progress.py --write를 실행한다.
두 C++ 도구로 make test, make test-cross와 make test-composition을 구분해 실행한다.
증거가 없는 시간·공간, 자동 최적화, 설치 환경을 완료로 표기하지 않는다.

## Algorithm-Oriented Programming 개발 규약

[이전 M9~M20](docs/ROADMAP.md)의 단계 번호와 과거 산출물 이름을 구별한다. [설계 판단](docs/ALGORITHM_ORIENTED_PROGRAMMING.md)과 [실행 계획](docs/EXECUTION_PLAN.md)을 먼저 확인한다. 언어 추가 시 함수나 라이브러리로 같은 검증이 가능한지, 명시할 비용과 기각해야 할 조건을 기록한다.

- [재귀·캡처·연산·비용·DP](docs/FOLLOWUP.md) 변경 시 소유권 투영, 초기식 평가, 참조 강제, 미확인 비용의 전파와 관측 순서를 검사한다. 측정한 소스와 생성물 지문은 `python3 -B tools/check_followup.py --ezc build/ezc --corpus`로 확인한다. 컴파일러를 교체할 때 기존 회귀 실행과 같은 경로를 재사용하지 않는다.
- 명세와 전략은 별도 심벌로 유지한다. 신규 연산에 Direct 의미, 음성 입력, 비용 목표, 반례와 후보 탈락 검사를 추가한다. 사용자 가정이나 유한 테스트로 검사를 제거하지 않는다.
- DP와 범위 변환은 변수의 종류, 소유자, 차원과 변경 가능성을 확인한다. 정수 ID만 비교해 다른 필드의 근거를 쓰지 않는다. 참조 강제, 관측된 이전 상태, 0과 극단값을 포함한다.
- [검사 목록](docs/TEST_REPORT.md)에 맞춰 GCC와 Clang, 독립 제출본, 최신 334개 지문과 본문 없는 근거 파일을 확인한다. Windows는 Ctrl+Shift+A, Ctrl+Shift+K에서 후보, 비용, 실제 비교와 진단이 일치해야 한다. 코드 기준은 Git 트리와 패키지 SHA로 특정한다.

## 실행 가능한 의사코드 개발

- [원칙](docs/PHILOSOPHY.md)과 [M9~M17](docs/ROADMAP.md)에 따라 언어 기능, 참조 의미론, 증명된 변환, 경험적 성능을 분리한다. M0~M8 자료는 버전별로 보존한다.
- 사용자 가정은 증명으로 쓰지 않는다. 알 수 없는 상계는 UNKNOWN이다. `--strategy reference`로 접두 변환을 끈 결과, 독립 정답기와 네이티브 백엔드를 대조한다. [한계](docs/LANGUAGE_GAPS.md)에 참조 실행기가 지원하지 않는 타입도 기록한다.
- 팀 노트의 공개 근거는 여섯 단계로 관리한다. 알고리즘당 독립 검사와 실제 문제 적용을 구분한다. 추가 풀이와 성능 자료는 `solutions/extra`와 `benchmarks/results`에 두고 고정 320개 통계를 유지한다.
- [Windows 검사](docs/IDE_DESIGN.md)에서 편집·저장·재개 외에 Ctrl+Space, Ctrl+Shift+A, 복원 이벤트까지 확인한다.

## 기존 실전 트랙

- [현황](docs/HANDOFF.md)을 읽고 `python -B tools/select_boj.py`로 고정 분포를 검사한다. 문제 번호나 난이도를 임의로 바꾸지 않는다.
- 순수 풀이에는 외부 코드나 문제별 컴파일러 분기를 넣지 않는다. `solutions/boj/<번호>` 아래 `manual.ez`와 `library.ez`, 대조용 기준 코드를 구분한다. 팀 노트 원본, 문제 본문, 계정 정보, 실제 실패 입력 디렉터리나 바이너리는 커밋하지 않는다.
- 표준 모듈은 `stdlib/*.ez`에서 편집한 후 `python tools/embed_stdlib.py`로 내장본을 갱신한다. `make test test-cross`, `python tools/algorithm_coverage.py --check`와 `python tools/boj_progress.py --check`를 실행한다. Studio를 다시 빌드해야 내장 예제와 함수 목록도 바뀐다.
- `tools/boj_test.py`의 `--samples`는 개인 보관 예제 파일이다. 예제 없이 새로 실행하면 예제 통과를 가정하지 않는다. 두 제출 컴파일러에서 실행하고 데이터·소스 해시를 대조한다. 온라인 제출은 수행하지 않는다. 결과가 바뀌면 [10개 단위 기록](docs/BOJ_320.md)과 보고서를 같이 갱신한다.

버전 호환 기준은 **ez 0.9.0 · M8**이다. 언어 이름은 ez, 소스 확장자는 `.ez`, 컴파일러는 `ezc`, Windows 앱은 ez Studio다. 예전 확장자의 자동 인식·변환·실행은 지원하지 않는다. 독립 C++20 소스와 헤더는 [연동 규칙](docs/CPP_INTEGRATION.md)을 따른다. 개발판은 커밋과 [검증 기록](docs/HANDOFF.md)으로 식별한다.

M1 이후에는 [IR 계약](docs/IR_DESIGN.md), [백엔드](docs/BACKENDS.md), [최적화](docs/OPTIMIZATION.md)를 함께 확인한다. 파서는 C++을 만들지 않는다. 타입과 심벌은 HIR에서 확정하며 IR은 C++ 이름과 분리한다. 새 연산에는 음성 진단, 두 프로필, 독립 기대값 및 IR 대조 검사를 추가한다. 부호 있는 오버플로와 범위 밖 접근을 C++의 정의되지 않은 동작으로 넘기지 않는다. 오프라인 AOT 경로에 필수 VM·GC·LLVM·JIT를 넣지 않는다.

ez는 문제 제약을 풀이·검증·분석·제출에 일관되게 적용하는 PS 언어다. 핵심 기능은 설치 이후 오프라인 동작하며 GPT 의존성을 두지 않는다. 데스크톱은 별도 Rust 애플리케이션으로 유지한다.

M2 이후 입력과 배열을 바꿀 때는 [ProblemSpec](docs/PROBLEM_SPEC.md)과 [ADR 0006](docs/adr/0006-problem-domains.md)을 기준으로 한다. 필드·규칙·심벌 ID를 구분한다. 검증기·생성기·IR 평가기·AOT에서 구간 의미를 대조하고, 좌표가 같은 수치 범위여도 선언이 다른 음성 사례를 유지한다. 생성 시드와 표본을 변경하면 재현 근거를 함께 기록한다.

M3 이후 채점 변경은 [실행 명세](docs/EXECUTION.md), [구조 규칙](docs/SHRINKING.md), [ADR 0007](docs/adr/0007-runner.md)을 따른다. 정답기·판정기 오류를 후보 오답으로 계산하지 않는다. 프로필별 빌드 횟수, 원본·축소본의 실패와 수정 후 재생, 예산 0과 작은 예산, 시드 입력의 바이트 비교, 프로세스 정리와 측정 범위를 확인한다. 저장된 경로·명령을 자동 실행하지 않는다. 재현용 소스와 로컬 경로가 든 사례 폴더는 커밋하지 않는다.

M4 이후 [상호운용](docs/CPP_INTEGRATION.md)과 [자료구조](docs/STDLIB.md)를 바꿀 때는 [ADR 0008](docs/adr/0008-mixed-ps.md)을 확인한다. 외부 서명, 헤더 경로 및 원본 보호, 별칭과 뷰 수명, 빈 폴더에서의 단일 파일 재빌드를 검사한다. 명목 축과 구간 끝, 오버플로, 비가환 결합, 미사용 구현 제거와 복사 금지를 유지한다. [수기 C++ 비교](benchmarks/m4/README.md)에는 같은 입력과 연산, 네이티브 컴파일러와 옵션, 독립 정답을 사용한다.

## M5 Studio 변경

- [ADR 0009](docs/adr/0009-studio.md)에 따라 [작업 공간](studio/src/workspace.rs)은 원본과 미저장 버퍼를 구분한다. 실행용 사본에 상대 경로와 편집 내용을 반영한다. 외부에서 바뀐 파일을 덮어쓰지 않는다. 복구 데이터는 프로젝트 밖에 보관한다.
- [작업 관리](studio/src/client.rs)와 [CLI 연동](studio/src/runner.rs)을 분리한다. 프로세스 시작·대기·취소는 작업 스레드에서 처리한다. 취소된 요청이나 소스·헤더·설정 변경 이전의 결과로 화면과 제출 파일을 갱신하지 않는다.
- `run`·`verify`·`stress`·`replay`는 `ezc`의 JSON 판정과 종료 코드를 대조한다. 미비교와 빈 기대값을 구분하고 일괄 실행에서는 모든 샘플의 결과를 유지한다. 반례 재생은 현재 지정한 풀이와 판정 설정을 사용한다. 저장한 명령을 실행하지 않는다.
- 원본 루트의 `.ez-cases/`와 `.ez-export/`를 실행 사본·변경 감지·커밋에서 제외한다. 제출 파일은 Release C++20 한 개로 생성하고 기존 이름과 충돌하면 새 파일에 저장한다.

## M7 비용과 대화 변경

- [ADR 0011](docs/adr/0011-m7-cost-interaction.md)에 따라 [비용 단위](docs/COST.md)를 먼저 고정한다. Release IR의 분류와 계측을 대조하고 독립 계산한 사례로 분기·단락·조기 종료·미확인 상계를 검사한다. 미측정과 실제 0을 구분하고 상계를 얻지 못하면 `unknown`을 유지한다.
- [대화 규약](docs/INTERACTIVE.md)을 바꾸면 양쪽 자식의 한도·취소, 지연과 미전달, 순서와 종료, 원본 바이트와 재생의 첫 차이를 검사한다. 두 프로토콜은 [독립 대조](benchmarks/m7_interact.py)에서 확인한다. 기록에 든 바이트는 데이터로만 사용한다. 숨은 값과 원본 메시지를 담은 `*.record`는 커밋하지 않는다.

## M8 점화식과 Windows 배포 변경

- [점화식](docs/DP.md)과 [ADR 0012](docs/adr/0012-m8-dp.md)의 기준 계산 순서와 동률 처리를 유지한다. [독립 기대값](tests/test_dp_reference.py)과 [전략 검사](tests/test_dp_strategies.py)로 표의 값, 선행 좌표, 관측 결과와 실행 오류를 대조한다. 변환의 전제를 확인할 수 없으면 `reference`를 선택하고 `check --explain`과 Studio **Complexity**에 요청·선택·이유를 일관되게 표시한다.
- [Studio](docs/IDE_DESIGN.md)와 CLI는 [도구 탐색](docs/TOOLCHAIN.md)을 공유한다. 명시한 경로, 내장 도구, 시스템 PATH 순서를 지키고 프로젝트의 실행 파일을 자동 선택하지 않는다. Windows 빌드에 UTF-8 매니페스트를 링크한다. [Full 설치본과 Portable](docs/DISTRIBUTION.md)은 개발 도구를 PATH에서 뺀 상태로 [첫 실행](docs/INSTALLATION.md), F5, 내보내기, 도구 복원과 한글 경로를 확인한다. Lite와 CLI의 외부 컴파일러 요구 사항을 구분한다.

## 변경을 시작할 때

1. [현황](docs/STATUS.md), [목표](docs/VISION.md), [우선순위와 게이트](docs/ROADMAP.md)를 읽고 관련 코드와 테스트를 확인한다. 일정은 ROADMAP, 지원 문법은 [명세](docs/SPEC.md)·[문법](docs/GRAMMAR.md)·[타입](docs/TYPE_SYSTEM.md), 실행 증거는 [검사 기록](docs/TEST_REPORT.md)이 기준이다.
2. 먼저 변경 전 검사를 실행한다. 문법·타입·프로필·CLI 동작을 바꾸기 전에 명세와 수용 사례를 작성한다. 의미나 경계의 중요한 선택은 `docs/adr/`에 배경, 대안, 결과와 재검토 조건을 기록한다. 구현 전 제안은 반드시 분리한다.
3. 하나의 기능과 회귀 검사를 작은 로컬 Git 커밋으로 묶는다. 회귀·음성·경계·독립 oracle 검사와 실제 빌드 결과를 남긴다. 실패나 미측정은 구체적으로 표시한다. 문서·예제·상태를 함께 동기화한다.
4. 원본과 검증된 경로를 보존한다. 대체 프런트엔드는 진단·실행 동등성을 확보한 후 전환한다. `ezc check`, `ezc emit`, `--debug`, `--release`의 호환성을 지킨다. C++20 제출본은 단일 파일로 독립 빌드되어야 한다.

## 검증과 경계

- Windows 우선, Linux GCC/Clang 회귀, macOS 후속이다. 빌드 명령은 [README](README.md)를 따른다. `make test`와 `make test-cross` 또는 대응 Python 명령을 둘 다 실행한다. Rust 변경은 `cargo check --workspace --locked`와 `cargo test --workspace --locked` 후 `EZ_M5_EZC`로 실제 엔진 연동 검사도 실행한다. 의존성 캐시를 준비한 Windows에서 `.\benchmarks\m5_gui.ps1 -Ezc build/ezc.exe -Offline`으로 편집·실행·재시작과 지연을 확인한다.
- [M6 계약](docs/CONTRACTS.md)과 [추적 v1](docs/TRACE.md)은 구현 기준이다. 정적 증명·런타임 검사·유한 테스트의 근거를 구분한다. 관측점 이름·키·출현 순서, 접두사 잘림·중단, 복원과 재합류를 검사한다. Release의 IR과 제출본에 이벤트·버퍼가 없어야 한다. [계측 비용](benchmarks/m6_trace.py)을 바꿀 때에는 같은 입력의 독립 기대값으로 재측정한다. 형식 변경은 버전과 이전 로그 처리 정책을 함께 명시한다.
- Debug 전용 단언과 두 프로필의 필수 검사를 구분한다. 유효한 입력과 연산에서 두 프로필 결과를 대조한다. 유한 실험은 증명이 아니다. 비용·메모리·온라인 AC·지원 OS는 관측 근거를 붙인다.
- 심벌·도메인·순회 범위를 바꾸면 기존 접근 증거를 폐기하고 다시 분석한다. [Release 의존성 검사](tests/test_release.py)의 목록은 실제 필요한 도우미와 헤더를 확인한 뒤 변경한다. [M1 측정](docs/BENCHMARKS.md)의 입력·버전·실행 순서와 결과 검사 기록을 보존한다.
- [검증](docs/VERIFICATION.md)과 [C++ 연동](docs/CPP_INTEGRATION.md)의 프로세스 경계를 지킨다. 로컬에서 신뢰하는 코드만 자식 프로세스로 실행한다. 직접 자식의 시간·출력 제한은 격리 보장이 없다. CLI가 GUI 없이 작동하게 한다. JIT는 선택 기능이다.
- 저장소에 비밀키, 인증 정보, 개인 경로, 실행 파일, 캐시, 권리가 확인되지 않은 팀노트·문제 원문을 넣지 않는다. GitHub 프로젝트는 `ezh8n/ez`다. 원격 생성·push·공개 전환·배포·온라인 제출·라이선스 선택은 소유자 승인 범위에서만 한다. 기존 저장소를 덮어쓰지 않는다.
