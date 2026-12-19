# ez 0.7.0 · M6 계약·추적 검사 기록

2026-12-19에 [M5 기준선](TEST_REPORT_0.6.0.md) `e8fb041`에서 출발했다. [ADR 0010](adr/0010-contracts-trace.md) · [컴파일러와 규약](CONTRACTS.md) `4e3b3e8` · [Studio와 비교](IDE_DESIGN.md) `6817a62` · [성능과 원자료](BENCHMARKS.md)

## 검증 순서와 결과

|단계|실행 결과|
|---|---|
|M5 기준선|변경 전 Linux GCC `make test test-cross`, Windows Rust 검사와 실제 엔진 연동 21건을 재실행했다.|
|언어와 IR|[구조 검사](../tests/test_pipeline.cpp)로 타입 검사, 계약 ID·위치와 증명 여부, Debug의 계약 유지, 추적에서 관측 보존, Release 도달성 분석에서 전용 함수 제거를 확인했다. 첫 실제 네이티브 빌드 후 위치·함수·Release 의존성·C++ 연동을 재검사했다.|
|계약|[계약 검사](../tests/test_contracts.py)에서 네이티브 실행 경로 28건과 오류 진단 13건을 확인했다. 정수 범위 증명과 대입 이후 unknown, 호출되지 않은 함수의 not_run, 루프 첫 검사·continue·break·중첩 return, 배열·그래프 검사, 항등원 양쪽·닫힘·결합법칙 위반을 포함했다.|
|추적|[규약 검사](../tests/test_trace.py)에서 실행 ID·순번·위치, 같은 이름으로 기록한 셀과 관측점 구분, int64 양 끝값, 이전 값, 예산 0·정확히 소진·초과, 강제 종료와 계약 위반 후 접두사 보존, 잘못된 행 거부를 확인했다. Windows에서 별도로 100,001개를 시도해 100,000개만 기록하고 잘림으로 표시했다.|
|상태와 최초 차이|[Rust 대조](../studio/src/trace/tests.rs)는 실제 CLI 두 개의 결과에서 모든 이벤트 직후의 상태를 독립적으로 계산한 구간 합과 비교한다. [플레이어 검사](../studio/src/playback.rs)는 단기 이동과 이력 검색의 결과를 1,200개 이벤트의 정방향·역방향 전체와 임의 이동에서 비교한다. 같은 키의 반복, 재정렬·누락, 중단·잘림, 재합류와 10만 이벤트의 한계도 검사했다.|
|Release|[제출본 비교](../tests/test_instrumentation.py)는 5개 소스에서 `--opt`를 켜고 끈 10개 조합의 Release C++과 지시문을 비운 기준 소스가 같은지 대조한다. 단일 파일 5개를 독립 빌드해 표식 부재와 출력 일치, 기록 파일 미생성을 확인했다. 제거되는 식에 0으로 나누기와 잘못된 인덱스도 넣었다.|
|비용|같은 입력과 `-O2`로 [104회 실행](BENCHMARKS.md)했다. 10만 이벤트를 모두 남기는 경우 네이티브 실행 시간 중앙값은 GCC 101.798ms, Clang 119.282ms였다. 같은 풀이의 Release는 각각 2.150ms, 2.381ms였다. 기록 중단 전의 전체 결과를 남기려고 매 이벤트마다 파일을 flush한다.|

## Windows Studio

Windows 11 x64, Intel Core Ultra 5 125H, GCC 15.2 MinGW-w64, Rust 1.91.1과 eframe 0.32.0을 사용했다. 일반 Release와 `gui-tests` 실행 파일을 구분하고 Cargo 잠금 파일과 로컬 캐시로 빌드했다. 실제 CLI를 사용하는 2건까지 포함한 **Rust 36건이 모두 통과**했다. Windows에서 계약·추적·Release 비교·기존 CLI·혼합 제출과 일곱 구조의 반례 검사도 통과했다.

[실제 창 검사](../studio/src/probe.rs)는 별도 한글 경로와 세션을 만들고 egui 이벤트 큐를 사용한다. 원래 M5의 1만 행 편집·저장·실행 중 수정에 따른 STALE, F5·F6·F7·F9, 축소·저장·재생과 수정 후 AC, 혼합 내보내기, Esc 취소와 자손 정리, 독립 C++ 실행, 미저장 헤더, 폴더 전환과 여러 샘플을 유지했다. 저장한 제출본은 별도 빈 디렉터리에서 다시 빌드해 −1을 확인했다.

두 번째 파일을 선택하고 F10으로 캡처했다. 세 관측점을 대응시켜 한 번의 값 차이와 한 번의 누락을 구별했다. F11로 이동한 화면에서 `prefix[1]`의 값과 복원된 `values[1]`은 A에서 −11, B에서 −10이었다. 다음 관측점에서 −1로 다시 같아졌다. 처음으로 이동, 재생·일시 정지, 이전 실행 고정, 한 이벤트에서 잘린 기록의 미확인 상태, 예산 0에서 계약 요약을 확인했다. 첫 프로세스는 `38 PASS`, 마지막 탭·미저장 헤더·반례를 복구한 새 프로세스는 `80 PASS`로 끝났다. [검사 스크립트](../benchmarks/m5_gui.ps1)는 이 동선에서 첫 차이를 렌더링한 `comparison.png`도 임시 폴더에 저장한다.

|회차와 CSV|표본 수|전체 p50 ms|전체 p95 ms|작업 중 p95 ms|최대 ms|50ms 기준|
|---|---:|---:|---:|---:|---:|---|
|[첫 통합](../benchmarks/results/m6-gui-1.csv)|86|8.532|13.902|10.193|22.367|통과|
|[별도 회귀 작업과 동시 실행](../benchmarks/results/m6-gui-2.csv)|86|16.480|58.915|72.908|95.733|초과|
|[최종 독립 실행](../benchmarks/results/m6-gui-3.csv)|86|8.821|16.608|16.608|18.111|통과|

모든 회차에서 작업 중 24개를 포함한다. 키·텍스트를 받은 편집 프레임에서 다음 프레임이 시작될 때까지의 시간에 최근접 순위법을 적용했다. 1만 행 파일에서 85개, 헤더에서 1개를 수집했다. 디스플레이의 물리적 지연은 포함하지 않는다. 둘째 회차에서도 GUI 동선과 재시작은 통과했지만 시간 기준을 넘었다. 별도 회귀 빌드를 끝낸 다음 동일한 50ms 기준과 Studio의 자체 컴파일 부하를 유지해 마지막 회차를 검증했다. 무거운 동시 부하에서 50ms를 보장하지 않는다.

## 전체 회귀와 재현

WSL2 Ubuntu 24.04의 GCC 13.3과 Clang 18.1.3 각각에서 `make test test-cross`와 [M2 이식성 검사](../benchmarks/m2_portability.py)를 통과했다. 기존 1,027건, 함수·재귀, IR·생성 코드·Python 대조 60건, ProblemSpec과 명목 축, 난수와 경계값 각 10,000건, 일곱 반례 구조·판정기, M4 자료구조 14,484연산, C++ 교차 대조 20건과 오답 축소도 포함한다. 참조 해석기는 M6 계측 프로필을 명시적으로 거부하도록 보완했고 변경 뒤 양쪽 컴파일러에서 60건 대조를 다시 통과했다. M6의 상태 대조는 네이티브 기록과 독립 계산으로 검증했다.

```powershell
cargo fmt --all -- --check
cargo check --workspace --locked --offline
cargo build --release --workspace --locked --offline
$env:EZ_M5_EZC = (Resolve-Path build/ezc.exe).Path
cargo test --workspace --locked --offline -- --include-ignored
.\benchmarks\m5_gui.ps1 -Offline -Ezc build/ezc.exe
```

```sh
make test test-cross CXX=g++
python3 benchmarks/m2_portability.py --ezc build/ezc
python3 benchmarks/m6_trace.py --ezc build/ezc --cxx g++ --output /tmp/m6-gcc.json
```

Clang 검사는 별도 깨끗한 작업 트리에서 `CXX=clang++`를 사용한다. 비용 비교는 동일한 ezc로 `--cxx`만 바꾼다. 로컬에서 신뢰한 풀이와 실행기만 사용했다. 임의 C++ 내부 상태, 입력하지 않은 관측점, 잘림 이후 상태와 온라인 채점은 검증 범위에 포함하지 않는다.
