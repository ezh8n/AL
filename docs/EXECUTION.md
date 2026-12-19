# ezc와 Studio의 로컬 실행·채점

`ezc`는 ez·C++20 소스 또는 이미 빌드한 프로그램을 받아 실행·비교한다. 소스를 빌드할 때는 GCC 또는 Clang 계열의 C++20 도구 체인이 필요하다. [ez Studio](IDE_DESIGN.md)는 이 CLI를 사용한다. 프로그램은 로컬에서 신뢰하는 것만 사용한다. 이 도구는 보안 격리 환경을 제공하지 않는다. [설계 결정](adr/0007-runner.md) · [구조별 규칙](SHRINKING.md) · [검사 결과](TEST_REPORT.md)

## 명령과 입력

저장소 루트에서 `build`를 PATH에 추가했거나 실행 파일 경로를 앞에 붙인다고 가정한다. 예제는 PowerShell과 Bash에서 같은 인자를 쓴다.

```sh
ezc build examples/recursion.ez --release -o build/factorial.exe
ezc run examples/problem.ez --debug --input examples/stress_demo/sample.in --expected examples/stress_demo/sample.out
ezc verify examples/kadane.ez --schema examples/stress_demo/arrays.ez --input examples/stress_demo/negative.in --against examples/stress_demo/oracle.cpp
ezc stress examples/kadane.ez --schema examples/stress_demo/arrays.ez --against examples/stress_demo/oracle.cpp --trials 1000 --seed 32 --json
ezc trace examples/m6/prefix.ez --input examples/m6/rejoin.in --trace-limit 6
```

- `build`는 `-o`가 없으면 소스의 확장자를 제거한다. Windows는 `.exe`를 붙인다. `run`은 입력 한 건을 표준 입력 또는 `--input FILE`에서 받아 그대로 실행한다. `--expected FILE`이 없으면 성공은 OK다. `--exact`는 줄 끝을 포함한 바이트를 비교한다. 기본값은 ASCII 공백으로 구분한 모든 토큰의 일치다. 빈 출력도 비교할 수 있다.
- `verify`는 한 입력을 판정한다. `--against PROGRAM` 또는 `--expected FILE` 중 하나를 사용한다. 독립적인 `--checker PROGRAM`만 지정해도 된다. `stress`는 명세 생성기와 판정기를 반복 실행한다. 고정 정답 파일은 받지 않는다. 두 명령 모두 첫 후보 실패에서 멈춘다.
- [`trace`](TRACE.md)는 `.ez` 풀이 하나를 선택한 입력 한 건으로 실행해 표준 출력에 JSON 보고서 한 건을 쓴다. 풀이의 출력은 `stdout` 필드에서 읽는다. `--trace-limit N`은 `track`과 `observe`를 합친 이벤트 한도다. 기본값은 10,000이며 0부터 100,000까지 지정할 수 있다. 한도를 넘어도 풀이와 계약 검사는 계속된다. `--input`을 생략하면 표준 입력을 읽는다.
- `.ez`는 ez2cpp, `.cpp`·`.cc`·`.cxx`는 C++20으로 빌드한다. ez는 `.ez`만 받으며 이전 확장자는 소스·실행 파일·명세 모두에서 거부한다. 그 밖의 경로는 이미 준비한 실행 파일로 취급한다. 경로와 인자를 셸에서 조합하지 않는다. `--cxx PATH` 기본값은 `g++`다. `--release`는 기본값으로 `-O2`, `--debug`는 `-O0`과 ez 디버그 검사를 쓴다. `--opt`는 ez의 선택적 IR 최적화를 켠다. `build`·`run`의 `--export-cpp PATH`는 선택한 프로필의 C++을 남긴다.
- 동일 명령 안에서 정규화한 소스 경로가 같으면 한 번만 빌드한다. 별도 작업 폴더에 소스 스냅샷과 프로그램을 두고 반환 시 정리한다. 로컬 헤더는 C++ 원본 폴더에서 찾는다. 작업 폴더는 한 명령 안에서 공유하므로 프로그램은 파일에 사례 간 상태를 남기지 않아야 한다. 환경·선빌드 바이너리와 일반 C++ 빌드의 개별 헤더 원문은 자동으로 보관하지 않는다.

## 비용과 대화 실행

`ezc profile examples/m7/cost.ez --input examples/m7/cost.in`은 [정적 상계와 실제 횟수](COST.md)를 함께 준다. `--input` 대신 `--static`을 쓰면 C++ 컴파일러 설치 없이도 IR을 분석한다. `ezc interact examples/m7/lost.ez --protocol cf1167b --seed 42 --record trial.record`로 [대화 파일](INTERACTIVE.md)을 만들고 `ezc interact examples/m7/lost.ez --replay trial.record`로 현재 코드와 대조한다.

두 명령 모두 기본 출력은 JSON 한 객체다. `--cxx`, `--opt`, `--time-ms`, `--memory-mib`, `--output-bytes`를 지원한다. 프로필은 Release IR을 사용한다. 대화 실행에서 `--debug` 또는 `--release`로 풀이 빌드를 선택한다. 이미 빌드한 실행 파일은 다시 컴파일하지 않는다. `OK`·`AC`는 종료 0, `TOOL_ERROR`는 2, `CANCELLED`는 130, 나머지 판정은 1이다.

## Studio에서 같은 작업 실행하기

[Studio 요청](../studio/src/runner.rs)은 실행 직전의 풀이·열린 탭·팀 파일을 임시 작업 공간에 준비한다. 소스와 판정 설정의 경로는 작업 공간 기준으로 지정한다. GUI는 후보, 정답기와 판정기로 `.ez`, `.cpp`, `.cc`, `.cxx` 소스를 받으며 외부 명세는 `.ez`만 받는다. 이미 빌드한 실행 파일을 지정할 때는 CLI를 사용한다.

|화면 동작|CLI에 전달하는 작업과 판정|
|---|---|
|F5|선택 샘플로 `run --input`을 호출한다. 비교를 켠 경우에만 `--expected`를 준다. 정답기와 사용자 판정기 설정은 쓰지 않는다.|
|Shift+F5|샘플마다 별도의 `run`을 순서대로 호출한다. 각 판정과 빌드 횟수를 모은다. 전부 AC이면 AC, 실패 없이 미비교 사례가 있으면 OK, 실패가 있으면 첫 실패를 표시한다.|
|F6|선택한 샘플로 `verify`를 호출한다. **Oracle**이 있으면 `--against`, 없으면 비교가 켜진 샘플의 `--expected`를 사용한다. **Checker**는 단독으로도 지정할 수 있다.|
|F7|`stress`에 **Seed**, **Trials**, 선택한 경계 스케줄을 전달한다. 초기 설정은 시드 32, 100건이다. 고정 기대값을 사용하지 않는다.|
|F9|**Cases**에서 선택한 폴더를 `replay --case`에 전달한다. 원본과 축소본을 현재 풀이 및 현재 판정 설정으로 확인한다.|
|Ctrl+Shift+P|**Complexity**에서 선택한 입력으로 상계와 카운터를 비교한다.|
|Ctrl+Shift+I / L|**Interactive**에서 새로 실행하거나 같은 기록에 현재 풀이를 대조한다.|
|F10|**Trace**에서 선택 샘플로 현재 `.ez` 풀이를 추적한다. B에 다른 풀이를 고르면 같은 입력으로 두 번째 `trace`를 호출한다. **Pin A**로 고정한 기록은 같은 입력에서 다시 쓴다.|
|F11|**Trace**의 두 기록에서 첫 관측 차이로 이동한다. 화면에 있는 기록으로 위치를 찾으므로 재빌드나 재실행이 없다.|
|Ctrl+Shift+E|항상 `export --release --target cpp`를 요청한다. 실행 판정 없이 생성한 파일과 종료 상태를 읽는다.|

**Verify**의 **Schema**는 F6·F7·F9에 적용한다. **Shrink**는 F6·F7에서만 설정할 수 있으며 초기값은 Off다. 구조를 선택하면 초기 예산은 100이다. 고정 기대값은 축소에 쓸 수 없고 **Exact bytes**는 **Checker**와 함께 쓸 수 없다. F6·F7에서 저장한 반례는 작업 공간의 `.ez-cases` 아래에 둔다. **Cases → Refresh**는 `index.txt`가 있는 사례를 다시 찾는다. **Use reduced as new sample**은 축소한 입력만 새 샘플로 가져온다.

Studio의 **ms**와 **MiB**는 0일 때 해당 CLI 옵션을 생략한다. 기본 프로필은 Release다. 헤더 탐색, Windows 도구 설정, 미리보기와 제출 파일의 차이는 [C++ 연동](CPP_INTEGRATION.md)을 따른다.

F10은 선택한 샘플 입력, 편집 중인 파일, C++ 컴파일러, 최적화와 실행 한도를 사용한다. 전용 추적 프로필이 적용되므로 화면의 Debug 선택과 무관하다. 기대값·정답기·판정기·외부 명세는 적용하지 않는다. 두 풀이의 관측 차이는 [추적 화면](TRACE.md)에서 확인한다. 채점 결과가 필요하면 F5 또는 F6을 사용한다.

## 독립 C++과 혼합 프로그램

[M4의 헤더 및 빌드 규칙](CPP_INTEGRATION.md)을 따른다. 제출본이 필요한 독립 C++과 혼합 소스는 로컬 헤더를 펼친 결과를 컴파일한다. 번들에 넣지 못한 후보의 소스 오류는 CE다. `shared_headers`는 후보와 정답기가 공유한 로컬 헤더를 JSON에 표시한다. 같은 알고리즘 구현을 함께 쓰면 두 출력의 일치만으로 오류를 확인하기 어렵다.

저장 사례의 `meta.json`에는 프로그램별 `headers`와 가능한 경우 `submission`이 있으며 혼합 프로그램은 `submission-N.cpp`에 그 번역 단위를 기록한다. 저장한 스키마로 입력을 다시 검사할 때는 이전 헤더가 필요 없다. 일반 C++ 파일을 다시 빌드하려면 해당 소스가 사용하는 현재 헤더가 필요하다. `replay`가 실제로 실행하는 대상은 현재 지정한 후보·참조다. 사례 디렉터리에 로컬 파일 이름과 헤더 내용이 들어갈 수 있으므로 공유 전 확인한다.

## 생성과 입력 검사

후보의 [ProblemSpec](PROBLEM_SPEC.md)을 기본으로 쓴다. `--schema FILE`로 다른 ez 소스의 `problem:` 블록을 선택하면 기존 `read` 풀이도 검증할 수 있다. 작은 범위에서 생성한 각 사례를 후보와 ez 정답기에 선언된 명세로도 검사한다. 이 검사는 실제 사례 단위이며 두 명세의 전체 포함 관계를 증명하지 않는다.

`stress`는 기본적으로 시작 시드 1, 100건이다. `--boundary`로 경계 스케줄을 고를 수 있다. `generate`와 같은 SplitMix64 v1 스트림을 한 번 열고 한 사례씩 처리한다. k번째 입력은 `ezc generate SCHEMA --seed S --count k`의 마지막 행이다. 경계 모드를 사용했다면 재생성에도 `--boundary`를 준다. 숫자는 10진 정수이며 생성기 실패, 유효성 검사 실패, 도구 실패는 통과 건수에 넣지 않는다. 수동 입력은 바이트 그대로 보관한다.

## 자원과 판정

|인자|기본값과 단위|
|---|---|
|`--time-ms N`|후보 명세의 시간, 없으면 외부 명세를 사용하고 지정값이 없으면 2,000 ms다. 소수 밀리초는 올린다.|
|`--memory-mib N`|명세의 바이트 예산을 사용하고 미지정 시 제한하지 않는다. CLI의 1 MiB는 1,048,576바이트다.|
|`--output-bytes N`|표준 출력과 표준 오류를 합쳐 1,048,576바이트까지 허용한다.|

지정한 실행 한도는 프로그램별로 적용한다. 컴파일러는 호출당 120초와 출력 4 MiB를 별도로 사용한다. [공통 실행기](../compiler/runner.hpp)는 Windows에서 일시 정지 상태로 만든 자식을 Job에 묶은 뒤 실행한다. Linux에서는 자식의 프로세스 그룹을 관리한다. 정상 종료 뒤 남은 자손과 한도 초과·취소 시 같은 그룹을 정리한다. 그룹을 벗어난 Linux 프로세스까지 격리하지 않는다.

시간은 프로세스 시작을 포함한 벽시계로 측정한다. 메모리는 초과가 관측되면 종료한다. 순간적인 초과나 할당 실패를 모두 사전에 막지는 못한다. Windows는 Job 전체의 최고 커밋량, Linux는 직접 자식의 RSS 표본과 `wait4` 최고 RSS를 사용한다. Linux 수치는 자손 전체의 동시 사용량 합이 아니다. 증거 없는 비정상 종료는 RE다.

`--json`은 판정, 역할, 출력, 오류, 종료 코드, 경과 마이크로초, 메모리 바이트, 실행 한도, 검사 사례 수, 실제 빌드 수를 반환한다. `wall_us`와 `peak_bytes`는 표시 중인 후보 한 건의 값이다. `max_child_bytes`는 채점용 자식별 최고치 중 최댓값이다. JSON의 손상된 UTF-8 바이트는 U+FFFD로 표시하며 파일은 원래 바이트를 유지한다.

`trace`는 `--json`을 생략해도 같은 보고서에 `trace` 객체를 추가한다. `--output-bytes`는 풀이의 표준 출력과 오류에 적용한다. 이벤트는 별도 파일에 기록하며 시간·메모리 사용량에는 추적 비용이 포함된다. 실행 성공 여부는 `verdict`로, 남은 기록의 범위는 `trace.complete`와 `trace.truncated`로 확인한다. 계약 실패는 RE이며 진단과 기록된 이벤트를 함께 볼 수 있다. 잘못된 요청은 추적 객체가 없을 수 있다.

|종료 코드|의미|
|---|---|
|0|빌드·실행 OK 또는 검사한 범위에서 AC|
|1|후보 빌드 오류 CE, 실행 오류 RE, 시간 TLE, 메모리 MLE, 출력 OLE, 오답 WA|
|2|요청·입력 오류 또는 도구 실패 TOOL_ERROR. `role`로 정답기와 사용자 판정기 등을 구분한다.|
|130|Ctrl+C 등으로 중단한 CANCELLED|

### Studio의 작업 수명과 화면 표시

[작업 스레드](../studio/src/client.rs)가 임시 폴더 생성과 파일 복사, 프로세스 대기, 결과 처리를 맡는다. [프로세스 어댑터](../studio/src/process.rs)는 Windows에서 Job Object, Unix에서 프로세스 그룹으로 CLI를 관리한다. **Esc** 또는 **Stop**으로 중단하면 취소된 작업의 출력과 제출 미리보기를 폐기한다. 작업을 시작할 때와 마칠 때의 파일 내용 또는 편집 버전이 다르면 **STALE**로 결과를 무효화한다. STALE은 Studio 내부 상태이며 CLI 종료 코드에는 추가되지 않는다.

판정은 CLI가 원래 바이트로 수행한다. Studio는 실행 계열의 JSON과 종료 상태를 함께 확인한 뒤 결과를 표시한다. 풀이의 출력 한도와 별도로 CLI 응답 96 MiB, CLI 진단 8 MiB, C++ 미리보기 파일 64 MiB의 읽기 한도가 있다. **Cases**에서 표시하는 입력과 메타데이터는 파일당 16 MiB까지 읽는다. UI의 미리보기 글자 수 제한과 CLI의 자원 한도는 서로 다르다.

## 사용자 판정기

`--checker PROGRAM`은 `PROGRAM INPUT ACTUAL [EXPECTED]` 형태로 파일 경로를 받는다. 참조 파일은 정답기 또는 고정 정답을 지정했을 때만 전달한다. 정상 종료 0은 AC, 1은 WA다. 다른 코드, 시간 초과, 과다 출력 등은 checker 도구 오류다. 첫 출력 줄은 실패 속성 ID, 이어지는 줄은 설명이다. ID가 없으면 `checker`다. `--exact`와 함께 지정할 수 없다. [구간 판정기](../examples/stress_demo/checker.cpp)는 여러 최적해를 허용하고 범위 위반과 최적값 불일치를 구분한다. [격자 매칭](../examples/checkers/matching.cpp)은 쌍의 형식과 독립적으로 계산한 최적값을 확인한다. [실수 판정](../examples/checkers/tolerance.cpp)은 두 수를 각각 절대오차 10⁻⁶ 이하로 비교한다.

## 실패를 재현하고 수정 확인하기

```sh
ezc verify examples/stress_demo/buggy.ez --schema examples/stress_demo/arrays.ez --input examples/stress_demo/negative.in --against examples/stress_demo/oracle.cpp --shrink array --budget 40 --out counterexample/demo
ezc replay examples/stress_demo/buggy.ez --case counterexample/demo --against examples/stress_demo/oracle.cpp
ezc replay examples/kadane.ez --case counterexample/demo --against examples/stress_demo/oracle.cpp
```

앞 두 명령은 의도한 WA로 1을 반환한다. 마지막 명령은 두 사례를 모두 통과하면 0을 반환한다. 같은 `--out`을 덮어쓰지 않는다. 생략하면 `counterexample/` 아래 새 경로를 만든다. 실패 기록에는 로컬 경로와 소스가 포함될 수 있으므로 외부 공유 전에 내용을 확인한다.

- `original.in`과 `reduced.in`은 항상 별도로 쓴다. `original/`에 원래 실행의 정답·후보 출력과 진단을, 최상위에 마지막 채택 결과를 둔다. `schema.ez`와 프로그램별 소스가 있으면 함께 저장한다. `meta.json`에는 형식·버전·시작 시드·사례 번호·명령·한도·실행 결과·축소 이력과 재확인 결과를 남긴다. `index.txt`가 마지막에 기록된다.
- `--shrink`에는 [일곱 구조](SHRINKING.md) 중 하나를 명시한다. 고정 정답은 축소할 수 없다. 원본이 WA일 때만 같은 판정·속성 ID를 재확인한다. `--budget N` 기본값은 200이다. 첫 실패 이후의 원본 재검사 1회와 제안당 최대 2회의 판정 전체가 한도에 포함된다. 예산 0이면 실행을 추가하지 않는다. 다음 2회를 확보할 수 없으면 새 제안을 받지 않는다. 판정 한 번은 정답기·후보·판정기의 한 조합이다.
- `replay`는 저장된 명령을 실행하지 않는다. 현재 후보와 같은 방식의 판정 구성(`--against`·`--expected`·`--checker`·`--exact`)을 다시 지정한다. 저장한 명세를 기본으로 사용하고 `--schema`로 대체할 수 있다. 실행 프로필과 한도는 현재 명령 기준이다. 두 사례의 판정을 개별 보고하며 하나라도 실패하면 성공을 반환하지 않는다. 입력을 자동 재생성하거나 기존 실패 기록을 바꾸지 않는다.
- 반례의 내부 상태를 보려면 `ezc trace examples/m6/buggy.ez --input counterexample/demo/reduced.in`처럼 추적문이 있는 풀이와 입력 한 건을 선택한다. `original.in`으로 바꾸면 원본을 추적한다. `replay --case`는 [추적 JSON](TRACE.md)을 읽지 않는다.
