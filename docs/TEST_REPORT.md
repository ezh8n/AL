# ez 0.9.0 · M8 점화식과 Windows 배포 검증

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
