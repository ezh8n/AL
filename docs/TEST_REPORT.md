# ez 0.9.0 개발판 검사 보고서

## M9~M23 · 다변수 비용, 동적 DP와 공개 경계

| 단계 | GCC 13.3과 Clang 18.1에서 각각 검사한 범위 |
|---|---|
| [다변수 분석](MULTIVARIATE.md) | Debug·Release 75개 크기, 카운터 5개 입력, 기존 정적 계획 32개와 프로파일 16개를 대조했다. 334개 모두 첫 축 결과를 보존했다. 시간 상계를 얻은 풀이는 51개에서 62개로, 공간은 140개에서 162개로 늘었다. |
| [행 의존성](DYNAMIC_DP.md) | 동적 109개 조합과 고정 153개 조합에서 각각 점화식 5개 × 전략 3개 × 프로필 2개를 독립 전개와 비교했다. 직전 행 81가지와 기존 물건 선택 227개, 수열 128개도 검사했다. |
| [제네릭·트레이트](MODULE_VISIBILITY.md) | 정상 입력 31개와 오류 33개, 기존 저장 제약 오류 16개와 트레이트·선택지 오류 18개를 확인했다. 8,000,001회 입력에서 단일 파일과 네 파일 프로그램의 실행 파일이 도구별로 같았다. |
| 비용과 행 계획 통합 | 각 예제의 IR에 실제 반복문과 배열이 있는지 확인했다. 다섯 표의 셀 상계 258·270·360은 프로파일 상계와 일치한다. 별도 커널을 사용하는 LIS는 UNKNOWN을 유지했다. [합성 검사](../benchmarks/results/axes-composition.json)는 탐색 9문제, 구간 8문제와 추가 법칙, 일정 7문제를 두 도구에서 모두 통과했다. |

[단계별 회귀](../benchmarks/results/axes-regression.json)의 각 행은 320문제·334개 풀이에 대해 예제 502개를 포함한 입력 2,507개를 대조한 결과다. `visibility`에서는 바이너리 캐시 없이 도구별로 334개씩 새로 빌드했다. `axes`, `dynamic`, `rows`에서는 생성 C++ 지문으로 일치한 324개를 재사용하고 구간 6문제의 10개 풀이를 다시 컴파일했다. 마지막 단계에서도 [전체 C++ 지문](../tools/boj_exports.py)은 `30eebd2312290e80898788d9c634adf8428e7039002c3e85d4728f26f3dd7da6`이었다. 동일 풀이·입력 대조값은 `d2ac1c8106db94e3fb2c0843008644744d9a01999ca5853d9b7909e447c912a1`이다. 병행 부하 중의 최대 입력 관측값은 회귀 한도 확인에만 사용했다. 온라인 제출은 하지 않았다.

## 이번 Windows 11 개발판

| 검사 | 근거 |
|---|---|
| [기존 320문제](../benchmarks/results/axes-windows.json) | 줄바꿈을 정규화한 새 생성물의 지문 334개가 일치했다. 기존 MinGW 실행 파일로 예제 521회, 경계 332회, 난수 332회, 전수 2회를 실행했다. |
| [번들 Clang](../benchmarks/results/axes-native.json) | 34개 사례를 42회 새로 빌드했다. 시스템 폴더만 PATH에 남긴 채 다변수 606, 동적 행 1,298, 공개 제약 423840과 1을 확인했다. 동적 행의 순환 표와 전체 표가 동일한 결과를 냈다. |
| [설치형과 Portable](../benchmarks/results/axes-distribution.json) | 기본 폴더를 건드리지 않는 격리 경로에 설치했다. 설치형 3,143ms, Portable 1,405ms에 첫 창이 응답했다. 설치본의 템플릿 빌드는 7,778·4,167·3,477ms였다. 최초 에디션 검사에서 명시적 GCC 선택에 실패했다. 동일한 파일로 다시 실행해 번들·명시적 경로·PATH 순서, Lite·CLI와 누락된 DLL 및 컴파일러 진단을 통과했다. |
| [Rust 작업 공간](../benchmarks/results/axes-rust.json) | 번들 Clang을 사용해 무시하도록 표시된 테스트까지 단일 스레드로 실행했다. 별도 실행에서 84개 모두 통과했다. 194.24초가 걸렸다. |
| [편집 첫 측정](../benchmarks/results/axes-frames-first.csv) 및 [재측정](../benchmarks/results/axes-frames.csv) | 동일한 1만 줄 문서에서 각각 86개 중 24개가 백그라운드 작업 중이었다. 입력부터 다음 프레임까지의 p95는 첫 측정 75.249ms로 실패했다. 재측정은 p50 8.372ms, p95 15.204ms, 최대 28.773ms로 통과했다. |

편집 지연은 프레임에 입력을 받은 시점부터 다음 프레임 시작까지의 구간이다. 화면에 실제 빛이 표시될 때까지의 시간은 측정하지 않는다. 매회 전체 표본에서 오름차순 ⌈0.95n⌉번째 값을 사용한다. 작업 중 p95는 첫 측정 49.917ms, 재측정 12.903ms다. 작업이 없는 동안은 각각 91.785ms와 15.204ms다. 단 한 번의 통과로 재현성을 판단하지 않는다.

### 재검사 이력

- [초기 VM](https://github.com/ezh8n/ez/actions/runs/50630109145)에서 첫 창을 열기 전에 종료됐다. [DX12 적용](https://github.com/ezh8n/ez/actions/runs/50631060123) 뒤 일반 계정에서 두 창과 재설치 및 제거까지 통과했다.
- [계측용 프로그램 추가](https://github.com/ezh8n/ez/actions/runs/50632328337) 뒤 판정 검사가 한 번 실패했다. [같은 설치 파일과 계측 파일](../benchmarks/results/axes-recheck.json)을 새 VM에서 재실행한 결과는 86표본 중 실행 중 24개, p95 31.467ms였다. [다른 VM](https://github.com/ezh8n/ez/actions/runs/50633914285/job/156241212929)은 같은 입력 응답 기준에서 155.112ms로 실패했다. 호스팅 장비 전반에서 지연 상계를 보장할 수 없다.
- [후속 검사](https://github.com/ezh8n/ez/actions/runs/50634313712/job/156242840767)는 5단계에서 편집 중인 이전 작업의 판정이 비어 있었다. 같은 프레임에서 `poll`이 판정을 전달하고 편집기가 직전 결과를 지울 수 있었다. [수정한 검사](../studio/src/probe.rs)는 전달 시점에 제출 리비전과 현재 리비전이 다르고 실제 판정이 STALE인지 확인한다. 편집 직후 이전 출력이 비어 있는지도 확인한다. 테스트 창에서는 합성 입력과 렌더러 캡처만 처리한다. 테스트용 훅은 사용자용 빌드에서 제외한다.
- 로컬 최초 GUI 검사에서는 C++ 샘플이 2,010.96ms로 2초 제한을 넘겼다. 다음 실행은 같은 샘플을 통과했으나 추적 검사 중 CANCELLED를 받았다. 로컬 Rust 검사도 병행 작업 중 두 번 같은 샘플 테스트가 TLE를 보고했다. [독립 Windows 빌드](https://github.com/ezh8n/ez/actions/runs/50634313712/job/156240005699)에서는 같은 테스트를 포함해 84건을 21.26초에 통과했다. 시간 제한과 입력 응답 판정 기준은 변경하지 않았다.
- [f70cfb0의 GUI 검사](https://github.com/ezh8n/ez/actions/runs/50635708172/job/156246666460)에서 두 번의 기본 실행, 세션 복원과 계측 시나리오는 끝났으나 p95가 203.576ms였다. [동일 빌드 재실행](https://github.com/ezh8n/ez/actions/runs/50635708172/job/156248187936)도 159.066ms로 기준을 넘겼다.
- [b444c7a](https://github.com/ezh8n/ez/actions/runs/50637758258/job/156253639332)의 DX12 Mailbox와 디더링 해제 실험은 VM p95가 165.133ms였다. 로컬은 대화 기록 재생 2,034.47ms로 제한을 넘겨 편집 최종값을 얻지 못했다. 이 변경을 철회하고 기존 화면 설정을 유지했다. 시간 초과의 원인을 렌더러로 단정할 수 없다.
- [598e03e 배포 재검사](https://github.com/ezh8n/ez/actions/runs/50639325244)는 편집 지연이 기준을 넘더라도 제거 및 프로젝트·세션 보존을 확인한 후 실패를 보고한다. 작업 중과 대기 중 p95도 따로 남긴다. [실행별 상태](https://github.com/ezh8n/ez/actions/workflows/windows-distribution.yml)는 산출물을 만든 커밋과 함께 확인한다.

## M9~M23 · cd9df53 통합 검사

- [클로저](ESCAPING.md)는 GCC와 Clang에서 각각 Debug·Release 384개 입력을 독립 계산과 비교했다. 실행 오류 3개와 잘못된 프로그램 16개를 검사했다. 추가 검사에서 뒤 인자가 배열을 변경하면 앞서 평가한 원소도 바뀌는 반례를 찾았다. 수정 후 결과가 `7 7`에서 `3 7`로 바뀌었다. 임시 구조체의 함수 필드를 호출할 때도 참조가 만료되지 않는다. `closure`라는 기존 레코드·열거형 생성자도 확인했다.
- [여러 선행 행](WINDOW_DP.md)은 153개 크기 × 점화식 5개 × 전략 3개 × 프로필 2개를 두 컴파일러로 대조했다. 별도 IR 표본, 관측값, 셀 수, 잘못된 행·열·오버플로 진단과 직전 행 전략 81개 크기를 확인했다. 천만 칸의 표를 3만 칸으로 줄였지만 4행 전략이 시간 중앙값에서는 약간 앞섰다.
- [다중 yield](MULTI_YIELD.md)는 중첩 입력 256개와 누적 160개, 조기 종료·진단·실패 순서를 확인했다. 이전 컴파일러와 통합본으로 측정한 각 C++ 파일을 재생성하고 지문을 대조했다. [행렬 사슬](MATRIX_COST.md)은 구현별로 정상 입력 90개, 잘못된 입력 7개, 모듈 호출 10개와 오버플로 2개를 두 도구의 Debug·Release에서 확인했다. 생성물 12종, 기존 행렬 66건과 구간 합치기 159건도 대조했다.
- [`make test-composition`](../benchmarks/results/future-composition.json)은 양쪽 컴파일러에서 탐색 9문제, 구간 8문제, 일정 7문제를 검사했다. c7ed4d3 이후 `solutions/`의 Git 차이는 없다. [첫 대조](../benchmarks/results/future-paired.json)는 도구별 324개를 출력 지문으로 확인한 바이너리에서 실행했다. 나머지 6문제의 10개 풀이는 새로 빌드하고 [최대 입력](../benchmarks/results/future-limits.json)도 실행했다. 12844의 50만 원소·50만 연산은 GCC 706.44ms, Clang 509.61ms였다. 모든 입력은 로컬 판정이며 온라인 저지에 제출하지 않았다.
- [재빌드](../benchmarks/results/future-builds.json)는 캐시 없이 GCC 13.3과 Clang 18.1에서 각각 334개를 새로 컴파일했다. [전체 대조 결과](../benchmarks/results/future-rebuilt.json)는 매번 320문제와 예제 502개를 포함한 2,507개 입력이 일치했다. 동일 풀이·입력 비교 지문은 `d2ac1c8106db94e3fb2c0843008644744d9a01999ca5853d9b7909e447c912a1`이다. 두 번째 실행의 12844는 각각 1,789.98ms, 966.27ms였다. 이 회차는 다른 작업과 동시에 진행해서 각 프로그램의 시간·메모리 제한 확인에만 썼다.
- [Windows 11](../benchmarks/results/future-windows.json)은 새 ezc로 내보낸 모든 소스의 CRLF를 정규화한 뒤 기존 334개와 일치하는지 확인했다. 기존 MinGW 실행 파일로 예제·경계·임의·전수 입력을 1,187회 실행했다. [번들 도구](../benchmarks/results/future-native.json)로 31개 사례를 새로 38회 빌드했다. 원형 버퍼와 참조 구현은 둘 다 20을 출력했다. 11049는 작은 사슬의 90과 동일 차원 500개 행렬의 62,375,000,000을 확인했다.

### Studio와 설치 환경

[프레임 기록](../benchmarks/results/future-frames.csv)은 편집 후 다음 프레임까지의 지연 86건이다. 실행 중 표본은 24건이었다. 최근접 순위 p50은 16.584ms, p95는 19.451ms, 최대는 33.938ms였다. 표본 60건 이상, 작업 중 표본 포함, p95 50ms 이하의 기준을 통과했다. `benchmarks/m5_gui.ps1 -Offline -CleanPath`로 첫 실행, 콜백 추천, 연산 비교, 호출 그래프, 편집·취소·반례, 추적과 재시작을 확인했다. 내보낸 실행 파일은 별도 디렉터리에서도 15를 출력했다.

[배포 시험](DISTRIBUTION.md) 직후 첫 판본 검사는 명시적 GCC를 선택하는 단계에서 실패했다. 독립 실행한 `doctor --json --cxx`는 지정한 GCC 15.2.0을 확인하고 C++20 빌드와 실행을 통과했다. GUI가 종료된 뒤 같은 배포 파일로 `test-editions.ps1` 전체를 다시 실행해 Full·Lite·CLI, 명시적 지정, 불완전한 설치와 컴파일러 부재 검사를 통과했다. 제한 시간과 판정은 변경하지 않았다. 첫 실패의 원인은 당시 로그만으로 확정할 수 없다.

압축을 푼 Portable의 ezc가 준비 폴더의 실행 파일과 일치하는지 확인했다. `CXX`를 비우고 그 파일을 `EZ_M5_EZC`로 지정한 [Rust 전체 시험](../benchmarks/results/future-rust.json)은 119.21초에 83건 통과, 실패와 제외가 각 0건이었다. [독립 VM의 검사](../benchmarks/results/future-vm.json)는 패키지 전송부터 설치·실행·제거까지 통과했다. [빌드 서버에서 겪은 세 가지 실패와 복구](DISTRIBUTION.md)를 별도 기록했다.

## 이전 검사 · 컴파일러 4049ad9, Studio a2d766e

개발판 0.9.0에서 변경한 기능의 검사다. 이전 개발판 a52fe1f와 비교해 `solutions/` 트리는 변하지 않았다. 고정 320문제에 포함된 334개 풀이와 별도 실전 예제를 구분한다.

| 변경 | 독립 기준과 실패 검사 |
|---|---|
| [타입 제약](../tests/test_bounds.py) | 제약을 제거해도 두 프로필의 네이티브 코드가 바이트 단위로 같다. 올바르지 않은 사용 16건에서 원본 위치를 확인했다. |
| [수명](../tests/test_lifetimes.py) | 값과 참조 차이, 이름 가림, 조합을 포함한 입력 128개를 Debug·Release와 IR에서 비교했다. 오류 15건과 이동 후 별칭을 확인했다. 예제에서 복제·공유 포인터·동적 함수 객체가 생성되지 않았다. |
| [다중 yield](../tests/test_multi_yield.py) | 작은 입력과 생성 입력 256건을 대조하고 소비 중지 뒤의 실패, 내부와 외부 반복문의 제어, 잘못된 선언을 검사했다. [신규 측정](MULTI_YIELD.md)은 1.20배 목표를 넘었다. |
| [DP](../tests/test_forward_dp.py) | 도구별 네 전략 × 두 프로필 × 81개 크기. 잘못된 과거 행 압축과 오류 순서 변경을 검사했다. [한 행과 두 행, 전체 표](FORWARD_DP.md)를 분리해 실측했다. |
| [네이티브 최적화](../tests/test_perf_next.py) | 정수 101건, 산술·접근 오류 6건, 전체 표 51건, 재귀 33건과 오류 2건을 확인했다. [기존 18건](PERF_NEXT.md)의 1차 12건, 2차 18건이 목표를 충족했다. |

각 구현 커밋에서 GitHub Actions의 GCC와 Clang이 `make test`와 `make test-cross`를 실행했다. 통합 소스에서는 두 도구로 `make test-composition`의 탐색·구간·DP 시험도 통과했다. `tools/check_followup.py`는 334개 계획 중 283개의 비용을 UNKNOWN으로 유지한다. 18개 계획별 생성물과 재측정한 13개 생성물, 한 행 DP의 도구별 세 계획은 Linux와 Windows의 지문이 일치한다. 복원 예제의 임시 파일은 Windows 줄바꿈을 LF로 정규화해 비교한다.

### 전체 풀이 대조

[행별 재검사 근거](../benchmarks/results/next-regression.json)와 [두 도구의 요약](../benchmarks/results/next-paired.json)을 보존했다. 기본 시드는 32010999다. Linux에서 `tools/boj_test.py --all --measure`에 비공개 로컬 예제를 제공했다. 이전 생성 C++와 지문이 같으면 해당 도구의 네이티브 캐시를 사용한다. 결과는 온라인 채점 기록이 아니다.

- 제약 추가 단계(nextbounds)에서 양쪽 모두 319문제의 제한을 통과했다. 12844 최대 입력은 정답과 메모리가 맞았지만 GCC 3,213.56ms, Clang 3,678.44ms였다. 도구별 단독 재검사에서도 2,770.41ms와 3,299.61ms로 초과했다.
- 통합 단계(nextfinal)에서 12844는 GCC 775.95ms, Clang 639.46ms였다. Clang은 320건을 통과했다. GCC는 2042의 library만 2,407.88ms로 초과했다. 같은 컴파일러·검사기·시드로 `--problem 2042 --jobs 1`을 실행해 manual 306.12ms, library 76.52ms를 얻었다. 원래 제한을 유지했다.
- GCC는 두 실행의 건별 상태와 시간·RSS 측정치를 제외한 정보가 동일한지 검사해 2042의 재실행 결과를 반영했다. 첫 실행의 보고서 지문도 보존했다. Clang은 첫 결과 그대로다. 각 도구에서 **320문제, 334개 풀이, 2,507개 입력(예제 502개 포함)**을 확인했다. `tools/m15_regression.py`가 확인한 입력·소스·제출물 비교 SHA-256은 `d2ac1c8106db94e3fb2c0843008644744d9a01999ca5853d9b7909e447c912a1`이다. 환경에 따른 시간 편차가 커서 이 결과로 모든 실행의 제한 통과를 보장할 수 없다.

### Windows 11 x64

- [배포 CLI 대조](../benchmarks/results/next-windows.json)에서 줄바꿈을 LF로 맞춘 334개 제출본의 해시를 확인한 뒤 기존 Windows 바이너리를 1,187회 실행했다. 예제 502개, 경계 318개, 난수 318개, 전수 2개의 입력을 해당 풀이별로 실행했다.
- [번들 도구 검사](../benchmarks/results/next-native.json)는 시스템 PATH만 남겨 27개 사례를 33회 새로 빌드했다. 전략 비교 여섯 쌍을 포함한다. 포장과 겹친 첫 검사에서 `multi_yield.ez`가 12,010,779μs로 12초를 초과했다. 포장 종료 뒤 같은 실행 제한과 같은 파일로 전체를 다시 실행해 통과했다.
- [실제 창](../benchmarks/m5_gui.ps1)에서 첫 실행 90단계, 기존 작업 공간 45단계, 재시작 80단계에서 최종 PASS를 확인했다. 숫자는 시나리오의 마지막 단계 번호다. 범위 합의 두 구현이 모두 20을 출력했고 86단계의 `flood.step` 후보와 89단계의 호출 그래프가 같은 소스 콜백을 가리켰다. 내보낸 실행 파일도 별도 폴더에서 확인했다.
- [입력 후 다음 프레임까지](../benchmarks/results/next-frames.csv) 86회 가운데 24회는 작업 실행 중이었다. 최근접 순위로 p50 22.038ms, p95 36.735ms, 최대 49.490ms였다. 조건은 60개 이상, 작업 중 표본 한 개 이상, p95 50ms 이하다. [추천 색인](STUDIO_TYPES.md)의 1만 행 처리 시간은 별도 측정이다.
- 시스템 도구만 PATH에 둔 설치형과 Portable의 [배포 시험](DISTRIBUTION.md)이 통과했다. Rust의 기본 시험은 74건 통과, 네이티브 9건 보류였다. `cargo test --workspace --offline --locked -- --include-ignored --test-threads=1`에서 첫 회는 82건을 통과하고 대화 재생이 2,031.16ms로 제한을 초과했다. 두 번째는 배포 시험과 겹쳐 80건을 통과하고 예제·대화·시작 템플릿이 TLE였다. 한 번에 하나의 시험만 실행하는 두 후속 검사에서 각각 82건과 81건이 통과했다. 한 회는 replay의 원본 판정 필드가 비었고, 다른 회는 stress의 정답기와 profile에서 제한 시간을 초과했다. 원본 판정 누락의 원인은 해당 로그만으로는 단정할 수 없다. 새 임시 폴더에서 재실행한 결과는 81건 통과였고 profile과 추적이 각각 2,013.57ms와 2,001.57ms로 제한을 초과했다. [회차별 Rust 결과](../benchmarks/results/next-rust.json)를 보존했다. 같은 배포 CLI와 같은 실행 제한에서 `CXX`로 MinGW GCC 15.2.0을 지정한 회차는 83건이 모두 통과했다. 패키지 준비 폴더에서 번들 도구를 쓴 다섯 회차 중에는 한 번에 전부 통과한 회차가 없었다.
- 실제 Portable ZIP을 푼 한글·Ω 경로에서 `ezc.exe`의 SHA-256이 준비 폴더와 같은지 확인했다. 이 실행 파일을 `EZ_M5_EZC`로 지정하고 `CXX`를 비운 뒤 새 임시 폴더에서 같은 검사를 실행했다. **번들 도구로 83건 전부 통과**, 실패·제외 0건, 151.88초였다. 재시험에 맞춰 제한을 늘리지 않았다. 이전 실패는 다른 작업과 겹치지 않은 경우에도 있었으므로 부하나 폴더 이름만으로 원인을 단정하지 않는다.

---

아래 기록은 이전 개발판의 검증이다.

## 새 Windows 복제본의 줄바꿈과 재생 지문

ba68e5a를 Windows의 `core.autocrlf=true`에서 복제했을 때 파일 내용의 줄바꿈이 CRLF로 바뀌었다.
`tools/embed_stdlib.py --check`는 내장 헤더의 바이트 불일치를, `tools/boj_progress.py --check`는
1655번의 이전 실행 지문 불일치(`stale replay 1655`)를 보고했다. 당시 Git 인덱스의 1,183개
파일은 모두 LF였다. [저장소 속성](../.gitattributes)으로 텍스트의 체크아웃을 LF로 고정했다.
같은 설정을 새 복제본에 적용한 뒤 1,183개 파일의 LF와 두 검사, `tools/algorithm_coverage.py --check`의
통과를 확인했다. 이전 풀이와 기준 지문은 그대로 두었다. 이 규칙은 새 체크아웃에서 적용된다.
기존 CRLF 작업 폴더에서 같은 오류가 나면 편집 중인 파일은 보존하고 별도 경로의 새 복제본에서 검사한다.

## Windows 실행 실패와 재검사

컴파일과 배포가 겹친 첫 실행에서 GUI의 오답 예제가 TLE로 끝났다. Rust 75개 중 72개가 통과했고
native_engine_sample_and_export는 AC 필드가 없었다. native_profile_and_interaction_replay와
native_trace_prefix_replay_and_rejoin은 각각 약 2.02초, 2.01초에 제한을 넘었다.
첫 실패의 판정 누락은 직접 원인을 확정하지 못했다.

9d5e44f로 새로 빌드한 [Windows 배포판](DISTRIBUTION.md)의 검사를 마친 뒤 같은 제한에서
`EZ_M5_EZC`로 번들 CLI를 지정했다. `cargo test --workspace --offline --locked -- --include-ignored --test-threads=1`은
75개 통과, 실패 및 제외 0개였다. 이어서 [실제 창 검사](STUDIO.md)를 단독으로 실행해 두 WA와
취소, 대화, 추적, 첫 실행·일반·재시작의 마지막 PASS 표식(84, 45, 80)을 확인했다.
단계 번호는 테스트 개수가 아니다. 부하와 빌드가 함께 달라져 시간 차이의 원인을 하나로 단정하지 않는다.

## 5c69f60 이후 합성 확장 검증

[회귀 지문](../benchmarks/results/composition-regression.json)은 기존 코퍼스를 교체하지 않는다.
각 행의 같은 ezc 바이너리로 Linux GCC 13.3과 Clang 18.1.3 양쪽에서 320문제,
변형 334개, 예제 502건 포함 입력 2,507개를 실행했다. 생성물과 도구가 같은 경우 기존
컴파일 캐시를 사용했다. [검사기](../tools/m15_regression.py)는 문제별 입력·출력 코드와
원본 지문, 검사 수를 비교한다. 9개 검사 쌍의 비교 지문이 동일했다.
온라인 저지에 제출한 횟수는 0이다.

| 단계와 Git 커밋 | 추가로 확인한 항목 |
|---|---|
| M9 e241e19 | 메서드와 함수의 C++ 동일성, 고정 크기 경계와 오류 9건, 폭별 집계와 키 |
| M10 096cf18 | 생성 입력 300건과 두 프로필, IR 대조, 조기 평가 오류 |
| M11 5f18820 | 트레이트와 동일 payload 타입 구별, 분기 오류 등 18개 진단 |
| M12 b36d697 | 생성기 입력 180건, 중단·건너뛰기, 8개 오류 |
| M13~16 1f5a30e | 탐색 800건, 집계 프로필별 567건, DP 순서 교체 포함 446회 |
| M17 1f9561b | 재귀·중첩·별칭과 복원 경계 38개, 잘못된 복원 검출 |
| M18~19 af27188 | 비용·전개, 전개 전후 각 103건, 오버플로 위치와 비적용 5건 |
| 무캐시 af27188 | GCC로 만든 최적화 ezc로 334개를 양쪽 도구에서 새로 빌드하고 같은 전체 입력 대조 |
| 호환성 9d5e44f | yield를 쓰는 일반 호출·병렬 대입, 사용자 Generator 구조체, 각 배열의 하한과 명목 도메인 보존 |

최종 검사에서 Clang 12844의 첫 최대 입력은 정답이 맞았으나 3,305.05ms로 시간 한도를 넘었다.
동시 빌드가 진행 중이었다. 같은 빌드로 Clang 320개 전체를 다시 실행해 같은 입력과 정답 지문에서
459.89ms를 확인했다. 검사 임계값 변경은 없다. 두 기록을 retry에 유지했다.
별도의 최적화 빌드 두 개로 334개 C++ 지문과 13개 이전 내보내기, 비용 모델 4개, 선택 전략 18개,
새 언어 및 세 모듈을 검사했다. 전체 334개 계획 중 시간 상계 51개, UNKNOWN 283개다.

Windows는 334개를 다시 내보내고 줄바꿈을 정규화한 지문을 확인한 뒤, 기존 PE로 입력 1,140건을
변형별 1,187회 실행했다. [번들 검사](../benchmarks/results/composition-native.json)는 시스템
컴파일러 경로를 제외한 환경에서 23개 사례를 28번 빌드하고 실행했다. 이 중 5개는 전략 대조다.
[대표 문제별 근거](COMPOSITION_CASES.md)는 위 코퍼스 검사 수와 구분한다.

[별도 풀이 검사](../benchmarks/results/composition-variants.json)는 같은 Windows 환경에서
af27188로 만든 풀이 22개를 각각 새로 빌드해 독립 정답과 비교했다. 9d5e44f에서도 동일한
소스 해시와 Release C++20 바이트를 확인했다. 두 컴파일러의 생성물 비교는 Linux에서 수행했다.
아래는 설치형 또는 Portable의 번들 CLI로 재현할 수 있는 방법이다.

```powershell
python -B tests/test_windows_next.py --ezc $cli --out native.json
python -B tests/test_composed_variants.py --ezc $cli --bundled --out variants.json
```

회귀 하네스를 처음 작성할 때는 순수 함수에서 가변 Vector를 반환값과 사용하는 잘못된 예제를
수정했다. 생성기 테스트의 표준 입력도 bytes로 수정했다. WSL을 다시 시작한 뒤에는 로컬 Clang
경로가 없어 실패한 실행이 있었다. 경로를 복구하고 같은 검사를 GCC·Clang 모두 재실행했다.

## 5c69f60까지의 단계별 회귀

[컴파일러와 검사기 지문](../benchmarks/results/follow-regression.json)을 기준으로 비교한다. Ubuntu WSL2의 GCC 13.3과 Clang 18.1.3에 대해 각 단계에서 320문제, 334개 제출본, 예제 502건을 포함한 입력 2,507건씩 통과했다. 같은 입력을 변형들에 적용하므로 입력 수와 프로세스 실행 수는 다르다. 로컬 대조이며 온라인 제출은 0건이다.

| 기준 | 추가로 확인한 항목 |
|---|---|
| 7b06ae4 | 재귀 소유권, 256개 목록, 25만 노드 해제. 두 도구의 비어 있는 캐시로 시작했다. |
| 62fdfe4 | 400개 입력에서 캡처의 전달과 바인딩 시점, 스칼라 IR·네이티브 대조. |
| 7306369 | 사용자 본문 13개 바인딩, 1만 단계 갱신, 결과 86,211개, 컴파일 거부 36건과 실행 오류 10건. |
| a587410 | 도구별 정적 계획 32건과 프로필 16건. 처음 수집한 GCC 보고서에 이전 바이너리 지문이 있어 제외하고 경로를 고정한 뒤 재실행했다. |
| b45c975 | DAG 106, 트리 34, 구간 90, 부분집합 31건을 두 프로필과 두 계획에서 IR·네이티브·독립 계산에 대조했다. 별도 빈 캐시로 전체 회귀를 반복했다. |
| e903a7f | 기존 소유 원소 투영과 중첩 람다 진단을 보강했다. 두 도구 모두 Box 진단 19건과 캡처 거부 14건을 통과했다. 기존 측정에 쓴 18개와 새 측정에 쓴 13개 생성물, 비용 모델 4개 및 334개 계획도 확인했다. |

처음 비어 있던 캐시에서는 도구당 323개 고유 항목을 만들었다. 구간 연산 전용 검사기의 빌드는 이 캐시 밖에서 수행한다. 중간 단계와 최종 진단 수정에서는 C++ 내용, 플래그와 컴파일러가 같은 로컬 바이너리만 재사용했다. 같은 내용을 생성하는 변형은 첫 빌드의 결과를 사용할 수 있다. 실행 중이던 캐시 복사본을 덮어쓸 때 발생한 오류는 9a6b958에서 완성된 파일의 원자적 게시와 POSIX의 하드 링크 실행으로 수정했다. 검사기 소스 지문은 이 변경 전후로 다르다. 각 단계의 두 도구는 같은 검사기로 짝지었다. 여섯 쌍에서 소스, 제출본, 입력의 종합 SHA-256은 `d2ac1c8106db94e3fb2c0843008644744d9a01999ca5853d9b7909e447c912a1`로 같다.

[Windows 재실행](../benchmarks/results/follow-windows.json)은 Windows 11에서 334개를 다시 내보냈다. 줄바꿈 정규화 후 기존 제출본과 빌드 지문이 같은 MinGW GCC 13 x64 실행 파일을 1,187회 실행했다. Windows에서 이 334개를 모두 다시 컴파일한 것으로 세지 않는다.

### 재현 명령

두 C++ 컴파일러는 별도 작업 디렉터리에서 실행한다. Linux 전용 검사에는 wait4가 필요하다. 원래 예제 파일은 비공개로 유지한다. 해당 입력 없이 생성 검사만 실행한 보고서는 전체 결과와 같다고 판정하지 않는다.

~~~sh
make CXX=g++ test test-cross test-ps
python3 -B tools/plan_exports.py --ezc build/ezc
python3 -B tools/check_followup.py --ezc build/ezc --corpus --out build/plans.json
for cc in g++ clang++; do
  python3 -B tools/boj_test.py --all --ezc build/ezc --cxx "$cc" --jobs 4 --measure --timeout 150 --samples "$SAMPLES" --out "build/$cc.json"
done
python3 -B tools/m15_regression.py --gcc build/g++.json --clang build/clang++.json --out build/paired.json
~~~

최종 컴파일러의 make test-ps는 GCC·Clang 각각 2,652개 출력 대조와 거부 3건, 35159의 다섯 풀이에 입력 1만 건씩, 10799의 다섯 풀이, [추가 8문제](M14_APPLICATIONS.md)를 통과했다. Windows에서 내보낸 새 예제 10개는 독립 C++20 파일로 GCC와 Clang에서 다시 빌드해 바이트 단위로 결과를 대조했다. [크기별 DP 검사](DP_EXPANSION.md)는 28개 입력에서 두 빌드의 입력·정답 지문과 원자료 중앙값을 재검산한다. [성능 수치](PERFORMANCE_PS.md)는 기능의 정답 여부와 따로 기록한다.

## 기준선 34cc2e8 · 알고리즘 중심 개발판

기준선 f9eccb3, 최종 컴파일러 소스 2bc2562, Studio d7b9ab9를 기준으로 한다. 이전 문서의 M14~M17 명칭은 당시 자료를 찾기 위해 남겼다. 재검사에는 현재 [로드맵](ROADMAP.md) 번호를 사용한다.

| 검사 | 결과와 재현 자료 |
|---|---|
| 정적 호출, 상수와 값 | [함수](../tests/test_static_functions.py) 256개 생성 호출과 29개 거부, [결과 타입](../tests/test_outcomes.py) 256개 생성과 21개 거부, 프로필별 실행 오류 5개 |
| 명세에서 실행 계획까지 | [15개 인스턴스](../tests/test_algorithm.py)에서 10,000회 연산 단계, 프로필당 147,550개 조회를 Python·IR·네이티브와 대조. Direct 강제·후보 제외·비용 판정·Release 제거와 비교 실행 확인 |
| 상태와 증거 | [분기 50개](../tests/test_history.py), 다른 소유자 거부, 유효한 재검사, 분기와 루프의 변경 가능성, 필수 검사 실패, 과거 관측을 대조 |
| 선언형 DP | [항목 227사례](../tests/test_dp_plans.py) × 4계획 × 2프로필, 최대 입력, 선형 점화식 128개 × 4계획. 기존 DP 3,283개 배열, 전이와 관측 검사도 유지 |
| 반례 비용 | [의도한 오답](VERIFICATION.md)에서 10토큰을 2토큰으로 축소, 양쪽 도구에서 5회 탐색 후 오답 및 수정본 재생 |
| 기존 풀이 | [Linux](../benchmarks/results/m18-regression.json) 도구별 334개 빌드, 2,507개 입력 중 보관 예제 502개. [Windows](../benchmarks/results/boj-windows.json) 독립 PE 334개, 1,187회 실행. 온라인 제출 0건 |
| 대표 사례 | 35159 배치 10,000개 중 유효 입력 6,612개 BFS, 별도 최대 길이. [추가 8문제](PS_STRATEGIES.md) 도구별 2,652회 대조와 진단 3개. [10999](RANGE_BENCH.md), [12865 및 11726](DP_STRATEGIES.md) 결과 분리 |
| 측정 재현 | [제출본 검사](../tools/plan_exports.py)에서 GCC 및 Clang 측정 보고서의 18개 ez 변형과 최종 Linux·Windows ezc 내보내기 지문 일치. 중간 개발판 성능 수치와 최종 컴파일러의 파일 해시는 별도다. |
| Windows | [실제 화면과 지연](STUDIO.md), [제한된 PATH의 새 프로그램](../benchmarks/results/m20-native.json), 기존 5개 예제와 334개 내보내기. 세 프로그램은 선택·참조 빌드를 모두 실행했다. |
| 메모리와 산술 검사 | [GCC 13.3의 AddressSanitizer·UndefinedBehaviorSanitizer](../benchmarks/results/m20-sanitizers.json)로 조회 147,550건, 분기 50개 두 구현, 배낭 표본의 네 계획에서 오류 보고가 없었다. 입력 전반에 대한 증명은 아니다. |
| 배포 | [설치 및 복구·제거, Portable 실행](DISTRIBUTION.md) 통과. 클린 VM과 네트워크 차단은 미검사다. |

### 수정한 실패

구조체 필드 번호가 ProblemSpec의 배열 ID와 겹쳐 사용하지 않는 항목을 미리 읽었다. 입력 1 1 2의 무게가 한도를 넘어도 빈 벡터를 접근하는 오류였다. 심벌 종류와 차원 확인 뒤 참조 전개가 0을 출력했다. 추적 v1과의 호환 검사에서 레코드에 필드를 추가하는 방식이 실패해 별도의 evidence_kinds 표로 옮겼다. 원격 자동 검사에서 BOJ_320.md 재생성 차이가 발견돼 [생성기](../tools/boj_progress.py)가 양쪽 보고서를 읽고 대조하도록 변경했다. Rust 검사 초기의 준비 순서와 시간 초과 문제는 [실행 기록](STUDIO.md)에 남겼다.

## M9~M17 · 2026-12-19

기준선 `aa267bb`의 고정 풀이를 유지했다. Linux에서는 GCC 13.3과 Clang 18.1을 사용했다. 이전 모듈을 포함한 개발 빌드에서 기존 네이티브·IR·프로토콜·오류·교차 정답기 검사를 두 도구로 수행했다. 최종 40모듈은 카탈로그·입력 해시·전체 배치와 생성 코드 지문을 다시 대조했다.

| 검사 | 관측한 결과 |
|---|---|
| [제네릭](../tests/test_generics.py), [숫자](../tests/test_numeric_types.py) | 중첩·대여·오류와 생성 연산 1,024개. 수치 경계 156건, Debug·Release와 별도 UBSan 확인 |
| [집계](../tests/test_aggregates.py), [수열](../tests/test_sequences.py) | 각각 341개와 421개 입력. 스칼라 IR 및 네이티브 실행, 별도 기대 결과와 대조 |
| [복원](../tests/test_scope.py), [좌표](../tests/test_locations.py) | 중첩·재귀·루프 탈출·반환·DSU, 진단 효과·가정과 계약, 26개 복원 이벤트. 한 줄의 두 번째 접근 열까지 확인 |
| [모듈](M14_LIBRARY.md) | 21그룹, 경계 229·작은 전수 10,241·난수 4,952를 도구별 두 프로필에서 검사해 61,688건 통과. [증거 검사](../tests/test_m14_coverage.py)는 잘못된 해시와 측정치도 거부한다. |
| [고정 풀이 재검사](../benchmarks/results/m15-regression.json) | `5102ce4`로 두 컴파일러마다 320문제, 334개 풀이, 2,507사례 중 예제 502건. 최종 모듈을 포함한 Linux와 Windows 컴파일러에서도 줄 끝을 정규화한 기존 생성 코드 334개의 해시가 일치했다. Windows CLI의 M2 내보내기 36건과 무작위·경계 격자 각 10,000개도 통과했다. |
| [대표 문제](BOJ_35159.md) | 35159 BFS 유효 입력 6,612건, 10799 균형 문자열 2,055건, 각각 난수 160건 등과 최대 입력 대조. [추가 적용](M14_APPLICATIONS.md) 8문제 185개 입력의 실행 772회 통과 |
| [Windows 배포본 직접 검사](../benchmarks/results/m17-native.json) | 외부 도구 경로를 제외하고 내장 Clang 23.1.8로 자체 검사 3건과 새 예제 5개, 두 실행 전략 비용을 확인했다. 실제 네트워크 차단 환경이나 새 VM은 사용하지 않았다. |
| [Windows GUI](IDE_DESIGN.md) | 실제 창의 최종 단계 번호는 첫 실행 77, 일반 작업 45, 재시작 80이다. 별도 내보낸 실행 파일의 합계 15와 나란히 놓인 전략, 복원, 완성을 확인했다. |

[일반 편집 CSV](../benchmarks/results/m17-frames.csv) · [첫 실행 CSV](../benchmarks/results/m17-first-run-frames.csv)

전체 편집 동선에서 입력부터 다음 프레임까지 86개 표본을 얻었다. 작업 중 24건을 포함한다. 중앙값 20.481ms, p95 26.173ms, 최대 27.272ms로 p95 50ms 검사를 통과했다. 별도 첫 실행 자동 완성 동선의 표본 하나는 72.904ms였다. 물리적인 키 입력부터 화면 표시까지의 지연은 이 수치로 알 수 없다.

### 이전 실패와 재검사

- 폭 축소가 M2의 Release 최적화 지문 두 개를 바꿔 [첫 Actions 검사](https://github.com/ezh8n/ez/actions/runs/50491810350)가 실패했다. 원래 기준은 참조 경로에서 확인하고, 두 최적화 결과에 별도 지문을 추가했다. [수정 후 재실행](https://github.com/ezh8n/ez/actions/runs/50492639799)에서는 양쪽 도구가 통과했다.
- Clang의 기본 UBSan 정적 라이브러리가 없어 첫 링크가 실패했다. `-fno-sanitize-link-runtime -lubsan`으로 설치된 런타임을 연결해 156건을 재검사했다.
- Windows 통합 검사에서 57건이 통과하고 2건이 실패했다. 샘플 실행은 2.012초로 기본 2초 제한을 넘었고, 추적 프로세스는 0xC000013A로 종료했다. Windows 추적 시험에 별도 콘솔을 만들지 않는 옵션을 적용하고 기존 제한으로 직렬 재실행했을 때 59건이 모두 통과했다. 특정 원인 하나로 두 실패를 설명하지 않는다.
- 35159 기존 명령형 GCC의 시간비는 1.423이었다. [별도 변형](35159_BOUNDED.md)의 GCC 1.110, Clang 1.039와 구분한다.

## M8 및 최초 실전 트랙 기록

## 실전 트랙 · 2026-12-19

[실제 문제별 결과](BOJ_320.md) · [컴파일러 대조](../benchmarks/results/ps-exports.json) · [Windows 대조](../benchmarks/results/ps-exports-windows.json) · [반복 측정](PERFORMANCE_PS.md) · [검증하지 못한 범위](LANGUAGE_GAPS.md)

### 샘플과 생성 검사

중복 없는 320개 문제의 순수 ez 소스 334개를 독립 C++20으로 내보내 GCC 13.3.0과 Clang 18.1.3으로 각각 빌드했다. 최종 입력 수는 도구 모음별 2,507개이며 이 중 문제 예제 502개다. 같은 문제의 여러 구현은 같은 입력을 공유하므로 입력 개수와 프로세스 실행 횟수는 다르다. 고정 출력 문제인 2557과 25083은 유일한 빈 입력을 확인했다. [독립 생성기·정답기](../tests/boj/)와 [구간 전용 검사](../tests/test_intervals.py)를 사용했다.

[초기 전수 GCC](../benchmarks/results/ps-all-gcc.json)와 [Clang](../benchmarks/results/ps-all-clang.json) 결과를 보존했다. 변경된 풀이와 다항식 모듈을 사용하는 4149, 10531, 11385, 17104에는 [최종 GCC](../benchmarks/results/ps-optimized-gcc.json) 및 [Clang](../benchmarks/results/ps-optimized-clang.json)의 4건을 우선한다. 감소 반복문 최적화로 생성 코드가 달라진 12865의 두 풀이에는 [GCC](../benchmarks/results/ps-loop-gcc.json)와 [Clang](../benchmarks/results/ps-loop-clang.json)의 재빌드 및 재실행 결과를 적용했다. 최종 ezc로 334개를 전부 다시 내보내 양쪽에서 빌드했던 C++ 해시와 일치하는지 확인했다. Windows 표준 출력의 CRLF만 LF로 맞추었다. 알고리즘별 검증은 [직접 구현 목록](MANUAL_IMPLEMENTATION.md)에서 분리해 볼 수 있다. 320건 모두 `VERIFIED_LOCAL`이다. 제출이나 온라인 판정을 수행하지 않았다.

| 검사 | 확인한 결과 |
|---|---|
| 기존 기준선 | `d54a151`에서 GCC 전체와 Windows 실제 엔진 포함 Rust 50건을 확인했다. |
| 언어 회귀 | GCC 및 Clang의 `make test test-cross`를 단계별로 실행했다. [GitHub 양쪽 빌드](https://github.com/ezh8n/ez/actions/runs/50483883026)와 최종 변경분의 별도 검사를 구별한다. |
| 배열·함수·구조체 | [대여·모듈 검사](../tests/test_practice.py)에서 IR과 네이티브의 Debug·Release 결과, 중복 대여 거부, 정적 함수 특수화, 벡터 축소 중 접근 오류를 확인했다. |
| M2 지문 | 격자 예제 4개의 코드 차이는 복합 대입의 우변을 먼저 계산하는 임시 변수 하나였다. [원래 지문 검사](../benchmarks/m2_portability.py)는 그 문장 하나를 확인한 후 원래 형태로 비교한다. 배열을 40으로 변경하고 2를 반환하는 호출을 복합 대입 우변에 넣어 IR과 네이티브 모두 42를 확인했다. 36개 내보내기와 난수 및 경계 격자 각 10,000개가 일치했다. |
| [감소 반복문](../tests/test_descending.py) | Linux GCC·Clang 및 Windows GCC에서 각각 정상 입력 4,003개를 IR·네이티브·Python으로 대조했다. 오류 11건의 위치와 종류, 최적화 제외 조건, 비용 카운터를 확인했다. |
| 표준 함수 | [구간 작용](../tests/test_lazy_action.py) 4종 × 300회, [그래프](../tests/test_graph_library.py) 51개·트리 10개, [문자열](../tests/test_string_geometry.py) 945쌍·선분 6,561쌍·점 집합 512개, [수학과 DP](../tests/test_dp_math.py) 80개, [순환 합성곱과 역변환](../tests/test_poly.py) 298개를 각각 두 프로필에서 검사했다. |
| Windows Studio | Rust 51개가 통과했다. 별도 GUI 검사에서 첫 실행, ez/C++ F5, 미저장 변경, 취소, 반례, 제출, 추적 비교, 비용, 대화 재생, 재시작을 확인했다. 자동 완성은 Rust 단위 테스트로 확인했다. 입력→다음 화면 86개 표본의 p50 15.814ms, p95 19.642ms, 최대 21.178ms였다. |
| 독립 배포 | [격리 시험](../benchmarks/results/ps-distribution.json)에서 시스템 경로만 두고 Full과 Portable을 실행했다. 이번 검사에서 첫 창은 2,911ms, Portable은 2,708ms였다. 재설치와 템플릿 복구, 제거 후 프로젝트 보존을 확인했다. 내장 도구로 10999의 세 풀이를 실행해 모두 26과 22를 출력했다. 12865의 두 풀이도 각각 14를 출력했다. Lite·CLI와 도구 누락 진단도 검사했다. |

### 지연 세그먼트 트리의 작은 입력 전수 검사

[`tests/test_lazy_laws.py`](../tests/test_lazy_laws.py)는 구간 덧셈과 합·최댓값·최솟값, 대입과 합, 곱셈과 합, XOR 갱신과 XOR 질의, 법 5의 아핀 변환과 합을 검사한다. 같은 `ez.ds` 구현에 서로 다른 결합·작용·합성 함수를 넘긴다. 태그를 연속 두 번 적용한 뒤에야 첫 질의를 실행하므로 대입 0을 빈 태그로 처리하거나 아핀 합성 순서를 뒤집는 오류를 구별할 수 있다.

각 조합에서 시작 좌표 0과 1, 원소 세 개에 대한 초깃값 27가지, 빈 구간을 포함한 반열린 구간 10가지와 태그 두 가지로 두 번의 갱신을 전부 조합했다. 총 7 × 2 × 27 × 20² = 151,200개 사례다. 매 사례에서 10개 구간의 결과를 Python 배열에 직접 적용한 값과 대조했다. 프로필당 질의 1,512,000건이다. 별도로 같은 유한 값 집합에서 결합법칙·항등원·갱신 합성 순서도 확인했다. 임의의 사용자 정의 연산에 대한 법칙을 증명하지 않는다. 실제 문제의 큰 입력은 [구간 검증기](../tests/test_intervals.py)와 [10999 성능 측정](PERFORMANCE_PS.md)에서 다룬다.

이 전수 검사는 Linux 및 Windows에서 GCC·Clang의 Debug와 Release로 실행했다. Windows용 내장 Clang을 검증기에 처음 연결했을 때 실행 파일이 DLL을 찾지 못해 시작 단계에서 종료했다(`0xC0000135`). Windows 검증기에서 배포판과 같은 정적 링크 옵션을 사용해 다시 확인했다. 시스템 PATH에 내장 도구 경로를 추가하지 않는다.

### 실패와 재검사

1. 18870의 중복 제거 이후 정렬된 부분의 경계가 깨져 수정했다. [Silver C](../tests/boj/silver_c.py)에서 중복과 압축 순위를 계속 대조한다.
2. 병렬 전수 실행에서 10문제에 시간 경고가 발생했다. [단일 작업 GCC](../benchmarks/results/ps-serial-gcc.json)와 [Clang](../benchmarks/results/ps-serial-clang.json)에서 8개는 같은 코드로 기준을 통과했다. 4149의 큰 제곱수와 17104의 최대 입력은 단독 실행에서도 경고가 재현됐다. 첫 수정의 [중간 GCC](../benchmarks/results/ps-tuned-gcc.json)에서 17104가 여전히 한도를 넘었다. 두 번째 수정에서 변환 순열과 반복 곱셈을 줄였다. 최종 단독 실행의 17104는 GCC 149.0ms, Clang 118.6ms였다. 검사한 입력에서 시간·메모리 경고가 모두 해소됐다. 모든 적법한 입력이나 다른 하드웨어의 시간 보증은 아니다.
3. Windows의 C++ 출력과 IR 텍스트 비교는 처음에 줄바꿈 차이로 실패했다. CRLF만 정규화한 후 해시 334개와 Windows 실행 검사가 통과했다. 공백이 의미 있는 유형의 비교는 공백을 유지한다.
4. 12865 최대 입력의 수기 기준 대비 시간은 처음에 2.579~2.874배였다. [검사별 비용 측정](LOOP_CHECKS.md) 이후 진입 시점에 인덱스 범위를 증명하는 [조건부 최적화](OPTIMIZATION.md)를 도입했다. 원소의 산술 검사를 유지한 상태에서 재측정한 시간은 1.095~1.141배였다. 두 문제의 최대 입력에서 시간과 메모리 목표 동시 달성은 4/8에서 8/8로 개선됐다. 대회 시간 한도 검증과 수기 C++ 대비 성능은 별도 지표다.

### 재현

```sh
make test test-cross
python3 -B tools/select_boj.py
python3 -B tools/algorithm_coverage.py --check
python3 -B tools/boj_progress.py --check
python3 -B tools/boj_exports.py --ezc build/ezc
python3 -B tools/boj_test.py --problem 10999 --ezc build/ezc --cxx g++
python3 -B tools/boj_test.py --all --measure --jobs 2 --cxx clang++ --out build/local.json
python3 -B tools/benchmark.py --all --ezc build/ezc --cxx g++
```

`--measure`는 Linux에서 `wait4`를 사용한다. 전수 실행은 여러 분이 걸리며 외부 C++20 컴파일러가 필요하다. Windows에서는 `--measure`를 빼고 설치한 `ezc.exe`와 컴파일러 경로를 지정한다. 개인 보관 문제 예제는 Git에 넣지 않는다. 예제 사전 형식은 문제 번호 문자열에 입력과 기대 출력의 문자열 쌍 목록을 대응시킨 JSON이다. `--samples 경로`를 지정해야 전용 검사 외 문제의 공식 예제까지 재현한다. 생략해도 직접 작성한 생성 사례는 실행되며 새 보고서는 예제 통과를 가정하지 않는다.

일반 생성기의 시드는 32010999에 문제 번호를 더한다. 구간 검사는 1099901을 쓴다. 실패 시 `build/boj-failures`의 입력·기대값·실제값·버전·시드·원인을 확인한다. 유효한 더 작은 생성 사례를 재실행할 수 있으면 축소 결과도 남긴다. 실패 유형에 따라 축소되지 않을 수 있다. 저장소 없는 사본에서는 커밋을 자동으로 알 수 없으므로 `--revision`을 사용한다. 저장된 전수 보고서는 복사본에서 실행해 이 필드가 비어 있다. 커밋별 변경점은 [인계 문서](HANDOFF.md), 소스 일치는 개별 해시로 확인한다.

Windows 검사는 사용자 계정의 격리 폴더와 내장 LLVM-MinGW를 이용했다. 깨끗한 가상 머신, 실제 네트워크 차단, 모든 PC에서의 설치·대회 사용 가능성은 확인하지 않았다.

## M8 기준선의 기록

2026-12-19 · [M7 기준선](TEST_REPORT_0.8.0.md) `f7005db` · [설계](adr/0012-m8-dp.md) · [명세와 예제](DP.md) · [실측과 원자료](BENCHMARKS.md)

## 판정

M8 언어·컴파일러 수용 조건을 충족했다. Windows x64용 Full 설치판과 Portable을 실제로 만들어 시험했다. 독립 설치의 최종 판정은 **부분 검증**이다. 확인한 경로와 아직 검증하지 못한 환경을 아래에 따로 기록한다.

## 구현 순서와 회귀

|단계|실행한 검사와 결과|
|---|---|
|변경 전|별도 디렉터리의 M7 소스에서 GCC `make test test-cross`와 Windows 실제 엔진 포함 Rust 43건 통과|
|참조 전개 `29079a2`|GCC 실빌드로 LIS 4와 표 6을 확인했다. [첫 전수 검사](../tests/test_dp_reference.py), 추적과 비용 검사를 실행했다. Clang에서도 전수 검사를 반복했다.|
|실행 전략 `f90f47f`|Clang에서 `tails`와 GCC에서 `rolling`을 각각 빌드했다. [전략 검사](../tests/test_dp_strategies.py)에서 전략이 적용될 때와 참조 전개가 유지될 때를 모두 검사했다.|
|통합 `9c17f5b`|선택 근거를 CLI·정적 분석·실행 프로필에 연결했다. Ubuntu 24.04.4 WSL2에서 GCC 13.3.0과 Clang 18.1.3으로 각각 새로 빌드해 `make test test-cross`와 `benchmarks/m2_portability.py`를 통과했다. 두 측정본에 사용한 컴파일러 소스를 대조했다.|
|Studio `242a579`|Windows 11 Home x64, Rust 1.91.1의 fmt·check·실제 엔진 연동을 포함한 50건이 모두 통과했다. Windows 실행 파일은 정적 CRT를 사용한 MSVC Rust Release와 MinGW-w64 GCC 15.2의 UTF-8 매니페스트 포함 정적 빌드다.|

### M8 정답과 실패 위치

- 길이 0~7, 원소 −1·0·1인 배열 3,280개에 중복, 64비트 경계, 동률을 더했다. 독립 정답기는 부분집합을 모두 열거해 각 끝점의 길이와 가장 이른 직전 좌표를 정한다. 시작 좌표 −2를 포함해 3,283개를 Debug·Release의 IR 평가기와 실제 네이티브 실행에서 대조했다. 구간 축약, 기본값의 지연 평가, 표 56가지와 잘못된 선언 15가지도 검사했다.
- `choice`가 있는 `tails` 요청은 참조 전개를 유지했다. 길이만 필요한 `auto`와 `tails`는 실제 변환했다. 세 경로의 전수 비교에서 불일치가 없었다. 엄격하지 않은 비교, 단위 증가가 아닌 식, 다른 기본값과 다른 인덱스는 참조 전개로 돌아갔다.
- 가로와 세로가 각각 0~8인 81가지 표를 `reference`·`rolling`·`auto`로 실제 빌드해 직접 계산한 식과 비교했다. 12×7에서 배열 칸은 84 → 14, 같은 명세의 상계는 400 → 40이었다. 예제의 최대 크기에서는 정적 상계가 10억 → 2만이다. 후자는 실제 10억 칸을 할당한 결과가 아니다.
- 과거 행을 계약·추적·중첩 분기에서 읽거나 전체 표를 집계하는 프로그램, 크기 변수가 바뀌거나 전체 크기를 입증할 수 없는 프로그램은 변환하지 않았다. 검사한 범위에서 근거 없는 자동 변환은 0건이다. 덧셈 오버플로와 열 범위 오류의 Debug 메시지와 위치가 일치했다. LIS의 관측열 `1 1 2 2 3 3 4`와 마지막 계약도 일치했다.
- [성능 비교](../benchmarks/m8_dp.py)에서 두 컴파일러 각각 16개 입력 크기, 네이티브 320회와 별도 프로필을 검사했다. 시간·공간 차수, 작은 입력의 역전, 첫 교차와 지속 구간은 [측정표](BENCHMARKS.md)에 있다. `tails`는 추가 배열 하나를 쓰고 `rolling`은 나머지 연산을 더 수행한다.

### M1~M7 보존

컴파일러별로 기존 검사 1,027건, 위치 진단 13건, 함수 진단 18건과 재귀 실행 14건, 도메인·다차원·입력 검사와 이식성 표본 2만 개, 실행기 14건, 구조 7종 축소, 자료구조 14,484연산, C++ 교차 20건과 의도한 오답 재생을 포함했다. 계약 경로 28건과 진단 13건, 추적 v1의 이전 값과 잘림, Release 계측 제거 10쌍과 독립 제출본 5개, 비용 카운터와 양방향 실행기 13세션도 통과했다. 두 프로토콜의 정상·오류·지연·조기 종료·질의 예산·기록 변조를 확인했다. [M7 전체 실행기](../benchmarks/m7_interact.py)로 두 컴파일러 각각 CF 720건과 ICPC 384건을 전부 수락하고 재생했다. 기록과 재생의 정규화된 SHA-256이 [M7 GCC 기록](../benchmarks/results/m7-gcc.json)과 [M7 Clang 기록](../benchmarks/results/m7-clang.json)에 각각 일치했다.

## Windows GUI

[GUI 회귀](../benchmarks/m5_gui.ps1)는 실제 렌더러에 키 입력을 전달하는 전용 `gui-tests` 빌드를 사용했다. 최종 Full에 포함한 `ezc.exe`를 지정하고 자식 PATH에는 Windows와 System32만 남겼다. 설치판 자체의 창 시작과 종료는 [별도 시험](../scripts/test-distribution.ps1)으로 확인했다.

- 첫 실행에서 ez와 미저장 C++20 템플릿의 F5 결과는 모두 15와 AC였다. 분리한 실행 파일의 출력, 내장 도구 진단, Complexity의 `tails` 표시도 확인했다. 두 번째 프레임까지 2.826초, 첫 F5 입력부터 판정까지 10.363초였다.
- 첫 장시간 검사에서는 여러 빌드를 동시에 수행하다 내부 210초 제한에 도달했다. 시험용 코드에 중복된 제한을 없애고 PowerShell 한 곳에서 전체 제한 720초를 적용했다. 편집 지연 기준은 유지했다.
- 재검사에서 최초 실행 단계 69, 편집·저장·검증·축소·취소·추적·비용·대화 단계 45, 재시작 단계 80이 각각 PASS였다. 1만 행 편집에서 [86개 표본](../benchmarks/results/m8-gui.csv) 중 작업 실행 중 24개, 다음 프레임 진입까지 중앙값 16.915ms, p95 21.561ms, 최대 24.938ms였다. 기준은 p95 50ms 이하다.


## 배포 검증과 범위

[Full 설치판과 Portable](DISTRIBUTION.md)은 LLVM-MinGW 20261215 UCRT x64와 Clang 23.1.8을 포함한다. 오프라인 캐시와 고정 SHA-256을 사용해 패키지를 만들고 별도 검사 명령들을 실행했다. [제3자 고지](LICENSES.md), [DLL·실행 의존성](DEPENDENCIES.md), [도구 선택 근거](TOOLCHAIN.md)를 확인했다. 네 산출물과 `sizes.json`의 SHA-256을 생성 후와 최종 복사 후에 확인했다.

|항목|바이트|
|---|---:|
|Full 설치판|99,312,961|
|Full Portable ZIP|104,481,870|
|Full Portable 압축 해제|364,876,113|
|내장 도구 폴더|337,904,731|
|Lite ZIP|4,135,694|
|CLI ZIP|893,201|

- [배포 형태별 시험](../scripts/test-editions.ps1)에서 명시한 GCC, PATH의 GCC가 있어도 우선하는 내장 Clang, Lite와 CLI의 외부 GCC 탐색과 합계 15, 누락된 LLVM DLL 및 외부 컴파일러 부재 진단이 통과했다.
- [설치 시험](../scripts/test-installer.ps1)은 이전 0.8.0 실행 파일로 만든 시험 패키지를 설치하고 0.9.0으로 업데이트했다. 버전 전환, 손상시킨 템플릿 복구, 설치 파일 5,290개의 크기와 핵심 4개 파일의 SHA-256을 Portable과 대조했다. 제거 뒤 사용자 프로젝트 파일만 남았다.
- [쓰기 거부 시험](READ_ONLY_TEST.md)에서 읽기 전용 설치 폴더와 사용자 작업 폴더를 분리해 진단·실행·빌드·독립 실행을 확인했다.
- [시스템 PATH 검사](../scripts/test-distribution.ps1)는 Windows 11 Home x64 비관리자 프로세스에서 개발 도구 환경 변수를 지우고 한글·공백·Ω 경로에 설치했다. 첫 시험은 렌더러의 제목 없는 창을 너무 일찍 닫아 세션 생성 확인에 실패했다. 검사 코드를 고쳐 실제 제목이 있는 응답 창과 정상 종료·세션 생성을 확인하고 업데이트와 제거 전후 세션 SHA-256을 대조했다.
- 합계 예제의 ez와 C++20, 혼합 풀이, DSU·Fenwick·Segment Tree, verify 오답과 `1 -1` 축소, 수정 후 재생과 stress, 계약·Trace, 행 DP와 CF 대화·재생, 단일 C++20 내보내기 및 재빌드, 별도 실행 파일을 확인했다. Portable은 별도 폴더에 풀어 두 언어와 Studio 창을 시험했다.

### 확인하지 않은 항목

이 PC는 개발 도구가 설치된 Windows 11 Home이다. Windows Sandbox가 없고 별도 초기화된 Windows VM을 사용하지 못했다. PATH·임시 경로·세션을 분리했고 핵심 작업에서 별도 다운로드를 요청하지 않았으나 네트워크 자체를 차단하지는 않았다. 실제 개발 도구 미설치, 완전한 오프라인 설치와 외장 이동식 매체는 미검증이다. `/S /ISOLATED`는 실제 사용자 등록 정보를 변경하지 않으므로 설치 마법사 조작, HKCU 등록·시작 메뉴·바탕화면·파일 연결은 별도로 확인해야 한다.

수동 Windows Actions 배포 작업은 이번 로컬 시험에 포함하지 않았다. 서명과 공개 릴리스 게시를 수행하지 않았다. 공개 전 프로젝트 배포 권한 및 외부 구성 요소별 고지·소스 제공 조건의 최종 검토가 필요하다.

한 차례 시스템 시각이 약 한 시간 건너뛴 구간에서 제출본의 네이티브 빌드가 제한 시간에 걸렸다. 같은 소스와 내장 컴파일러로 다시 빌드해 출력 4를 확인했다. 컴파일 시간 제한을 유지하고 새 경로에서 배포 시험 전체를 재실행했다.

또 한 번은 정답기 프로세스가 기본 2초를 넘겼다. 해당 설치본의 같은 반례를 기본 제한으로 다시 실행해 원본·축소본 두 건 모두 AC를 확인했다. 배포 시험에는 자식 기동 편차를 고려해 풀이와 정답기의 실행 예산을 10초로 명시했다. 컴파일러와 실제 채점 기본값, 별도 실행기 한도 검사는 변경하지 않았다.

### 최종 배포판 측정

[비관리자 전체 시험 결과](../benchmarks/results/m8-windows.json)는 PASS다. 열려 응답하는 제목 있는 창까지의 시간을 사용했다. 빌드는 합계 예제를 매번 새로 컴파일하고 링크하는 실제 소요 시간이다. 실행 시간과 최대 메모리는 별도 `run`의 자식 프로세스 값이다. 한 시스템의 관측값이므로 다른 PC에서의 보장값으로 사용하지 않는다.

|항목|관측값|
|---|---:|
|설치한 전체 파일 크기|364,992,358바이트|
|첫 창 응답|1,983ms|
|Portable 창 응답|1,123ms|
|첫 빌드|4,724ms|
|반복 빌드 2회|3,610ms / 3,698ms|
|실행 시간|377.706ms|
|최대 메모리|3,379,200바이트|

Portable 5,290개, Lite 69개, CLI 54개 파일의 ZIP CRC와 중복 경로를 검사했다. 배포본의 실행 파일, 템플릿, 주요 예제와 고지를 원본과 대조했다. Portable의 `licenses` 아래 파일은 42개이고 Studio 의존성 목록에는 빌드 의존성을 포함해 176개 항목이 있다.

## 재현

Linux에서는 깨끗한 빌드 폴더에서 컴파일러별로 실행한다. 두 번째 실행은 `CXX=clang++`로 바꾼다.

```sh
export CXX=g++
make test test-cross
python3 benchmarks/m2_portability.py --ezc build/ezc
python3 benchmarks/m8_dp.py --ezc build/ezc --cxx "$CXX" --out build/dp.json
python3 benchmarks/m7_interact.py --ezc build/ezc --cxx "$CXX" --out build/dialogues.json
```

Windows에서는 [개발자 환경](DISTRIBUTION.md)에서 배포판을 생성한다. 아래 `$full`은 전체 Portable 압축을 푼 경로다. 실제 GUI 시험에는 대화형 데스크톱이 필요하다.

```powershell
pwsh -File scripts/build-release.ps1
Expand-Archive -LiteralPath build/dist/ez-Portable-x64.zip -DestinationPath build/full-test
$full = (Resolve-Path build/full-test).Path
$env:EZ_M5_EZC = "$full\ezc.exe"
cargo test --workspace --locked --offline -- --include-ignored --test-threads=1
.\benchmarks\m5_gui.ps1 -Offline -CleanPath -Ezc $env:EZ_M5_EZC
```
