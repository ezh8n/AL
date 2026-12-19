# ez 0.8.0 · M7 비용·대화 검사 기록

2026-12-19에 [M6 기준선](TEST_REPORT_0.7.0.md) `399829f`에서 출발했다. 버전이 있는 [비용 프로필](COST.md)과 [양방향 대화 기록](INTERACTIVE.md)을 추가하고 M6의 계약과 추적 v1을 유지했다. [ADR 0011](adr/0011-m7-cost-interaction.md) · [측정표와 원자료](BENCHMARKS.md)

## 개발과 회귀 검사

|단계|검사 내용과 결과|
|---|---|
|변경 전|M6 커밋의 독립 작업 트리에서 GCC `make test test-cross`와 Windows 실제 엔진 포함 Rust 36건이 통과했다.|
|비용 `b53b2e6` · `9aef089`|[수기 기대값 대조](../tests/test_cost.py)에서 작은 입력의 카운터 오차가 0이었다. 반복·분기·단락·반환·중첩 축과 집계·자료구조·통신 출력·재귀·대입·64비트 상계 초과를 포함했다. 단항 양수와 손상된 음수 기록을 보완했다. 같은 출력 문장을 Debug와 Release, 독립 IR 평가기에서 실행했다.|
|M6 호환|[계약](../tests/test_contracts.py) 실행 28건과 오류 진단 13건, [추적 v1](../tests/test_trace.py)의 예산·잘림·중단·이전 값 검사를 통과했다. [제출본 검사](../tests/test_instrumentation.py)에서 Release 변환 10쌍의 일치와 독립 C++ 빌드 5건을 확인했다. 계측 표식과 비용 파일 이름도 검사했다.|
|실행기 `1e4f6be`|[양방향 자식 검사](../tests/duplex.cpp) 13세션에서 동시 출력, stderr, EOF, 버스트, 자원 한도, 취소와 후손 정리를 확인했다. [기존 실행기](../tests/test_runner.cpp) 14건도 통과했다.|
|전략·재생 `493af21` · `b9994c8`|[상태 기계](../tests/protocol.cpp), [실제 자식](../tests/test_interactive.py), [재생](../tests/test_dialogue.py)으로 두 문제의 정상·오류·지연·재생을 확인했다. 같은 위치 질의, 다섯 번째 CF 질문에 0, 0 이후 출력, Sphinx의 범위 오류·정확한 질문 수·거짓값·조기 종료와 추가 출력, 고의 지연과 대기 초과를 구별했다. 한도 초과 수락은 0건이었다.|
|Studio `3bd3787`|[실제 Windows GUI](../benchmarks/m5_gui.ps1)에서 샘플 실행·검증·스트레스·축소·재실행·제출·취소와 Trace 최초 차이·재합류·잘림을 검사했다. Complexity에서 추정과 측정·정적 전용을 구분했고 Interactive에서 4회 질의와 9개 메시지, 정상 재생과 미저장 변경의 첫 불일치를 확인했다.|

## 프로토콜별 결과

CF 1167B의 720개 순열, ICPC Sphinx의 64개 작은 상태와 여섯 전략을 합쳐 **각 도구 체인에서 1,104회 실행과 1,104회 재생**을 검증했다. 질문과 응답, 최종 답을 포함한 10,704개 메시지의 원본과 재생이 일치했다. GCC와 Clang의 정규화된 대화 해시도 일치했다. [측정표](BENCHMARKS.md)에 최종 빌드의 방향별 전달 p95와 명령을 기록했다. Windows의 별도 측정은 8개 사례다. ICPC의 모든 거짓값이나 온라인 판정을 검증했다고 해석할 수 없다.

재생 회귀는 질문 공백, 두 번째 질의 변경과 정상 종료 후 누락, 비정상 종료 후 남은 조각, 잘린 파일과 손상된 응답·종료 코드·전달 상태를 다룬다. 첫 차이 이후의 응답은 전달하지 않는다. 기록을 읽지 못한 경우 현재 풀이를 빌드하지 않은 것도 확인했다.

## Windows 실행과 지연

Windows 11 x64, Core Ultra 5 125H, GCC 15.2 MinGW-w64와 Rust 1.91.1을 사용했다. 실제 엔진 연동 3건을 포함한 Rust 검사 **43건**이 통과했다. 일반 Release와 `gui-tests` 전용 바이너리는 분리했다. GUI는 매회 새 임시 작업 공간에서 시작해 검사 단계 45와 재시작 단계 80의 성공을 확인했다.

각 회차마다 1만 행 편집기에서 입력 후 다음 프레임까지 86건을 수집했다. 이 중 24건은 작업 스레드 실행 중이었다. 가장 가까운 상위 순위의 p95가 50ms 이하라는 기준을 두 번 모두 만족했다.

|측정|중앙값|p95|최대|
|---|---:|---:|---:|
|[첫 검사](../benchmarks/results/m7-gui-1.csv)|15.287ms|18.788ms|20.548ms|
|[대기·재생 보완 후](../benchmarks/results/m7-gui-2.csv)|16.164ms|18.369ms|19.129ms|

전체 빌드와 동시 실행 중 최초 비용 측정에서 한 번 2초 제한에 도달했다. 기본 제한 재실행과 비용 회귀가 통과했다. 엔진 연동에서 판정기 생성 중 첫 대기 기한이 지나던 문제는 두 자식을 모두 시작한 후부터 대기 시간을 재도록 수정했다. 전체 시간 예산은 유지했다. 기한과 같은 시각에 관찰한 줄이 이미 지난 기한을 초기화하는 경로도 차단했다. 변경 뒤 두 도구 체인과 Windows에서 대화·재생 검사를 다시 통과했다.

## 회귀 범위와 재현

WSL2 Ubuntu 24.04의 GCC 13.3과 Clang 18.1.3으로 별도 빌드한 `make test test-cross`와 [이식성 검사](../benchmarks/m2_portability.py)가 통과했다. 함수·재귀, IR과 생성 코드와 Python의 대조 60건, ProblemSpec, 난수와 경계값 각 10,000건, 일곱 반례 구조, M4 자료구조 14,484연산, C++ 교차 대조 20건과 오답 축소를 포함한다. 이후 대기·재생 보완에 영향을 받는 양방향 실행기와 대화·재생 검사는 최종 소스로 다시 빌드했다.

```sh
make test test-cross CXX=g++
python3 benchmarks/m2_portability.py --ezc build/ezc
python3 benchmarks/m7_interact.py --ezc build/ezc --cxx g++ --out build/m7-full.json
```

Clang은 다른 빌드 디렉터리에서 `CXX=clang++`와 `--cxx clang++`로 바꾼다. Windows에서는 [README](../README.md)에 따라 `ezc.exe`를 빌드한다.

```powershell
$env:EZ_M5_EZC = (Resolve-Path build/ezc.exe).Path
cargo check --workspace --locked --offline
cargo test --workspace --locked --offline -- --include-ignored --test-threads=1
cargo build --workspace --release --locked --offline
.\benchmarks\m5_gui.ps1 -Offline -Ezc build/ezc.exe
```

오프라인 Rust 명령에는 의존성 캐시가 필요하다. 임의의 외부 C++ 본문과 자식의 실제 입력 소비 시각은 계측하지 않았다. 대화형 검사는 신뢰하는 로컬 코드에 한정했다.
