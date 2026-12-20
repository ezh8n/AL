# ez Algorithm-Oriented Programming 개발판 인계

## aee5d8a 이후의 변경

| 기준 | 구현과 재검사 |
|---|---|
| [59d678d](https://github.com/ezh8n/ez/commit/59d678d) | [다변수 상계](MULTIVARIATE.md). `ezc plan examples/cost/axes.ez --json`에서 축별 입력과 누적 할당, 동시 공간을 비교한다. |
| [d9d5a11](https://github.com/ezh8n/ez/commit/d9d5a11) | [동적 행 거리](DYNAMIC_DP.md). k와 p를 맞바꾸거나 같은 값으로 놓고 `ezc compare examples/functions/dynamic_dp.ez --release`를 실행한다. |
| [b7df0ee](https://github.com/ezh8n/ez/commit/b7df0ee) | [모듈 공개 경계](MODULE_VISIBILITY.md). `examples/visibility/main.ez`가 외부 트레이트 구현을 제공하는 모듈을 직접 가져온다. 파일 하나만 옮기면 의존성이 누락된다. |
| [291fa58](https://github.com/ezh8n/ez/commit/291fa58) | 명시적 행 루프의 초기화 시간은 높이로, 저장 공간은 순환 주기로 제한한다. 일반 행 전개와 별도 커널을 구분한다. |

[dcca806](https://github.com/ezh8n/ez/commit/dcca806)에서 Windows Studio는 DX12를 기본으로 사용한다. 로컬 배포용 Studio 트리는 `0936e1b55fad2c0629fe361b4001446c543cefe9`이다. [독립 VM](https://github.com/ezh8n/ez/actions/runs/50631060123)에서 별도 일반 계정의 시작 메뉴와 창 두 번, 세션 복원 및 제거를 확인했다. 개발 도구가 사전 설치된 Server 2022로 네트워크를 차단하지 않았다.

[598e03e](https://github.com/ezh8n/ez/commit/598e03e)에서 계측 코드를 포함하는 Studio 트리 `dfd5ff83801f5a1d415e5de1125f23d8f5a22a65`를 복원했다. 로컬 배포본 이후 Rust 소스 변경은 `gui-tests` 전용이다. [계측 결과와 실패 기록](TEST_REPORT.md#이번-windows-11-개발판)에서 편집 지연을 확인한다. [일반 계정 재검사](https://github.com/ezh8n/ez/actions/runs/50639325244)는 GUI가 실패해도 제거와 사용자 파일 검사를 계속하며 원래 성능 기준을 유지한다. 데스크톱 보고서의 `checks`, `stage`, `edits`를 함께 읽어야 한다. `gui_tested`만으로는 성능 통과를 뜻하지 않는다.

최종 컴파일러 트리는 `d908849ef993615663a8976b79c85b1f38f15c10`이다. 고정 풀이 트리 `f70f0234f7d9dee35320ad7f22e452daecbb47d4`는 aee5d8a와 같다. [전체 검사](TEST_REPORT.md)와 [실행 자료](../benchmarks/results/axes-regression.json)에는 단계별 컴파일러와 재사용한 바이너리 수가 있다. 소스와 입력의 비교 지문은 전 단계가 같다.

### 다음 개발을 위한 확인 순서

1. 두 도구에서 `make test`, `make test-cross`, `make test-composition`을 실행한다. `tools/check_followup.py --ezc build/ezc --corpus`는 첫 축 결과와 현행 결과를 모두 대조한다. `tools/check_measured.py`는 동적 행 및 모듈 성능 측정에 쓴 생성물도 재생성한다.
2. Windows는 [배포 검사](DISTRIBUTION.md)에서 빌드, 격리 설치, 별도 사용자의 기본 설치를 구분한다. 실제 VM용 계정 생성 스크립트는 로컬에서 실행하지 않는다. 로컬에서는 `scripts/test-distribution.ps1`과 `benchmarks/m5_gui.ps1`을 사용한다.
3. [로드맵](ROADMAP.md)에 남은 복합 거리식의 양수 증명, 과거 행의 복수 관측, 분기 재귀, 소유 값의 복제 비용과 Studio의 모듈 별칭 해석은 별도 확장이다. 기존의 enum·구조체 내보내기 제한도 유지한다.

---

## c7ed4d3 이후의 변경

컴파일러 기준은 [cd9df53](https://github.com/ezh8n/ez/commit/cd9df53)이다. `compiler` 트리는 `f1442c10c1b0078464c1f01a3d5c48f3110d668f`이고 Studio 트리는 `2f45751c5d00b66770a31f62b895dfc6660b9f77`이다. Windows 바이너리의 버전은 계속 0.9.0이다. 다른 빌드와 구별할 때 [로컬 패키지 해시](../benchmarks/results/future-sha256.txt)와 [VM 기록](DISTRIBUTION.md)을 분리한다.

| 작업 | 근거와 재현 위치 |
|---|---|
| ff594d5, 01fbe0f, cd9df53 | [환경을 소유하는 클로저](ESCAPING.md). 인자 계산 도중 바뀌는 값, 임시 레코드의 수명, 기존 생성자 이름을 회귀에 포함했다. |
| 09dc96c | [여러 선행 행 DP](WINDOW_DP.md). `ezc check examples/functions/window_dp.ez --explain`에서 선택한 행 수와 이유를 확인한다. |
| 44762d8 | [생산 위치에서 누적하기](MULTI_YIELD.md). 수기 C++, 검사 유지, 최종 전개 및 이전 버전을 대조한다. |
| 2bb1736 | [행렬 사슬](MATRIX_COST.md). 경계값이 양수인 경우 `benchmarks/interval/one.ez`로 실행한다. 범용 구간 연산과 기존 11049 풀이는 그대로 남겨 두었다. |
| df05f8a~40c8d40 | [Windows 설치 경로](DISTRIBUTION.md). 독립 VM에서 전달 파일 검증과 설치를 통과했다. [실행 기록](https://github.com/ezh8n/ez/actions/runs/50621802142)과 로컬 패키지 지문을 구분한다. |

### 다시 확인할 때

1. GCC와 Clang에 대해 `make test`, `make test-cross`, `make test-composition`을 각각 실행한다. 새 컴파일러로 내보낸 소스는 `tools/check_measured.py`, `benchmarks/interval/verify.py`, `tests/test_multi_yield.py --verify`로 확인한다. 이전 생성물도 대조하려면 마지막 명령에 c7ed4d3의 `--baseline-ezc`를 지정한다.
2. `tools/boj_test.py`를 양쪽 컴파일러로 실행하고 `tools/m15_regression.py`에서 320문제, 334개 풀이, 입력 2,507개와 각 지문을 대조한다. 로컬 예제 원문이나 실사용 작업 폴더를 커밋하지 않는다.
3. 다음 확장은 [로드맵](ROADMAP.md)의 열린 항목 중 다변수 비용·동적 거리 DP와 모듈 공개 경계를 우선 검토한다. 행 재사용은 임의의 의존 그래프에 대한 최적 일정을 보장하지 않는다. 클로저의 런타임 호출은 비용을 추측해 채우지 않는다. 기존 [Studio 과제](STUDIO_TYPES.md)도 별도다.

---

## a52fe1f 이후의 변경

[검사 기록](TEST_REPORT.md)에 재실행과 제한 초과를 구분했다. ezc와 Studio 모두 호환 버전 0.9.0을 사용한다. 실행 파일의 버전만으로 변경분을 식별하기 어려우므로 Git 트리와 배포물 해시를 확인한다.

| 작업 | 최초 커밋 | 확인할 위치 |
|---|---|---|
| 소유권 기반 제네릭 제약 | 71893c2 | [추론과 명시적 특수화](BOUNDS.md) |
| 참조와 이동 환경 | f07b969 | [이름 가림·별칭·수명 경계](LIFETIMES.md) |
| 중첩 범위의 여러 생산 지점 | 2e65d87 | [재개와 조기 종료](MULTI_YIELD.md) |
| 한 행 전략의 자동 선택 | cb1169b | [덮어쓰기 전제와 관측 범위](FORWARD_DP.md) |
| Studio 교체안 검사와 호출 그래프 | a2d766e | [추천 규칙과 이동 경로](STUDIO_TYPES.md) |
| Release 산술·전체 표·복원·재귀 최적화 | 4049ad9 | [기존 초과 18행의 두 측정](PERF_NEXT.md) |
| 원자료와 내보낸 소스 대조 | d4876a3 | [생성물 검사](../tools/check_measured.py) |

컴파일러 트리는 `475eeee9a3e9e9c28f3692fd1d423abf50eccb0d`, Studio 트리는 `2f45751c5d00b66770a31f62b895dfc6660b9f77`이다. 이전 96행 보고서를 다시 생성하면 최초 측정값을 얻는다. 18행의 변경 후 기록은 별도 보고서에 있다. 전체 판정은 [로드맵](ROADMAP.md)의 개별 범위를 따른다.

### 이어서 확인할 일

1. 생산자가 재개할 때의 분기와 산술 검사 비용을 각각 측정한다. 소비자의 break·continue·return과 예외 위치를 유지하고, 중단 이후 식을 먼저 계산하지 않는다.
2. [11049](SCHEDULES.md)의 대칭 저장과 분할 인덱스 계산을 분리한다. [한 행 조건](FORWARD_DP.md)은 구간 DP 적용 근거가 아니다.
3. 여러 줄로 쓴 콜백과 모듈 별칭까지 컴파일러의 선언 위치를 Studio에 전달한다. 정적 추천이 없을 때도 사용자가 편집하고 검사할 수 있어야 한다.
4. 보관 가능한 함수 환경, 트레이트 공개, 다변수 비용, 독립 설치 환경은 각각 별도 검증이 필요하다. 증명할 수 없는 비용은 UNKNOWN으로 둔다.

아래는 a52fe1f까지의 인계 기록이다.

## 구간 분할 추가 검사

[두 문제에 사용한 사용자 모듈](SCHEDULES.md)은 앞서 지적한 11049 병목을 줄인다.
두 좌표를 직접 순회하고 표를 대칭으로 저장했을 때 기본 수기 C++20 대비 1.625배와 1.469배였다.
다음 비교에서는 대칭 저장과 구간당 곱을 각각 분리하고 산술 및 배열 검사 비용을 확인한다.
`make test`에 행렬 66건과 파일 합치기 159건을 추가했다. Windows의 번들 도구로도 각 프로그램을 두 번씩
빌드해 행렬 90, 최대 크기 62,375,000,000과 파일 합치기 300, 빈 열의 0을 확인했다.
이 예제는 저장소의 benchmarks/interval에 둔다. 컴파일러, 패키지 및 기존 22개 풀이의 변경은 없다.

## 합성 개편 인계 · 2026-12-20

1. [현황](STATUS.md), [남은 완료 조건](ROADMAP.md), [대표 25개 사례](COMPOSITION_CASES.md)를 먼저 본다.
   컴파일러 9d5e44f의 트리는 `c60ec952bb412313f9992c14b2453af9968cead5`,
   Studio db5c837의 트리는 `d1e6b8a24c9326cef3b8b969aa810c0d5ab934c3`이다.
   이전 0.9.0과 버전 문자열이 같아 패키지와 소스 지문으로 구별한다.
2. 언어 코어는 사용자 정의 구현의 타입 확인과 실행 의미를 맡는다. 특수화와 도달성 제거 전에
   항목당 실행 순서를 보존한다. 새 전이와 구간 작용, DP 선행 관계는 각각
   [traversal](TRAVERSAL.md), [aggregation](AGGREGATION.md), [schedules](SCHEDULES.md)를 우선 사용한다.
   변경 내용은 `python3 -B tools/embed_stdlib.py`로 반영하고 카탈로그와 코퍼스 생성기도 함께 확인한다.
3. 처음에 새 모듈 세 개를 등록하지 않아 목록 검사가 실패했다. stdlib/catalog.json의 modules와
   roadmap 양쪽을 갱신했다. 첫 생성기 구현에서는 yield를 함수명으로 쓰는 코드 및 Generator 구조체가
   거절됐고, each가 0이 아닌 하한을 무시했다. [호환 예제](../examples/functions/iterator_compat.ez)와
   [검사](../tests/test_streams.py)를 유지한다. Clang 12844 첫 한도 미달과 Windows 동시 실행 실패는
   [검사 기록](TEST_REPORT.md)에 남겨 두었다.
4. 다음 순서는 (a) 조각별 타입 제약·소유권과 트레이트 공개 범위, (b) 소비자 조기 종료를 유지하는
   다중 yield와 검사한 저장소의 교체, (c) 11049의 상태 번호·분할 순회 특수화, (d) 신규 IR의
   호출 문맥별 별칭·비용과 Studio 상호 탐색, (e) 추가 문제와 독립 환경의 배포 시험이다.
   11049는 단순 구간별 C++와 같은 점화식을 두고 먼저 전이 횟수, 나눗셈, 경계 검사와 데이터 배치를
   분리해 측정한다. 근거 없는 검사 제거를 피한다. 12865의 작은 입력과 함수 합성·복원도 계속 비교한다.
5. 사설 입력 없이 공개 환경에서 `make test`, `make test-cross`, `make test-composition`을
   GCC와 Clang으로 각각 실행한다. 사설 입력과 별도 빌드 경로가 있는 환경에서만 전체 쌍 대조를 추가한다.
   `python3 -B tools/composition_report.py --out build/composition.html`로 비교표를 만든다.
   원문·세션·설치 파일과 로컬 경로가 포함된 로그는 버전 관리에서 제외한다.

아래는 개편 이전의 인계다.

## 이전 인계 · 5c69f60

1. [상태](STATUS.md), [실행 예제](FOLLOWUP.md), [검사 기록](TEST_REPORT.md)을 먼저 확인한다. 컴파일러 디렉터리 Git 트리는 `8751de748930174629fbd59861a93fd9610ef395`, Studio는 `28b7b5a9fffdad7aecd565fae6d404d034a5ae75`이다. 버전 0.9.0은 호환 번호다. 소스 및 패키지 해시로 개발판을 구별한다.
2. [Box](RECURSIVE_TYPES.md)는 포인터 경계로 재귀를 끊고, [캡처](CAPTURES.md)는 바인딩 위치에서 값을 한 번 평가한다. 컨테이너 원소의 소유권을 취할 때 인덱스와 front/back/top을 동일하게 다룬다. 바깥 콜백의 환경이 필요한 경우 호출 지점에 진단한다. 사용자 재귀와 깊은 복제의 스택 한도는 남았다.
3. [연산](ALGORITHM_BODIES.md)을 늘릴 때 Direct와 독립 정답부터 추가한다. checked와 wrapping의 실패 시점이 다르므로 전략 허용 조건을 공유하기 전에 증명한다. 다음 확장 대상은 상태 여러 개와 연산의 조합이다. [비용](COST_INFERENCE.md)은 서로 독립인 입력 크기와 감소하는 분기 재귀, [DP](DP_EXPANSION.md)는 여러 상태의 의존성과 시간·공간 목표의 상충을 먼저 다룬다.
4. 각 컴파일러 빌드를 다른 경로에 두고 [회귀 기록](../benchmarks/results/follow-regression.json)과 같은 절차로 검사한다. 출력 내용과 입력 지문이 같아도 컴파일러나 검사기 지문이 다른 쌍은 버린다. Windows는 번들 doctor 성공 후 네이티브 테스트와 GUI를 별도 폴더에서 실행한다. 예제 입력 원문과 캐시는 커밋하지 않는다.
5. [M16~M20](ROADMAP.md)의 일반 함수 검증, 팀 노트별 실전 근거, 에디터의 타입 정보, 비용 목표 초과와 독립 설치 환경은 각각 증거가 생길 때 갱신한다. 기존 320문제 목록과 모든 변형을 유지한다.

이하 기록은 과거 개발판에 한정한다.

## 이전 개발판 34cc2e8의 시작점

1. [상태](STATUS.md), [명세](SPEC.md), [단계별 잔여 범위](ROADMAP.md)와 [한계](LANGUAGE_GAPS.md)를 먼저 읽는다. 기준선 f9eccb3의 334개 제출본을 보존했다. 현재 컴파일러 트리는 15de58fe69f7c521ca9e9472d2c443f663d42e71, Studio 기능 커밋은 d7b9ab9다.
2. [실행 계획](EXECUTION_PLAN.md)의 예제로 전략·참조·비용을 확인한다. [의도한 오답](../tests/test_plan_verification.py)과 [상태 버전](../tests/test_history.py)을 함께 실행한다. DP 항목의 전제는 배열 심벌과 축을 모두 확인해야 한다. 임의 구조체 필드에 근거를 재사용하지 않는다.
3. 각 도구에서 make test test-cross, Linux에서 make test-ps, python -B tools/plan_exports.py --ezc build/ezc를 실행한다. [증거 생성기](../tools/boj_progress.py)의 --write로 문서를 갱신하고 --check로 일치를 확인한다. 고정 문제 목록을 변경하지 않는다.
4. 배포 준비 중인 폴더에 Rust 검사를 먼저 연결하지 않는다. 번들 doctor에서 버전, C++20, i128 및 실행 성공을 확인한 뒤 [Studio 검사](STUDIO.md)와 tests/test_windows_math.py, tests/test_windows_plans.py를 별도 작업 폴더로 실행한다. API 입력에 실제 실행 시간이 포함되는 경우 컴퓨터의 동시 부하도 기록한다.
5. 다음 단계는 사용자 정의 연산의 순수성·대수 조건을 유지하는 명세 본문, 임의 함수 쌍의 검증, 비용 차원과 의존 DAG 확장이다. [표준 라이브러리](PS_LIBRARY.md)의 실전 증거가 부족한 119항목을 개별 확인하고, [성능](PERFORMANCE_PS.md)의 목표 초과도 미해결로 둔다. 별도 클린 OS와 네트워크 차단 검증이 필요하다.

아래는 이전 개발판의 이력이다.

## 확인 순서

1. [현재 상태](STATUS.md)와 [로드맵](ROADMAP.md)을 읽고 `make test test-cross`를 GCC와 Clang 각각의 깨끗한 빌드에서 실행한다. Linux의 `make test-ps`는 최대 입력과 [추가 8문제](M14_APPLICATIONS.md)를 포함한다.
2. `ezc explain solutions/extra/35159/auto.ez --json`과 같은 명령의 `--strategy reference` 출력을 대조한다. 실제 측정 시에는 최대 길이에서 직접 O(N²) 참조를 실행하지 않는다. 작은 입력으로 참조와 독립 정답기를 비교한 후 최대 입력은 선형 풀이끼리 대조한다.
3. `python -B tools/algorithm_coverage.py --check`와 `python -B tools/boj_progress.py --check`로 근거를 확인한다. [미완료 119항목](TEAMNOTE_COVERAGE.md)은 실제 사용한 문제와 두 컴파일러의 한계 실행 자료를 갖추기 전까지 TESTED를 유지한다. 팀 노트 원본과 비공개 예제 입력은 포함하지 않는다.
4. Windows Full을 빌드한 뒤 `python -B tests/test_windows_math.py --ezc PATH_TO_FULL/ezc.exe --out native.json`으로 공용 도구 경로 없이 확인한다. [GUI 절차](IDE_DESIGN.md)는 활성 작업이 있는 편집, 전략 비교, 복원, 중단, 재시작을 검사한다. 설치형과 Portable은 동일한 원본에서 패키징한다. [배포 규약](DISTRIBUTION.md)을 유지한다.
5. 다음 우선순위는 미지원 [언어 기능](LANGUAGE_GAPS.md), 비용 상계 확대, 개별 알고리즘 최대 입력 근거 보강과 독립 Windows 환경 실험이다. 초기 측정과 기준선은 보존한다.

코드 기준은 `5102ce4`의 수치 처리, `90a6c6f`의 수열·집합, `1b79b45`의 접근 위치, `9b91b4a`의 최종 모듈 소스와 `cbaa586`의 Studio다. JIT는 별도 장기 평가 과제다.

## 이전 실전 트랙의 이력

기존 평가 순서 수정의 검증 대상은 `ff55041`이다. GCC와 Clang에서 갱신된 평가 순서 회귀를 통과했고 Windows·Linux에서 M2 지문 36개와 격자 20,000개가 일치했다. Windows에서 패키지 설치·갱신·제거, Portable 실행, Lite와 CLI 분리, 내장 도구와 Studio 재시작을 검사했다. [검증 보고서](TEST_REPORT.md)와 [배포 결과](../benchmarks/results/ps-distribution.json)를 확인한다.

M8 0.9.0 기준선은 `d54a151`이다. 실전 트랙은 Phase 6의 안정화 단계다. 기존 Windows 일체형 도구 환경을 유지한다.

| 증거 | 검사 범위 |
|---|---|
| `68cbcca`, `d5cf951` | 고정 문제 선정과 팀 노트 분류 |
| `55ae0b6` | 10999 세 변형과 구간 문제 5개 |
| `a1ad1e3`, `88e471c`, `714baa8` | Bronze, Silver, Gold |
| `5804c90`, `854772a`, `151c031`, `f8ec13e` | Platinum과 Diamond를 포함한 320개 최초 검증 |
| `d0c8e58`, `b626592` | 16모듈과 이중 풀이를 포함한 334개 재빌드 |
| `9a79325`, `44eef09` | 벡터 성장, 문자열 대여, 다항식 및 제곱수 경계 수정 |
| `5bb8ac2`, `11bd652` | Studio 탐색, 생성 코드 334개 대조와 진행률 검사 |
| `8c51160`, `0f4e66e` | 초기 전수 검증과 12865의 [루프 검사별 비용 측정](LOOP_CHECKS.md) |
| `496a8ad` | 감소 반복문 최적화, Windows 재배포 검사, 소스 ZIP에서 334개 풀이 재빌드 및 입력 2,507개 대조 |

[10개 단위 전체 기록](BOJ_320.md)과 [문제별 JSON](../solutions/progress.json)이 완료 목록이다. 로컬 미해결 0, 공식 채점 미확인 320이다. 최초 병렬 검사에서 시간 경고 10건, 단독 재검사에서 4149와 17104의 재현 가능한 시간 초과를 확인했다. 최적화와 재검사 후 해당 입력에 남은 경고는 0건이다. 18870은 중복 제거 후 정렬된 구간의 길이를 바로잡았다. Windows의 CRLF 비교 실패는 출력 비교 경계에서 정규화했다.

12865의 반복문 비용을 분리하고 [조건부 범위 증명](OPTIMIZATION.md)을 적용했다. 최대 입력에서 [시간·메모리 목표](PERFORMANCE_PS.md)를 두 문제의 8개 비교 모두 충족했다. 유일하게 바뀐 생성 소스는 12865의 두 변형이며 각각 GCC와 Clang에서 다시 빌드하고 검증했다.

**다음 작업**은 [언어 공백](LANGUAGE_GAPS.md) 중 구조체 배열 뷰와 중첩 컨테이너를 확장하고 [팀 노트 빈 항목](TEAMNOTE_COVERAGE.md)을 순서대로 검증하는 것이다. 새 문제를 더하기 전에 `python -B tools/boj_progress.py --check`와 `python -B tools/boj_exports.py --ezc build/ezc`를 실행한다. [회귀 절차](TEST_REPORT.md)를 참고한다.

[현재 상태](STATUS.md) · [검증 기록](TEST_REPORT.md) · [로드맵](ROADMAP.md) · [배포](DISTRIBUTION.md)

## M8에서 이어받은 후속 과제

ez 0.9.0의 [선언식 DP](DP.md)는 명시적 전략과 참조 전개를 함께 제공한다. `check --explain`과 `profile`의 선택 결과를 일치시키고 추적·계약에 쓰인 좌표도 변환 전에 확인한다. 순서·동률·실패 위치를 보장할 수 없을 때는 전개를 유지한다. 사용자 소스는 `.ez`만 받는다.

1. GCC와 Clang의 별도 빌드 폴더에서 `make test test-cross`를 실행하고 [실제 엔진을 포함한 Studio 검사](IDE_DESIGN.md)를 수행한다. [성능 비교](BENCHMARKS.md)의 원시 입력 해시와 논리 지표를 보존한다.
2. M7 [프로토콜과 재생](INTERACTIVE.md), M6 [추적 v1](TRACE.md), M3 [반례](SHRINKING.md)를 그대로 읽을 수 있어야 한다.
3. [Full 배포판](INSTALLATION.md)을 개발 도구와 네트워크가 없는 새 Windows x64 일반 사용자 환경에서 대화식으로 설치한다. 첫 F5와 C++20, 연결·바로가기, 재설치와 제거, 설정 보존을 확인한다. [격리 설치 시험](../scripts/test-distribution.ps1)의 범위와 구별한다. 공개 릴리스는 별도 승인 후에만 진행한다.

## 이전 계획에서 분리한 장기 평가 기준

- [C++ 연동 설계](CPP_INTEGRATION.md)에 따라 Clang-Repl과 Cling을 Windows 배포 용량, 지원 범위, 라이선스, 유지보수 비용으로 비교한다. 별도 프로세스의 세션에서 재시작, STL, 오류와 비정상 종료 복구, 엔진이 없는 경우를 검사한다. Full의 기본 AOT 경로에 선택형 JIT 의존성을 추가하지 않는다.
- [문제 목록](../benchmarks/corpus.csv)을 출발점으로 1,000문제 목표의 층화 표본과 제외 규칙을 고정한다. 문제별 해법·판정·재현 자료, 미검증 항목과 누락을 함께 남긴다. 실전 제출은 별도 권한과 대회 규정을 확인한다.
- JIT 첫 요청과 재사용, AOT의 토큰 비율 0.50 이하와 시간 비율 1.10 이하 목표, 꼬리 지연·메모리·작성 및 디버깅 비용을 분리해 보고한다. 알고리즘이 다른 결과는 언어 오버헤드로 분류하지 않는다.
