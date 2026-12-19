# ez Studio 사용법과 설계

현재 **Ctrl+Shift+A**는 양쪽 계획과 생성 코드를 확인하고 **Ctrl+Shift+K**는 같은 샘플의 참조와 선택 전략을 실제로 빌드·비교한다. [새 동선과 적용 범위](STUDIO.md)를 참조한다. 이전 화면 및 입력 시간 자료는 해당 개발판 기준선이다.

## 라이브러리와 실전 문제 탐색

`.ez` 편집기에서 **Library**를 누르면 현재 파일의 선언, 언어 문법, 설치 파일에 포함된 모듈과 풀이를 검색할 수 있다. **Ctrl+Space**는 커서 바로 앞의 영문 이름을 검색어로 쓴다. **↑ / ↓**로 선택하고 **Enter**를 누르면 이름을 완성한다. **Esc**로 닫는다.

- `dij`를 입력한 뒤 `dijkstra`를 선택하면 **Complete & import**가 이름을 완성하고 `import ez.graph`를 추가한다. 같은 가져오기 문이 이미 있으면 중복 추가하지 않는다. 모듈을 선택하면 전체 소스, 함수를 선택하면 서명과 정의를 볼 수 있다. 카탈로그에서 대응되는 함수에는 시간·공간과 등록된 검증 상태를 표시한다.
- `Vec`를 입력해 `Vector<T>`를 고르면 중첩 벡터 예제가 보인다. **Complete symbol**은 현재 이름만 바꾼다. **Copy source**로 예제 전체를 복사할 수 있다. `Map`, `Pair`, `Slice`, `i32`, `u128`, `f64`, `char`나 `sum`, `count`, `when`, `strategy`, `with`, `rollback`도 검색해 보자. [제네릭](GENERICS.md)과 [컨테이너](CONTAINERS.md)의 표기법을 확인할 수 있다.
- **Local**은 현재 파일의 함수와 타입 선언, 매개변수, 필드, 읽기와 대입 등에서 이름과 선언 행을 찾는다. 예를 들어 `node.co`에서 `cost`를 선택하면 `node.cost`가 된다. 이 [색인](../studio/src/completion.rs)은 창을 열 때 만들며 1,024바이트 이내의 행에서 앞쪽 약 1,024개 이름을 모은다. 같은 이름은 첫 선언만 보이고 다른 블록의 후보도 나올 수 있다. 유효 범위, 필드 소유 타입과 타입 인자 추론은 컴파일할 때 검사한다.

빈 ez 편집기에서 `10999`를 검색해 직접 구현, 라이브러리 또는 Fenwick 변형을 선택한다. **Load in empty editor**는 비어 있는 버퍼만 바꾼다. 기존 문서가 있으면 **Copy source**로 복사할 수 있다. 샘플과 정답을 입력하고 기존 F5, 비교, 내보내기를 사용한다. 예제를 선택하는 것만으로는 파일을 덮어쓰거나 실행하지 않는다. 온라인 제출 기능은 없다.

`studio/build.rs`는 `stdlib`와 `solutions/boj`의 순수 소스 목록을 정렬해 빌드에 넣는다. 컴파일러는 `compiler/stdlib.hpp`를 이용한다. 둘을 갱신하려면 먼저 `python tools/embed_stdlib.py`를 실행한 뒤 두 프로그램을 다시 빌드한다. 설치한 사용자는 이 개발 단계가 필요 없다.

[ez Studio](../studio/src/main.rs)는 한 폴더에서 ez와 C++20 풀이, 팀 헤더, 샘플과 반례를 관리한다. **Trace**에서 두 풀이를 비교하고 **Complexity**에서 비용과 코드 생성 전략을 확인한다. **Interactive**는 로컬 채점기와 대화하는 풀이를 검사한다. Rust와 eframe/egui로 만든 편집기가 [공통 CLI](EXECUTION.md)인 `ezc`에 빌드와 판정을 맡긴다. 폴더나 파일을 여는 것만으로 코드를 실행하지 않는다. 실행할 때는 신뢰하는 로컬 코드와 도구만 사용한다.

## 첫 실행

1. Windows에서 **Full Installer**로 설치한 뒤 시작 메뉴에서 **ez Studio**를 연다. **Full Portable**을 받았다면 전체 압축을 풀고 `ez-studio.exe`를 실행한다. 두 [Full 배포판](DISTRIBUTION.md)에는 C++20 도구가 들어 있어 설치 후 인터넷이나 추가 개발 환경이 필요 없다.
2. 파일이나 저장된 세션이 없는 첫 실행에는 **Practice** 폴더의 미저장 `main.ez` 탭에 [합계 예제](../templates/main.ez)가 열린다. **F5**를 누르면 **Samples**의 [기본 입력](../templates/sample.in)으로 정수 1부터 5까지 더한다. 아래 **Output**에서 `15`와 판정 `AC`를 확인한다. 코드를 고친 뒤 저장 전에도 **F5**를 쓸 수 있다.
3. **Ctrl+N** 또는 **+ New**를 누르고 **ez**, **C++20**, **Blank** 중 하나를 고른다. 작업 공간 기준 파일 이름을 입력하고 **Create**를 누른다. 소스 확장자에 맞는 [ez](../templates/main.ez)·[C++20](../templates/main.cpp) 합계 템플릿을 제공한다. **Blank**로 시작하거나 헤더를 만들면 빈 탭이 열린다. 기존 샘플 입력과 기대값은 유지한다. 비어 있는 미비교 샘플에만 기본 예제를 넣는다.
4. **Ctrl+P**로 로컬 폴더나 파일 경로를 입력하고 **Enter**를 누른다. 설치 중 `.ez` 연결을 선택했다면 탐색기에서도 파일을 열 수 있다. 명령줄에서는 `.\ez-studio.exe "C:\연습 문제\main.ez"`처럼 경로 하나를 전달한다. 파일을 지정하면 그 상위 폴더가 작업 공간이며 지정한 파일의 탭을 선택한다. 팀 헤더를 여러 하위 폴더에 두면 공통 상위 폴더를 연다.
5. 왼쪽 **Project Files**에서 파일을 열고 **Open Editors**에서 탭을 전환한다. 실행 가능한 소스는 `.ez`, `.cpp`, `.cc`, `.cxx`다. 헤더·입출력·텍스트 파일도 편집할 수 있다. 배포판의 [예제](../examples)를 수정하거나 내보낼 때에는 원하는 폴더를 쓰기 가능한 곳에 복사한다.

Windows의 기본 연습 폴더는 `%LOCALAPPDATA%\EZ Studio\Practice`다. 첫 예제와 새 파일 템플릿은 앱에 포함되어 있다. **Ctrl+S**를 누를 때까지 새 탭은 초안으로 유지되므로 읽기 전용 설치 폴더에도 파일을 쓸 필요가 없다.

## 도구 확인과 복구

**Tools → Check toolchain**은 작업 스레드에서 `ezc doctor --json`을 실행한다. 프로젝트의 코드를 사용하지 않고 작은 검사 프로그램으로 컴파일러 버전, C++20, `__int128`, 링크와 실행을 확인한다. 성공하면 **Toolchain ready**와 선택한 컴파일러의 경로·버전이 표시된다.

- 두 입력란을 비워 두면 Studio 옆의 `ezc.exe`가 [공통 탐색 규칙](TOOLCHAIN.md)에 따라 내장 LLVM-MinGW(`bundled`)를 선택한다. 내장 도구가 없는 Lite 환경에서는 시스템 도구(`system`)를 찾는다. 기본 설치에는 경로 설정이 필요 없다.
- 다른 도구를 사용하려면 **C++20**에 신뢰하는 컴파일러의 절대 경로를 입력한다. 이 값(`explicit`)이 내장 도구보다 우선한다. **ezc**를 직접 지정할 때도 절대 경로를 사용한다. Studio는 시스템 PATH를 바꾸지 않는다.
- **Restore automatic**은 두 경로를 비우고 자동 탐색을 다시 검사한다. Full 설치 파일이나 DLL이 손상되었다면 오류에 표시된 항목을 확인하고 설치 프로그램을 다시 실행한다. Portable은 전체 압축을 새 폴더에 푼다. `ez-studio.exe`만 따로 복사하면 빌드 도구를 찾을 수 없다.

0.8 이하의 설정에는 자동으로 찾은 `build/ezc.exe`와 사용자가 직접 선택한 같은 경로를 구별하는 정보가 없다. 업그레이드할 때 이 위치의 이전 설정과 기존 기본값 `g++`는 자동 탐색으로 되돌린다. 해당 경로를 계속 사용하려면 **Tools**에서 다시 선택한다. 0.9.0부터 명시적으로 입력한 경로는 별도로 저장한다.

## 키보드와 화면

|키|동작|
|---|---|
|Ctrl+P / Ctrl+N|폴더·파일 열기 / 작업 공간 기준 상대 경로로 새 탭 만들기|
|Ctrl+Space|현재 이름으로 완성 후보와 예제 검색|
|Ctrl+S / Ctrl+Tab / Ctrl+B|현재 파일 저장 / 다음 열린 탭 / 왼쪽 목록 표시 전환|
|Ctrl+Page Up / Ctrl+Page Down|이전·다음 코드 페이지. **Ln**에 행 번호를 넣고 **Go**로 이동할 수도 있다.|
|F5 / Shift+F5|선택한 샘플 실행 / 등록한 샘플 전체 실행|
|Ctrl+Shift+T|**Verify** 패널 열기|
|F6 / F7|선택 입력 검증 / 시드 기반 스트레스 검사 시작|
|F8|컴파일·계약·실행 오류에서 첫 위치를 읽어 현재 편집기의 해당 행으로 이동|
|Ctrl+Shift+R / F9|**Cases** 패널 열기 / 선택한 반례의 원본과 축소본 재생|
|F10 / F11|현재 ez 풀이와 선택한 비교 대상의 실행 기록 수집 / **Trace**에서 첫 차이로 이동|
|Space / ← / →|**Trace** 재생·일시 정지 / 이전 위치 / 다음 위치|
|Home / End|**Trace**의 현재 이동 모드에서 처음 / 끝으로 이동|
|Ctrl+Shift+P|**Complexity**에서 현재 ez 풀이와 선택한 샘플로 비용 측정|
|Ctrl+Shift+A|**Complexity**에서 참조 전략과 소스의 전략, 생성한 C++20을 나란히 열기|
|Ctrl+Shift+I|**Interactive**에서 현재 풀이와 설정으로 로컬 채점 시작|
|Ctrl+Shift+L|**Interactive**에서 마지막 대화 기록과 현재 풀이로 재생|
|Ctrl+Shift+E|현재 풀이에서 Release C++20 제출본 생성|
|Ctrl+Shift+B|현재 풀이를 Release 실행 파일로 내보내기|
|Esc|열린 대화상자가 있으면 닫고, 없으면 실행 중인 작업을 취소|

가운데 [편집기](../studio/src/editor.rs)는 UTF-8 텍스트를 160행 단위로 표시한다. 긴 파일은 **Prev**·**Next**로도 이동한다. 선택과 편집은 현재 페이지 기준이다. F8은 C++ 컴파일러의 모든 경로·행·열을 해석하거나 헤더 탭으로 자동 이동하지 않는다.

**Output**은 표준 오류 앞 64 KiB에서 `ez:행:열` 또는 `ez runtime error at line 행`을 찾는다. 위치 옆에 **Overflow**, **Index or range**, **Contract failed** 등이 표시되면 눌러 이동할 수 있다. 진단 문구에 따라 분류하므로 일반 산술 오류만 보이면 **Debug**로 다시 실행하고 원문과 입력을 함께 확인한다. 이는 컴파일러와 실행기의 실제 진단을 표시하는 기능이다. 실행하지 않은 경로의 오버플로까지 미리 판정할 수는 없다.

## 샘플 실행과 결과 읽기

**Samples → + Add**로 입력을 추가한다. **Compare expected output**을 끄면 정상 종료 시 OK다. 켜면 빈 기대 출력도 비교 대상이다. 기본 비교는 ASCII 공백으로 구분한 모든 토큰을 대조한다. **Exact bytes**는 줄바꿈까지 비교하며 다른 샘플과 검증 작업도 이 설정을 공유한다. 상단 **Debug**로 프로필을 바꾸고 **Tools**에서 선택적 IR 최적화를 켤 수 있다.

**Shift+F5**는 한 작업 공간 복사본에서 샘플 순서대로 `ezc run`을 각각 호출한다. 따라서 빌드가 여러 번 일어날 수 있다. 실패가 있으면 첫 실패를 전체 판정으로 표시하고 개별 출력과 오류를 모은다. 모두 성공했을 때 전부 비교했으면 AC, 비교하지 않은 샘플이 하나라도 있으면 OK다. 취소한 묶음의 부분 결과는 폐기한다.

하단 **Output**에서 판정과 표준 출력·오류를 확인한다. **JSON**에는 엔진 응답 또는 샘플별 응답을 모은 보고서가 있다. **History**는 현재 세션의 최근 작업 요약을 보여 준다. 출력과 오류의 화면 미리보기는 각각 16,000자, 별도 내용 패널은 32,000자까지다. 잘린 미리보기가 판정이나 제출본의 길이를 바꾸지는 않는다.

## 반례를 찾고 수정 확인하기

저장소의 [examples](../examples) 폴더를 작업 공간으로 열면 다음 절차로 두 언어의 풀이를 비교할 수 있다.

1. [stress_demo/buggy.ez](../examples/stress_demo/buggy.ez)를 선택한다. **Samples**에 첫 줄 `3`, 둘째 줄 `-7 -11 -1`을 입력한다. **Verify**에서 **Oracle**을 `stress_demo/oracle.cpp`, **Schema**를 `stress_demo/arrays.ez`, **Shrink**를 `array`로 설정한다. **Checker**는 비워 둔다.
2. **F6**을 누른다. 후보는 빈 부분 배열을 허용해 0을 출력하고 [정답기](../examples/stress_demo/oracle.cpp)는 −1을 출력하므로 WA가 예상된다. **Cases**에서 원본·축소 입력, 실패 속성과 축소 이력을 확인한다. **Use reduced as new sample**은 축소 입력을 새 샘플로 추가하며 기대값 비교는 기본적으로 꺼져 있다.
3. [kadane.ez](../examples/kadane.ez)로 바꿔 같은 반례를 선택하고 **F9**를 누른다. 현재 풀이와 현재 판정 설정으로 두 입력을 다시 검사한다. 저장된 명령이나 과거 실행 파일은 실행하지 않는다.
4. **F7**로 추가 입력을 생성한다. 새 프로젝트의 Studio 기본값은 **Seed** 32, **Trials** 100, **Shrink** Off, **Budget** 100이다. **Boundary cases**로 경계 입력을 섞을 수 있다. 활성 풀이에 `problem:`이 없으면 외부 `.ez` 명세가 필요하다. 예제의 배열 명세와 [구조별 축소 조건](SHRINKING.md)을 참고한다.

**Oracle**, **Checker**, **Schema**에는 작업 공간 기준 상대 경로를 쓴다. 정답기와 판정기는 ez 또는 C++ 소스다. F6에서는 정답기가 있으면 샘플 기대값보다 우선하며, 정답기가 없으면 선택한 기대값이나 독립 판정기를 쓸 수 있다. F7에는 정답기 또는 사용자 판정기가 필요하다. F9에서는 반례를 저장할 때와 같은 판정 방식을 선택한다. 사용자 판정기를 쓸 때는 **Exact bytes**를 끈다. **ms**와 **MiB**는 0이면 [기본 한도](EXECUTION.md)를 사용한다.

## Trace로 첫 차이 찾기

두 풀이가 같은 답을 출력해도 중간 계산은 다를 수 있다. [examples/m6](../examples/m6)를 작업 공간으로 열고 다음 순서로 확인한다.

1. [prefix.ez](../examples/m6/prefix.ez)를 열어 **A**로 둔다. **Samples**에 [rejoin.in](../examples/m6/rejoin.in)의 첫 줄 `3`, 둘째 줄 `-2 3 -4`를 입력한다.
2. 상단 **Trace**를 열고 **B**에서 [buggy.ez](../examples/m6/buggy.ez)를 고른다. 방금 만든 **Sample**을 선택해 **Capture** 또는 **F10**을 누른다. 두 풀이 모두 미저장 편집을 포함한 한 작업 공간 사본에서 같은 입력으로 차례로 실행된다.
3. **F11**을 누르면 첫 관측점 `prefix[0]`에서 A는 −2, B는 0을 기록한 것을 볼 수 있다. B가 최대 부분합의 초깃값을 0으로 둔 탓이다. **Rejoin**을 누르면 `prefix[1]`에서 둘 다 3을 기록한다. 최종 출력도 둘 다 3이다. **Rejoin**은 첫 차이 뒤에 순서와 값이 다시 일치한 첫 관측점을 가리킨다. 그 뒤의 모든 상태가 일치한다는 뜻은 아니다.
4. **State**에서 A의 `dp`와 B의 `totals`를 따로 살핀다. **Events**의 행을 누르면 해당 실행만 그 이벤트 직후로 이동한다. **Aligned**를 누르면 다시 관측점 단위로 함께 이동한다. **Editor**를 누르면 코드를 편집할 수 있다.

**B → Single run**으로 현재 풀이만 실행할 수도 있다. 수정 전 결과를 남기려면 **Pin A**를 누른 다음 **Editor**에서 편집하고 같은 입력으로 **F10**을 누른다. 새 실행이 A, 고정한 과거 실행이 B다. 입력 문자열이 달라지면 원래 샘플로 돌아가거나 **Unpin**으로 고정을 해제해야 한다. 고정 기록은 메모리에만 두며 프로젝트 전환이나 종료 때 사라진다.

### 관측점과 상태 읽기

- `track dp, i, ending`은 이름과 키가 같은 셀에 값을 기록한다. `observe prefix, i, best`는 비교할 지점에 이름과 키를 붙인다. **State**는 추적한 셀과 관측 이름별 최신 값을 보여 준다. 소스의 모든 변수를 자동 수집하지는 않는다.
- **Aligned**는 두 실행의 `observe`를 이름·키·해당 조합의 등장 순번으로 맞춘다. **First difference**는 값의 차이, 공통 관측점의 순서 변경, 확정된 누락 중 처음을 찾는다. **First value change**와 **First unmatched**로 값 차이나 누락만 따로 찾을 수 있다. 대응점이 없는 쪽은 직전 상태를 유지한다.
- **A events**와 **B events**는 선택한 실행만 이동한다. 0은 첫 이벤트 전이다. 슬라이더나 숫자 입력으로 원하는 위치로 이동할 수 있다. **Play**는 약 0.4초 간격으로 진행한다. 숫자 입력 등에 키보드 초점이 있을 때는 재생·이동 단축키를 쓰지 않는다.
- **Contracts**는 실행 전체의 계약별 위치, 정적 판단(`proven`, `unknown`), 근거(`runtime`, `finite`), 검사 횟수와 결과(`passed`, `failed`, `not_run`), 기록한 값을 표시한다. 재생 위치를 바꿔도 이 요약은 유지된다. 실행 중 검사를 통과했다는 사실만으로 모든 입력에 대한 증명을 얻을 수는 없다.

### 자동 복원 추적

빈 탭에서 **Library**의 **State restoration & rollback** [예제](../examples/m11/search.ez)를 열고 **Single run**으로 **F10**을 누른다. **Events**에서 첫 5개는 재귀 호출 중 `visited[i]`에 1을 넣는 기록이다. 다음 5개는 `return`으로 빠져나오며 0으로 되돌리는 기록이다. 마지막 네 기록에서 중첩 `with rollback(d)`의 깊이는 1, 2, 1, 0으로 변한다. `restore_번호`는 임시 값과 복원을, `checkpoint_번호`는 DSU 체크포인트의 깊이를 기록하는 컴파일러 이름이다. 번호는 컴파일 중 부여되며 편집 후 달라질 수 있다. 직접 `track`을 작성할 때는 이 이름을 피한다.

### 기록 한도와 판정

**Limit**은 실행별 `track`과 `observe`의 합계 한도다. 기본값은 10,000, 허용 범위는 0~100,000이다. 0이면 계약 근거만 살펴볼 수 있다. 한도를 넘기면 **Truncated**, 그 외 사유로 기록이 끝까지 남지 않으면 **Incomplete**를 표시한다. 상대 실행이 중간에 끊겨 대조하지 못한 뒷부분은 **Unconfirmed**로 표시한다. 완전한 두 기록에서 적어도 한 관측점을 비교하고 차이가 없을 때만 **Observations match**로 표시한다.

**F10**은 `ezc trace`를 사용한다. 대상은 `.ez`이며 상단 프로필 선택과 무관하게 계약을 검사한다. 시간·메모리 한도와 선택적 IR 최적화 설정은 적용한다. **OK**는 실행 성공을 뜻한다. 기대 출력과의 비교는 **F5**, 정답기나 판정기 검증은 **F6**에서 한다. 계약 실패로 **RE**가 나와도 기록이 있으면 실패 지점까지 살필 수 있다. **Output → JSON**에는 실행과 비교의 요약이 표시된다. **Cases → F9**는 저장한 반례 입력으로 판정을 다시 수행한다.

[재생기](../studio/src/playback.rs)는 실행마다 현재 상태 하나를 보관한다. 256개 이하의 이벤트를 이동할 때는 변경된 항목만 적용하거나 되돌린다. 더 멀리 이동할 때는 [이벤트별 변경 이력](../studio/src/trace.rs)을 조회해 상태를 복원한다. [화면](../studio/src/timeline.rs)은 긴 목록에서 보이는 행만 문자열로 만든다.

## Complexity Explorer로 상계와 실측값 비교하기

1. [examples/m7](../examples/m7)을 작업 공간으로 열고 [cost.ez](../examples/m7/cost.ez)를 선택한다. **Samples**에 [cost.in](../examples/m7/cost.in)의 내용을 넣는다.
2. 상단 **Complexity**에서 **Static only**를 누른다. `ezc profile --static`은 풀이를 실행하지 않고 **Static upper**에 정적 상계를 표시한다. 이 예제에서 `n`은 최대 4이므로 `iterations`는 최대 4회, `array_cells`는 최대 8칸이다. **Actual**에는 **Not measured**가 표시된다.
3. 해당 **Sample**을 선택하고 **Measure sample** 또는 **Ctrl+Shift+P**를 누른다. 입력 배열은 3행 2열이므로 6칸을 할당한다. 둘째 행의 첫 값이 −1이라 `break`가 실행되어 반복문에 진입한 횟수는 2회다. **Share of upper**에 각각 상계의 75%, 50%가 나타난다. 두 측정값은 이 입력 한 건에 해당한다.

[비용 분석](../compiler/cost.hpp)은 정상 실행을 가정해 Release IR의 논리 연산을 센다. **Assumptions**에서 적용한 제약과 분석 근거를 확인한다. 상계를 구하지 못한 항목은 `unknown`이다. 예를 들어 제약을 모르는 반복 횟수나 외부 함수의 비용이 여기에 해당할 수 있다. 상계가 0인 행은 **Show … zero bounds**를 켜면 펼쳐진다. 상계가 없거나 0일 때, 또는 실측값이 없을 때는 비율을 비워 둔다. 이 표의 수치로 CPU 명령 수, 실행 시간이나 점근 복잡도를 단정할 수 없다.

정적 분석과 샘플 측정은 모두 `.ez`에만 지원한다. **Tools**의 IR 최적화 설정은 두 작업에 함께 적용한다. 상단 **Debug**와 샘플의 기대 출력은 비용 분석에 쓰지 않는다. 측정과 아래 대화형 실행의 시간·메모리 설정은 **Editor → Verify**에서 조절한다.

### DP 전략 확인

[lis.ez](../examples/m8/lis.ez)를 열고 **Complexity → Static only**를 누른다. **DP strategy**에서 선언 이름 `d`, 소스 행, 요청한 전략(**Requested**)과 실제 선택한 전략(**Selected**), 판단 근거를 볼 수 있다. 이 예제는 엄격히 증가하는 부분 수열의 길이를 구하며 `tails`를 사용한다. [입력](../examples/m8/lis.in)으로 **Measure sample**을 실행하면 해당 전략의 실측값도 함께 확인할 수 있다. 적용 근거가 부족하면 컴파일러가 기준 전개인 `reference`를 선택할 수 있으므로 선언의 요청과 실제 선택을 함께 살핀다. DP 선언이 없는 풀이에서는 이 카드가 생략된다.

### 참조 루프와 선택한 전략 비교

아래 코드는 각 위치 앞에 있는 바이트 `P`의 개수를 출력한다. **Library**에서 `strategy`를 검색해 복사할 수 있다.

```ez
read s: string
for i in 0..<len(s) strategy auto:
    n = count(j in 0..<i where byte(s,j)==80)
    print n
```

1. **Ctrl+Shift+A** 또는 **Complexity → Explain & compare**를 누른다. [비교 화면](../studio/src/strategy.rs)의 왼쪽 **Reference**는 매번 앞부분을 다시 세어 시간 상계가 `O(N^2)`이다. 오른쪽 **Source strategy**는 이전 결과를 이어 쓰는 `prefix`를 선택해 `O(N)`이 된다. `N`은 입력 바이트 수이며 양쪽의 추가 공간 `O(1)`에는 입력 저장 공간과 출력이 포함되지 않는다. 이 최적화는 반복문 본문에서 항상 실행되는 대입문을 대상으로 한다. 집계를 `print` 안에 바로 쓰면 같은 전략이 적용되지 않을 수 있다.
2. 집계·DP 선택과 근거는 양쪽에서 각각 처음 24개까지 표시한다. **L행**을 누르면 ez 원본으로 돌아간다. **UNKNOWN**은 정적 분석이 해당 상계를 확인하지 못했다는 뜻이다. 측정값은 별도로 **Measure sample**에서 확인한다.
3. **Generated C++20**은 같은 행 번호로 코드를 맞춰 차이가 나는 행에 색을 넣는다. **First changed line**으로 첫 차이를 찾고 커서를 올려 긴 행의 일부를 읽거나 **Copy reference**, **Copy selected**로 한쪽 전체를 복사한다. 한 파일당 최대 32 MiB, 100만 행을 읽는다. 코드가 달라진 사실만으로 속도 향상이나 동치가 증명되지는 않는다.

이 작업은 미저장 내용을 포함하는 같은 사본에서 `ezc explain FILE --json`과 `ezc emit FILE --release`를 두 번씩 호출한다. 왼쪽에는 `--strategy reference`를 추가해 접두 집계 변환과 반복문 융합을 끈다. 오른쪽은 소스의 전략을 따른다. **Tools**의 `--opt` 설정은 양쪽에 똑같이 적용한다. 혼합 C++ 소스는 지정한 컴파일러로 검사할 수 있으며 풀이 자체는 실행하지 않는다. **Esc**로 취소하거나 대기 중 편집하면 완료되지 않은 비교 결과는 버린다.

## Interactive로 로컬 채점기와 대화하기

[Interactive 화면](../studio/src/explorer.rs)은 활성 탭의 `.ez`, `.cpp`, `.cc`, `.cxx` 풀이를 지원한다. **Run judge** 또는 **Ctrl+Shift+I**를 누르면 풀이와 로컬 채점기를 실행한다. 입력은 채점기와 주고받는 메시지로 정해진다. **Samples**의 입력과 기대 출력은 사용하지 않는다.

|프로토콜과 예제|설정과 확인 방법|
|---|---|
|**CF 1167B** · [lost.cpp](../examples/m7/lost.cpp) 또는 [lost.ez](../examples/m7/lost.ez)|**Hidden**에 `4,8,15,16,23,42`를 넣고 실행한다. 첫 질의 `? 1 2`에 대한 응답은 `32`다. 최대 네 번 질의한 뒤 여섯 수의 순열을 답한다.|
|**ICPC Sphinx** · [sphinx.cpp](../examples/m7/sphinx.cpp)|**Hidden**에 `1,2,3`을 넣고 실행한다. 반드시 다섯 번 질의한 뒤 세 값을 답한다. **Override one reply**를 켜고 **Turn** 2, **Reply** 7을 지정하면 두 번째 실제 답 2를 7로 바꿔 보낼 수 있다.|

- **Hidden**을 비우면 **Seed**로 숨은 값을 생성한다. 새 작업 공간의 기본 시드는 32다. 직접 지정할 때는 공백 없이 쉼표로 구분한다. CF 1167B는 정해진 여섯 값의 순열, Sphinx는 음이 아닌 정수 세 개를 받는다. Sphinx에서 응답을 바꿀 수 있는 회차는 1~5, 값은 0~100,000이다. 실제 답과 같은 값을 거짓 응답으로 지정하면 `JUDGE_ERROR`가 발생한다.
- **Delay (ms)**는 채점기 응답을 지연시키는 시간으로 기본 0, 범위 0~60,000이다. **Idle (ms)**는 통신이 멈췄을 때의 제한으로 기본 1,000, 범위 1~60,000이다. 응답 지연을 크게 설정하면 `IDLE` 또는 전체 시간 제한에 걸릴 수 있다. C++ 풀이에서는 한 줄씩 메시지를 보내고 출력 버퍼를 비운 후 응답을 읽는다.
- 실행이 끝나면 판정, 종료 이유, 질의 수와 한도, 메시지 수를 확인한다. **Transcript**에는 회차, 보낸 쪽, 줄바꿈이 표시된 메시지, 바이트 수, 시각과 전달 소요 시간(µs)이 나온다. 전달이 확인되지 않은 메시지에는 전달 시간 대신 대시가 표시된다. **Judge state, limits and process exits**를 펼치면 숨은 값과 적용된 한도, 각 프로세스의 종료 코드와 자원 사용량을 볼 수 있다.
- `AC`와 `WA`는 로컬 프로토콜과 해당 숨은 상태에 대한 판정이다. `PROTOCOL_ERROR`는 대화 규칙 위반, `JUDGE_ERROR`는 채점기 쪽 오류, `INCOMPLETE`는 불완전한 기록이나 전달을 나타낸다. **Truncated**로 표시된 기록은 뒷부분을 확인할 수 없다. 한 번의 실행으로 다른 숨은 상태나 온라인 저지의 결과까지 확인할 수는 없다.

### 현재 코드로 마지막 대화 재생하기

**Run judge**로 [lost.cpp](../examples/m7/lost.cpp)를 실행하고 **Recorded** 옆에 표시된 파일과 프로토콜을 확인한다. **Editor**에서 첫 질의가 `? 2 2`가 되도록 수정하고 저장 전 **Ctrl+Shift+L** 또는 **Interactive → Replay last**를 누른다. 현재 코드를 새로 빌드해 대화 기록과 대조한다. 첫 질의에서 `MISMATCH`가 나면 **First difference**에서 회차와 **Expected**, **Actual**을 나란히 확인한다. 다른 질의 순서를 쓰는 올바른 풀이도 기존 기록과 다를 수 있으므로 새 전략의 판정은 **Run judge**로 확인한다.

재생은 기록에 담긴 프로토콜과 메시지를 사용한다. 공백과 줄바꿈을 포함해 풀이가 보낸 각 줄의 바이트를 비교한다. 잘리거나 중단된 기록은 재생 전에 `INCOMPLETE`로 거부될 수 있다. 화면에서 새로 고른 프로토콜, 시드, 숨은 값, 응답 변경과 지연 설정은 다음 **Run judge**에 적용된다. 현재의 **Idle**과 자원 한도는 재생에도 적용된다. **Replay last**는 대화 기록을 교체하지 않는다. **F9**는 저장한 반례 입력으로 다시 채점하고 **Trace**는 이미 수집한 상태를 탐색한다.

Studio는 작업 중 임시 폴더에서 기록 파일을 주고받고 현재 프로젝트의 마지막 대화 기록 한 개만 메모리에 보관한다. 최대 크기는 4 MiB다. 취소했거나 실행 도중 소스·설정이 바뀐 작업은 기록을 교체하지 않는다. 프로젝트 전환이나 종료 시 기록이 사라지며, **Hidden**을 비롯한 채점 설정은 세션에 저장된다. 기록을 파일로 보관하거나 외부 파일에서 재생하려면 CLI의 `ezc interact`에 각각 `--record`와 `--replay`를 사용한다. **Output → JSON**의 화면 보고서와 재생 파일은 형식이 다르다.

## 저장, 복구와 안전한 종료

- `*`는 미저장, `!`는 외부 변경 충돌이다. 저장은 현재 탭의 원본만 교체한다. 임시 파일을 만든 뒤 교체 직전에도 원본 내용을 대조한다. 새 파일은 기존 경로를 덮어쓰지 않도록 같은 폴더의 임시 파일에서 하드 링크를 만든다. 파일시스템이 이를 지원해야 한다. 다른 편집기의 동시 쓰기를 잠그지는 않는다.
- 충돌한 탭이 있으면 작업을 시작하지 않는다. 두 버전이 모두 필요하면 편집 내용을 새 탭에 복사해 다른 이름으로 저장한 다음 **Reload**로 디스크 버전을 연다. **Discard edits**는 해당 탭의 편집 내용을 버린다.
- **Ctrl+S**, 프로젝트 전환, 정상 종료 때 열린 탭·선택·미저장 초안·샘플·도구와 판정 설정을 사용자 데이터에 저장한다. 폴더를 다시 열면 해당 폴더의 기록을 복원한다. 마지막 세션과 폴더별 보관본을 별도로 둔다. 매 입력마다 디스크에 기록하지 않으므로 비정상 종료 직전 편집은 남지 않을 수 있다.
- 복구 파일은 Windows에서 기본적으로 `%LOCALAPPDATA%\EZ Studio\session.json`, Linux에서 `$XDG_STATE_HOME/ez-studio/session.json` 또는 `~/.local/state/ez-studio/session.json`이다. `EZ_STUDIO_STATE`로 프로젝트 밖의 파일 경로를 지정할 수 있다. 같은 폴더에 루트별 보관본도 생긴다. 소스와 설정이 들어 있으므로 공유 전에 확인한다.
- 실행 중에는 작업이 끝나거나 **Stop**으로 취소한 뒤 프로젝트를 전환한다. 창을 닫으면 작업 취소와 정리를 기다리고 복구 상태를 저장한다. 실패하면 창을 유지한다. **Exit anyway**를 선택하면 최신 초안을 복구하지 못할 수 있다.

## 실행용 복사본과 제출

[작업 공간](../studio/src/workspace.rs)은 한 루트의 일반 파일을 상대 경로 그대로 임시 폴더에 복사하고 열린 파일에는 미저장 내용을 적용한다. 팀 헤더도 포함한다. 링크와 이름이 점으로 시작하는 항목, `build`, `target` 등은 제외한다. 따라서 `.git`, `.ez-cases`, `.ez-export`는 복사하지 않는다. 프로젝트 전체의 파일 수와 크기가 준비 시간에 영향을 준다. 반례는 원래 작업 공간의 `.ez-cases`에 남는다.

[작업 스레드](../studio/src/client.rs)가 복사와 빌드·실행을 담당한다. 편집하거나 설정을 바꾸면 기존 결과를 지운다. 디스크 변경도 백그라운드에서 검사한다. 작업 전후의 파일 내용이나 요청 버전이 달라지면 늦은 응답을 폐기한다. 파일 감지는 주기적으로 이뤄지므로 외부 편집 직후에는 변경 감지와 재생성을 확인한다.

**C++ → Generate**는 Debug 선택과 무관하게 `ezc export --target cpp --release`를 요청한다. ez 샘플 실행에서도 해당 프로필의 C++을 미리 볼 수 있다. 독립 C++은 명시적으로 내보내야 로컬 헤더를 펼친다. 작업이 끝나고 현재 Release 결과가 있으면 **Copy C++** 또는 **Save .cpp**를 쓴다. 저장 위치는 `.ez-export/submission.cpp`이며 기존 파일이 있으면 번호를 붙인다. 제출본 생성만으로 정답이나 온라인 제출이 확인되지는 않는다. [단일 파일 규칙](CPP_INTEGRATION.md)을 따른다.

**C++ → Build executable** 또는 **Ctrl+Shift+B**로 현재 ez 또는 C++ 풀이의 Release 실행 파일을 만든다. 입력을 넣거나 자동 실행하지 않는다. 작업 도중 취소되거나 원본·설정이 바뀌면 결과를 폐기한다. Windows에서는 작업 공간의 `.ez-export/solution.exe`에 저장하고 기존 파일이 있으면 번호를 붙인다. **Copy path**로 위치를 복사할 수 있다. Studio가 내보낼 수 있는 실행 파일은 최대 128 MiB다. 내장 도구는 정적 링크를 요청하며 사용자 지정 컴파일러와 추가 외부 라이브러리를 쓰면 별도 DLL이 필요할 수 있다.

## 검증과 다음 단계

Windows에서 저장소 루트에 `build/ezc.exe`를 준비하고 잠금 파일에 맞는 Rust 의존성을 미리 받아 두면 다음 방식으로 화면 없는 검사를 실행할 수 있다.

```powershell
cargo check --workspace --locked --offline
cargo test --workspace --locked --offline
$env:EZ_M5_EZC = (Resolve-Path 'build/ezc.exe').Path
cargo test --workspace --locked --offline -- --ignored native_starters_doctor_and_executable
cargo test --workspace --locked --offline -- --ignored native_engine_sample_and_export
cargo test --workspace --locked --offline -- --ignored native_trace_prefix_replay_and_rejoin
cargo test --workspace --locked --offline -- --ignored native_profile_and_interaction_replay
cargo test --workspace --locked --offline -- --ignored native_strategy_comparison
cargo test --workspace --locked --offline native_language_examples -- --ignored --test-threads=1 --nocapture
```

[Windows GUI 검사](../benchmarks/m5_gui.ps1)는 `.\benchmarks\m5_gui.ps1 -Ezc build\ezc.exe -Offline`으로 실행한다. **Full** 배포판의 `ezc.exe`를 지정할 때 `-CleanPath`를 더하면 검사 앱 빌드가 끝난 뒤 PATH에 Windows 시스템 폴더만 남기고 내장 도구 선택을 확인한다. 검사가 끝나면 이전 PATH를 복구한다. `-TargetDir`에는 GUI 검사용 별도 Cargo 출력 폴더를 지정할 수 있다. 각 실행은 새 임시 폴더와 세션을 쓴다.

첫 실행 검사는 기본 ez의 F5, 새 C++20 템플릿, 실행 파일을 별도 폴더로 복사한 뒤 합계 재확인, 도구 진단, DP 전략을 다룬다. 첫 실행 화면과 DP 전략은 `first-run.png`, `dp-strategy.png`에 남는다. 기존 회귀 검사의 `comparison.png`, `complexity.png`, `interactive.png`에서 각각 첫 관측 차이, 샘플 비용, 대화 기록을 확인한다. 실행 단계는 각 폴더의 `steps.log`, 재시작 결과는 `restart.log`에 기록된다. 검사 기능을 켜고 별도로 빌드한 Studio와 지정한 `ezc`의 연동을 확인하는 절차다. 개발 도구 설치 이력이 없는 Windows 검증과 실제 배포본 설치 검증은 별도로 수행한다.

첫 실행 검사는 이어서 **Ctrl+Shift+A**, 복원 이벤트 26개와 **Ctrl+Space → Enter**를 확인한다. 각 화면은 `strategy-comparison.png`, `restoration.png`, `completion.png`에 남는다. 실제 창에서는 한글·공백 경로, 두 언어의 키보드 편집과 실행, 반례 축소와 재시작, 빌드 중 변경·취소, 도구 누락과 쓰기 실패를 별도로 점검한다. `EZ_STUDIO_TIMINGS`에 새 CSV 경로를 주면 편집 입력에서 다음 프레임 진입까지의 시간과 작업 중 여부를 기록한다. 물리 키 입력부터 모니터에 픽셀이 나타날 때까지의 전체 지연과 구분한다. 측정 조건과 결과는 [검사 기록](TEST_REPORT.md), 통과 기준은 [로드맵](ROADMAP.md)을 따른다.

- 기본 빌드와 판정에는 [C++ JIT](CPP_INTEGRATION.md)가 필요 없다.
- 프런트엔드의 범위·심벌 정보에 기반한 코드 완성, 팀노트 색인과 생성 C++에서 ez 원본으로의 정밀한 위치 매핑은 후속 작업이다.
