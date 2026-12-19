# ez Studio로 실행 계획 비교하기

## Windows 11 실측

Rust 워크스페이스의 전체 67개 검사와 Windows GUI 검사에서 첫 실행 84, 일반 사용 45, 재시작 80 단계의 최종 PASS를 확인했다. 숫자는 시나리오의 마지막 단계 번호다. [편집 지연](../benchmarks/results/m20-frames.csv) 86프레임 중 24프레임은 작업 중 입력이었다. 다음 프레임까지 p50 16.054ms, p95 28.851ms, 최대 49.243ms였다. 컴파일 시간이나 화면의 물리적 응답 시간과는 구별한다.

M20 번들 검사에서 처음에는 도구 체인 준비 전에 네이티브 검사를 실행해 표준 헤더가 두 번 누락됐고, 추적 한 건은 2초 실행 한도를 넘었다. 번들 doctor로 컴파일·링크·실행을 확인한 뒤 같은 시간 한도로 전체를 재실행했다. [추가 네이티브 프로그램](../benchmarks/results/m20-native.json)은 PATH에서 외부 컴파일러를 제외한 환경에서 확인했다.

[작업 공간과 편집기](IDE_DESIGN.md) · [비용 계측](COST.md) · [계약](CONTRACTS.md) · [상태 재생](TRACE.md) · [설치](INSTALLATION.md)

## RangeSum 예제로 시작하기

1. 상단 **Complexity**를 열고 **New RangeSum demo**를 누른다. [예제](../examples/algorithm/range.ez)가 새 `range-demo.ez` 초안에 열린다. 이름이 겹치면 번호를 붙인다. 이전 탭과 샘플을 유지하고 입력과 기대값이 같은 샘플이 있으면 그대로 선택한다. Ctrl+S를 누르기 전에는 소스 파일이 생기지 않는다.
2. **Ctrl+Shift+A**를 눌러 **Plan**을 연다. `data`의 원소 수가 N일 때, 선택된 `TwoFenwick`의 초기화·저장은 O(N), 구간 덧셈·합은 각각 O(log N)이다. `LazySegmentTree`도 이 연산을 지원한다. 변경 가능한 구간에 고정 누적합을 쓰는 `PrefixSum`은 제외된다. `auto`는 호환되는 첫 계획을 고른다. 실행 속도 순위는 따로 측정해야 한다.
3. **Reference candidates and cost checks**를 펼친다. 참조 전략 `Direct`는 구간을 직접 순회한다. 전체 구간에서 선형 시간이 필요해 두 로그 시간 목표가 `PROVEN_VIOLATION`으로 표시된다. 공간 목표는 충족한다. 각 비용 행과 전략 행의 **L번호**를 누르면 소스의 해당 줄로 이동한다.
4. **Ctrl+Shift+K**로 **Run both**를 실행한다. 두 실행의 출력과 경과 시간(ms), 최대 메모리(MiB)를 나란히 확인할 수 있다. 이 예제의 출력은 양쪽 모두 `20`이다. **F5**는 현재 선택한 풀이를 샘플의 기대값과 독립적으로 비교한다.

```text
3 1 1
1 2 3
1 1 2 7
2 1 3
```

첫 줄은 길이·갱신 수·질의 수다. 첫 두 값에 7을 더하면 수열은 8, 9, 3이 된다. 마지막 질의가 세 값을 더한다. 예제의 입력 구간은 1부터 세고 양 끝을 포함한다. 소스는 이를 0부터 세는 반열린 구간으로 변환한다.

## 화면에서 확인하는 근거

| 위치 | 확인할 수 있는 정보 |
|---|---|
| **Plan** | 명세 이름, 인스턴스와 상태, 갱신·질의 종류, 요청과 선택, 선택 근거, 증거 종류 |
| 후보 표 | 초기화·갱신·질의·공간 비용, 선택·적용 가능·제외 상태와 이유. 갱신이 없는 후보에는 `-`가 표시된다. |
| **Source cost declarations** | 인스턴스 또는 프로그램 단위의 목표, 계산한 상계, 판정과 이유. 후보 표의 N은 해당 컬렉션의 길이다. |
| **Cost diagnostics** | 컴파일러가 알린 반복 선형 탐색 등의 위치와 이유. 진단은 최적화가 적용됐다는 표시와 구별한다. |
| **Reference / Source strategy** | 프로그램 전체의 시간·추가 공간 상계, 기본 정수 폭, 입력 스칼라의 저장 폭과 산술 폭, 집계와 점화식의 선택 근거, 융합 수 |
| **Generated C++20** | 두 Release 출력에서 같은 줄 번호의 차이, 처음 달라진 줄, 양쪽 전체 코드 복사. 긴 줄은 마우스를 올려 확인한다. |
| **Run both** | 한 샘플에서 전략별 표준 출력 미리보기와 복사, 실행 시간과 최대 메모리, 불일치한 첫 바이트의 0 기준 위치 |
| **Measure sample / Static only** | [계측 항목별 상계와 실제 값](COST.md). 실제 계측과 실행 없는 상계 조회를 각각 선택한다. |

`PROVEN_WITHIN_BOUND`는 상계가 목표 이내임을 뜻한다. `PROVEN_VIOLATION`은 목표 위반을 보일 수 있을 때 쓴다. `UPPER_BOUND_TOO_LOOSE`는 구한 상계만으로 충족 여부를 결정하기 어려운 경우다. 분석 근거가 없으면 `UNKNOWN`이다. 개별 자료구조의 비용을 판정해도 프로그램 전체 비용은 계속 미확정일 수 있다.

`CHECKED_CONSTRUCTION`은 컴파일러가 구성 규칙을 확인한 근거다. `TEST_EVIDENCE`는 선택한 입력에서의 비교 결과다. `RUNTIME_MEASURED` 수치에는 자식 프로세스 시작·종료와 입출력이 포함된다. 최대 메모리를 얻지 못한 경우 `peak unavailable`로 표시한다. 한 번의 실행 시간과 메모리로 점근 복잡도나 성능 우위를 판단할 수 없다.

## 실행 경계와 실패 처리

**Plan**은 현재 작업 공간의 스냅숏에서 `ezc plan FILE --json`과 `ezc emit FILE --release`를 두 번씩 호출한다. 참조 쪽에만 `--strategy reference`를 붙인다. 사용자가 켠 `--opt`와 지정한 C++ 도구는 양쪽에 전달한다. 이 단계에서는 풀이를 실행하지 않는다.

**Run both**는 같은 스냅숏에서 계획과 C++을 다시 얻고 `ezc compare FILE --json --input FILE`을 호출한다. 비교는 Release 기준이다. **Editor → Samples**에서 입력을 고치고 **Verify** 탭에서 시간과 메모리 제한을 조정한다. 출력 한도는 1 MiB다. 직접 실행할 수 있는 신뢰하는 소스만 사용한다. 실행 중 **Esc**로 중지할 수 있다. 작업 중 소스·로컬 헤더·설정·샘플이 바뀌거나 취소되면 이전 결과는 게시되지 않는다.

두 표준 출력이 바이트 단위로 같으면 AC, 다르면 WA다. 줄 끝과 공백도 비교한다. 화면의 미리보기는 처음 160자까지 표시하며, 줄 끝과 탭은 이스케이프한다. 잘못된 UTF-8이 텍스트로 바뀐 경우 화면상 차이가 없어도 원본 바이트는 다를 수 있다. 첫 차이 위치는 CLI가 돌려준 원본 기준이다. 사용자가 입력한 기대값과 별도 정답기는 이 비교에서 사용하지 않는다. AC의 범위는 이 입력에 한정된다.

컴파일 오류, 한도 초과, 실행 오류와 도구 오류는 출력 불일치와 분리한다. 위치를 포함한 오류에서 **F8**로 해당 줄에 이동할 수 있다. 잘못된 종료 코드·판정 조합이나 표시한 계획과 다른 실행 전략은 정상 결과로 게시하지 않는다.

## 편집과 검증

- **Ctrl+Space**에서 `algorithm`, `collection`, `RangeSum`을 검색하면 선언과 예제를 볼 수 있다. **Go to L번호**는 현재 파일에서 색인에 처음 잡힌 선언으로 이동한다. **Complete symbol**은 이름을 삽입하고, **Load in empty editor**는 빈 탭에 예제를 넣는다. [색인](../studio/src/completion.rs)은 문자 기반이며 이름 가리기나 다른 파일의 정확한 정의까지 판정하지 않는다.
- **F6** 검증, **F7** 무작위 검사와 반례 축소, **F9** 재생, **F10** 추적은 별도 작업이다. [상태 추적](TRACE.md)의 계약 검사와 첫 관측 차이, 복원 결과를 확인할 수 있다. **Run both**는 두 실행의 최종 출력을 비교한다.
- 전체 타입 추론 결과, 입력별 최대 크기, 제거한 인덱스 검사 위치를 모든 영역에 붙이는 기능은 제공하지 않는다. 전략 후보는 컴파일러가 보고한 범위만 보인다. 선택 변경은 원본의 `using`을 고친 뒤 계획을 다시 요청한다.
- C++ 비교는 줄 번호 기준이다. 삽입이나 삭제 뒤에 차이가 이어질 수 있다. 집계·점화식 상세는 각 쪽의 첫 24건까지 표시한다. 배포용 단일 파일은 별도의 **Export**로 만든다.

## 재현 검사

```powershell
cargo check --workspace --locked --offline
cargo test --workspace --locked --offline --features gui-tests
$env:EZ_M5_EZC = (Resolve-Path build/ezc.exe).Path
cargo test --workspace --locked --offline --features gui-tests -- --ignored --test-threads=1
.\benchmarks\m5_gui.ps1 -Ezc build/ezc.exe -Offline
```

[화면 단위 검사](../studio/src/strategy/tests.rs)는 두 너비에서 egui가 그린 텍스트와 줄 번호 버튼을 확인한다. [네이티브 검사](../studio/src/runner.rs)는 실제 도구로 계획과 두 출력을 비교한다. Windows [GUI 검사](../studio/src/probe.rs)는 별도 예제 작업 공간에서 단축키로 두 화면을 열고 `algorithm-plan.png`와 `algorithm-compare.png`를 남긴다. 검사 결과와 환경은 [검사 기록](TEST_REPORT.md)을 참고한다.
