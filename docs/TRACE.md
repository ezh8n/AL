# ez 실행 추적과 두 풀이 비교

`ezc trace`는 한 입력에서 **풀이가 직접 표시한 값**을 기록한다. `track`은 배열 칸처럼 키마다 값이 있는 상태를, `observe`는 두 풀이에서 같은 의미를 갖는 관측 지점을 표현한다. Studio에서 원하는 시점의 상태를 복원하거나 두 풀이의 관측값이 처음 달라진 지점을 찾을 수 있다.

## 최종 답이 같은 두 풀이에서 차이 찾기

[올바른 풀이](../examples/m6/prefix.ez)와 [초깃값이 잘못된 풀이](../examples/m6/buggy.ez)에 [같은 입력](../examples/m6/rejoin.in)을 준다. 수열은 `-2 3 -4`다. 두 풀이 모두 최대 연속 부분합으로 `3`을 출력하지만, 두 번째 풀이는 원소가 음수 하나뿐인 첫 구간에 빈 부분합 `0`을 허용한다.

```sh
ezc trace examples/m6/prefix.ez --input examples/m6/rejoin.in
ezc trace examples/m6/buggy.ez --input examples/m6/rejoin.in
```

첫 번째 풀이의 반복문은 다음 두 문장을 실행한다.

```text
track dp, i, ending
observe prefix, i, best
```

|`i`|풀이 A의 `dp[i]`|풀이 B의 `totals[i]`|A의 `prefix`|B의 `prefix`|
|---:|---:|---:|---:|---:|
|0|−2|−2|−2|0|
|1|3|1|3|3|
|2|−1|−3|3|3|

두 풀이는 서로 다른 내부 상태를 유지한다. A의 `dp`는 해당 위치에서 끝나는 최대 부분합이고 B의 `totals`는 누적합이다. 비교할 값에는 양쪽 모두 `observe prefix, i, best`를 넣었다. 첫 차이는 키 0에서 나타나고 키 1에서 관측값이 다시 일치한다.

### Studio에서 따라 하기

1. 저장소의 `examples/m6` 폴더를 작업 공간으로 열고 `prefix.ez`를 선택한다. 샘플 입력 칸에 `rejoin.in`의 두 줄을 넣는다.
2. **Trace**를 열고 **B**에서 `buggy.ez`를 고른다. **Limit**을 6 이상으로 두고 **F10**을 누른다. Studio는 저장하지 않은 변경을 포함해 현재 풀이 A와 선택한 B를 같은 입력으로 차례대로 실행한다. **Single run**을 선택하면 A만 실행한다.
3. **F11**로 첫 차이에 이동한다. **First value change**는 값이 다른 첫 쌍, **First unmatched**는 짝이 없는 첫 지점, **Rejoin**은 첫 차이 뒤에 값과 순서가 다시 맞는 첫 관측으로 이동한다. 다시 일치한 뒤에도 다른 차이가 생길 수 있다.
4. **Aligned**에서 관측 쌍을 따라가거나 **A events**·**B events**에서 해당 실행의 모든 이벤트를 살펴본다. 좌우 화살표는 한 칸씩, **Home**과 **End**는 처음과 끝으로 이동한다. **Space**는 재생과 일시 정지를 전환한다.

같은 파일을 수정하기 전후로 비교하려면 **Pin A**를 누른 뒤 편집하고 다시 **F10**을 누른다. 새 실행이 A, 고정한 기록이 B가 된다. 고정할 때와 입력이 다르면 원래 샘플을 선택하거나 **Unpin**으로 고정을 해제한다. 이 화면은 현재 세션의 메모리에 보관한 기록을 이용한다. 별도로 저장한 CLI JSON 파일을 여는 메뉴는 없다.

## 명령과 저장 방법

```text
ezc trace FILE.ez [--input FILE] [--trace-limit N] [--opt] [--cxx PATH]
                  [--time-ms N] [--memory-mib N] [--output-bytes N] [--json]
```

입력은 `--input` 파일 한 건 또는 표준 입력에서 읽는다. `.ez` 소스만 받으며 선언된 [ProblemSpec](PROBLEM_SPEC.md)이 있으면 그 검사와 실행 한도를 적용한다. 외부 `--schema`, 정답기, 판정기 및 기대값은 받지 않는다. `--debug`, `--release`, `--export-cpp`, `-o`도 사용할 수 없다. `--opt`는 선택적 IR 최적화다. 추적용 실행 파일은 Debug 검사와 [계약](CONTRACTS.md)을 유지한 채 C++20 `-O2`로 컴파일한다.

`--json`은 생략할 수 있다. 표준 출력은 항상 [실행 보고서](EXECUTION.md) 한 건이다. 풀이가 쓴 출력은 `stdout`, 진단은 `stderr`에 담긴다. `command`에는 네이티브 빌드 인자가 들어간다. 입력 원문이 필요하면 입력 파일도 보관한다. 보고서에 로컬 경로와 사용자가 기록한 값이 포함될 수 있다.

저장소 루트에서 Bash로 실행할 때는 표준 출력을 직접 저장할 수 있다. 아래 명령은 같은 이름의 파일이 있으면 덮어쓴다.

```sh
./build/ezc trace examples/m6/prefix.ez --input examples/m6/rejoin.in > build/prefix-trace.json
```

Windows PowerShell 5.1에서 `>`로 텍스트를 저장하면 UTF-16으로 변환될 수 있다. 아래처럼 `cmd.exe`에서 네이티브 표준 출력을 파일로 직접 연결하면 UTF-8 바이트가 유지된다.

```powershell
cmd.exe /d /c 'build\ezc.exe trace examples\m6\prefix.ez --input examples\m6\rejoin.in > build\prefix-trace.json'
$code = $LASTEXITCODE
$report = Get-Content -LiteralPath build\prefix-trace.json -Raw -Encoding UTF8 | ConvertFrom-Json
$report.verdict
$report.trace.events
```

### 한도와 종료 상태

`--trace-limit`은 두 종류의 이벤트를 합친 최대 개수다. 기본값은 10,000이고 0부터 100,000까지의 10진 정수만 허용한다. 출력량 한도는 풀이의 표준 출력과 오류에 적용된다. 기록 파일과 최종 JSON의 크기는 이 출력량에 합산하지 않는다. 네이티브 실행 시간에는 키·값 계산과 기록 비용이 포함된다.

|상황|`verdict`|`trace.complete`|`trace.truncated`|
|---|---|---|---|
|정상 종료, 시도한 이벤트 수가 한도 이하|`OK`|`true`|`false`|
|정상 종료, 한도 이후에도 추적문에 도달|`OK`|`false`|`true`|
|계약 실패·산술 오류 등으로 비정상 종료|`RE`|`false`|종료 전 한도 초과를 기록했는지에 따름|
|시간·메모리·출력 한도 초과 또는 중단|`TLE`·`MLE`·`OLE`·`CANCELLED`|`false`|남은 기록에 따름|
|풀이 종료 코드는 0이지만 기록이 없거나 손상됨|`TOOL_ERROR`, `role=trace`|`false`|검증된 부분에 따름|

위 예에서 한도 6은 정확히 여섯 이벤트를 담아 완전하다. 한도 5에서는 여섯 번째 추적문을 만나는 순간 잘림을 표시한다. 이후 추적문의 키와 값은 평가하지 않는다. 풀이와 계약 검사는 계속된다. **한도 0**으로도 계약 요약을 받을 수 있다. 추적문이 한 번도 실행되지 않았다면 한도 0에서도 정상 종료 시 완전한 기록이다.

성공은 종료 코드 0, CE·RE·자원 한도 초과는 1, 잘못된 옵션이나 도구 오류는 2, 취소는 130이다. 빌드 실패 시 빈 미완료 기록이 반환될 수 있고, 요청을 파싱하지 못하면 `trace` 필드가 없을 수 있다. 먼저 `verdict`와 `stderr`를 확인한다. 실행 성공은 정답 판정과 독립적이다.

## JSON 규약 v1

아래 표는 최상위 실행 보고서의 `trace` 객체를 설명한다. 버전은 컴파일러 버전과 별도로 관리한다.

|필드|의미|
|---|---|
|`version`|정수 `1`|
|`run_id`|실행을 구분하는 비어 있지 않은 문자열. 결과나 입력의 해시로 사용하지 않는다.|
|`limit`|이 실행에서 허용한 이벤트 수|
|`events`|기록된 순서의 이벤트 배열. 길이는 `limit` 이하이며 중간 순번을 건너뛰지 않는다.|
|`truncated`|한도에 도달한 뒤 추가 이벤트를 시도했으면 참이다. 이때 배열 길이는 `limit`과 같다.|
|`complete`|풀이와 기록이 정상적으로 끝나고 잘림이 없으면 참이다.|
|`contracts`|계약별 실행 요약 배열. 강제 종료로 요약을 쓰지 못하면 일부 또는 전부가 없을 수 있다.|

### 이벤트

문법은 `track 이름, 키, 값`과 `observe 이름, 키, 값`이다. 이름은 64바이트 이내의 ez 식별자다. 키는 정수이며 값은 정수 또는 불리언이다. 불리언은 거짓 0, 참 1로 저장한다. 추적식 안에서는 사용자 함수를 호출할 수 없다. 필요한 결과를 먼저 지역 변수에 담는다. 한도가 남아 있으면 키와 값을 차례로 평가한다. 이때 발생한 인덱스 위반이나 정수 오류도 실행을 중단시킨다.

첫 번째 풀이에서 네 번째 이벤트는 다음과 같다.

```json
{"seq":3,"kind":"observe","line":16,"column":5,"object":"prefix","key":1,"before":-2,"after":3}
```

- `seq`는 0부터 시작한다. `line`과 `column`은 원본 ez 소스의 문장이 시작되는 1 기반 위치다. `kind`는 `track` 또는 `observe`, `object`는 적어 둔 이름이다.
- `key`와 `after`는 부호 있는 64비트 정수다. `before`는 직전에 기록한 값이며, 이전 기록이 없으면 필드를 생략하지 않고 `null`을 쓴다. 64비트 정수 전체를 읽으려면 정밀도를 보존하는 JSON 판독기를 사용한다.
- `track`은 같은 `(object, key)`를, `observe`는 같은 `object`를 기준으로 이전 값을 찾는다. 같은 이름을 두 종류에서 써도 기록은 독립적이다. 위 예에서 키가 0에서 1로 바뀌어도 `prefix`의 이전 값은 −2다. 기록 사이에 일어난 대입은 자동으로 추적하지 않는다.

### 계약 요약

각 항목에는 `id`, `kind`, `line`, `column`, `static_status`, `evidence`, `status`, `checks`, `values`가 있다. 계약 ID는 중복될 수 없고 한 프로그램에 최대 4,096개까지 선언한다.

|필드|해석|
|---|---|
|`static_status`|정적으로 확인한 `proven` 또는 `unknown`. `unknown`만으로 실패를 뜻하지 않는다.|
|`evidence`|`runtime`은 실행 중 검사, `finite`는 주어진 유한 집합에서 수행한 검사다.|
|`status`·`checks`|`not_run`이면 검사 횟수는 0이다. `passed` 또는 `failed`이면 한 번 이상 검사했다. `checks`는 부호 없는 64비트 정수다.|
|`values`|실패를 설명하는 부호 있는 64비트 정수 배열. 최대 8개이며 값이 없으면 빈 배열이다.|

계약이 남아 있는 실행에서는 도달하지 않은 계약도 `not_run`으로 표시할 수 있다. 강제 종료로 항목 자체가 없는 경우와 구분한다. 실행 없이 정적 판정만 확인하려면 `ezc check FILE.ez --contracts`를 쓴다.

## 상태 복원과 비교 기준

[Studio 판독기](../studio/src/trace.rs)는 버전, 한도, 순번, 위치, 식별자, 이전 값과 계약 상태의 일관성을 검사한다. 유효한 미완료 기록은 남은 범위까지 재생한다. 이벤트를 0개 적용하면 상태가 비어 있고, `k`개 적용한 상태에는 `seq < k`인 각 기록 중 가장 최근 값이 들어간다. [재생 화면](../studio/src/playback.rs)은 키별 변경 순번을 찾아 앞뒤로 이동한다.

두 풀이를 비교할 때는 양쪽 `observe`에 대해 **이름, 키, 해당 이름·키의 출현 차례**가 같은 지점을 짝짓는다. 출현 차례는 1부터 센다. 소스 줄 번호나 중간 `track`의 개수가 달라도 비교할 수 있다. A의 관측 순서를 따라가며 값 차이, 한쪽에만 있는 관측, 공통 지점의 순서 변경을 표시한다. 한쪽이 일찍 끝나서 알 수 없는 뒷부분은 미확인으로 남긴다. 짝이 없는 행에서 반대쪽 상태는 마지막으로 알려진 위치를 유지한다.

두 기록이 모두 완전하고 한 쌍 이상을 비교했으며 차이가 없을 때만 관측 일치로 표시한다. 관측이 없거나 잘린 범위 때문에 결론을 낼 수 없으면 일치를 주장하지 않는다. 일치 판정은 표시한 지점과 해당 샘플에서만 유효하다.

**F9**와 `ezc replay --case DIR`는 저장한 반례의 원본·축소 입력을 현재 풀이로 다시 채점한다. 추적 화면에서 위치를 옮길 때는 프로그램을 실행하지 않는다. 반례를 추적하려면 **Cases → Use reduced as new sample**을 고르고 F10을 누르거나, CLI에서 `--input DIR/reduced.in`을 사용한다.

## 독립 계측과 내부 기록 형식

`ezc emit FILE.ez --trace`로 [진단용 C++](BACKENDS.md)을 만들면 별도 실행 파일에서도 같은 기록기를 사용할 수 있다. 아래 명령은 Bash에서 실행한다.

```sh
./build/ezc emit examples/m6/prefix.ez --trace -o build/instrumented.cpp
g++ -std=c++20 -O2 build/instrumented.cpp -o build/instrumented
./build/instrumented build/events.txt 10000 < examples/m6/rejoin.in
```

`argv[1]`은 기록 파일 경로, `argv[2]`는 이벤트 한도를 나타내는 10진 문자열이다. 프로그램 입력은 표준 입력으로 별도 전달한다. 기존 기록 파일은 열 때 비워진다. `ezc trace`는 임시 작업 폴더에서 `trace.log`와 한도를 전달하고, 실행 후 기록을 검증해 JSON으로 변환한 뒤 폴더를 정리한다. 직접 실행하면 줄 단위 기록만 남고 풀이의 표준 출력과 오류는 원래 스트림으로 나온다.

[기록기](../compiler/trace.hpp)는 `EZTRACE 1` 헤더로 시작해 ASCII 필드를 공백 하나로 구분하고 LF로 각 행을 끝낸다.

|행|의미|
|---|---|
|`T name line column key value`|한 키의 상태를 기록한다.|
|`O name line column key value`|이름을 붙인 관측값을 기록한다.|
|`L`|한도를 넘는 첫 시도에서 한 번 쓴다.|
|`C id kind line column static_status evidence status checks [values…]`|계약 하나의 요약이다. 마지막에 정수 0~8개를 붙인다.|
|`F` 또는 `X`|정상적으로 끝까지 도달했으면 `F`, 그 전에 `std::exit`로 종료했으면 `X`다.|

기록기는 이벤트마다 버퍼를 비우고 종료 처리기에서 계약 요약과 마지막 행을 쓴다. 강제 종료 시 마지막 행이 없을 수 있다. [드라이버](../compiler/jobs.hpp)는 필드 개수, 이름·숫자 범위, 행 순서와 한도를 검사하고 첫 오류나 끊긴 행 앞까지의 유효한 기록만 사용한다. 순번과 이전 값은 검증한 레코드에서 다시 계산한다. 자식의 텍스트를 JSON 조각으로 삽입하지 않는다. [회귀 검사](../tests/test_trace.py)는 잘림, 계약 실패, 강제 종료와 손상된 행을 포함한다.

`emit --trace`는 `--release`와 함께 쓸 수 없으며 `export`는 `--trace`를 받지 않는다. 제출할 때는 `ezc export FILE.ez --target cpp --release`를 사용한다. Release에서는 계약·추적문과 그 인자 평가 및 기록 코드가 제거된다.
