# ez2cpp와 C++ 개발 환경

## 정적 함수와 내보내기

사용자 정의 트레이트의 구현 및 사용자 복원에는 구체적인 ez 함수를 사용한다.
`ezc export examples/functions/commands.ez --target cpp`로 얻은 파일의 같은 타입을 가진
선택지도 std::variant의 인덱스로 구별된다. 생성 코드의 내부 타입과 함수명은 공개 ABI로
보장하지 않는다. 기존 extern cpp 및 혼합 프로젝트의 선언 경계와 개별 헤더 사용 규칙을 유지한다.

[전략 비교](EXECUTION_PLAN.md)는 동일 ez 소스에서 두 C++20 파일을 따로 빌드하고 제한된 자식 프로세스로 실행한다. 혼합 프로젝트에서는 외부 구현과 파일 I/O의 결정성을 호출자가 확인해야 한다. 외부 라이브러리를 신뢰할 수 있는 환경에서 사용한다. 이 비교에는 JIT가 관여하지 않는다.

## 실행 경로와 상태

**CLI와 ez Studio는 ez와 독립 C++ 소스를 같은 실행기로 처리한다.** ez2cpp는 ez 프로그램을 C++20 소스 한 파일로 변환한다. 기존 C++ 소스는 이 변환을 건너뛴다. 두 경로 모두 네이티브 컴파일러로 빌드하고 별도 프로세스에서 실행한다. 현재 채점에 LLVM JIT나 IDE를 설치할 필요는 없다.

|경로|처리|단계|
|---|---|---|
|ez AOT|`.ez` → ez2cpp → 단일 C++20 파일 → GCC/Clang 계열 → 실행 파일|CLI와 Studio에서 실행·검증·스트레스·재생·제출본 생성|
|독립 C++ AOT|`.cpp`, `.cc`, `.cxx` → 같은 네이티브 도구 체인|직접 빌드와 로컬 헤더 지원. Studio의 명시적 Export에서 제출본 생성|
|ez와 C++ 혼합|명시한 래퍼·로컬 헤더·블록을 한 번역 단위에 조립|ez2cpp와 Studio 작업 공간에서 지원|
|C++ JIT|Clang-Repl 기반 별도 프로세스에서 증분 실행|M9 설계 결정, 연동·동작 미검증|

기존 [Python 교차 비교](../tests/test_cpp_oracle.py)도 독립 회귀 경로로 유지한다. 빌드와 판정 규약은 [실행 명세](EXECUTION.md), 실제 검증 범위는 [검사 기록](TEST_REPORT.md)을 따른다.

## Windows에서 Studio와 도구 준비

배포 폴더에는 `ez-studio.exe`와 정적 링크한 `ezc.exe`를 함께 둔다. 이 구성으로 ez 컴파일러를 시작할 수 있다. 풀이를 네이티브 실행 파일로 만들려면 별도의 C++20 도구 체인과 그 런타임이 필요하다. ez2cpp 출력은 `__int128`과 정수 오버플로 내장 함수를 사용하므로 지원하는 GCC 또는 Clang 계열을 준비한다.

|[Tools](IDE_DESIGN.md) 항목|기본 탐색과 지정 방법|
|---|---|
|**ezc**|Studio 실행 파일과 같은 폴더의 `ezc.exe`, 시작 작업 폴더의 `build/ezc.exe`, 실행 파일 이름 `ezc.exe` 순으로 선택한다. 저장한 도구 경로가 있으면 해당 설정을 사용한다.|
|**C++20**|기본값 `g++`일 때만 Windows의 `PATH`에 있는 절대 경로에서 `g++.exe`를 순서대로 찾는다. 그다음 `C:\msys64\mingw64\bin\g++.exe`, `C:\msys64\ucrt64\bin\g++.exe`를 확인한다. 다른 설치를 쓰려면 해당 컴파일러의 실행 파일을 지정한다.|

[Rust 어댑터](../studio/src/runner.rs)는 Windows에서 컴파일러의 절대 경로를 선택하면 그 폴더를 해당 작업과 자식 프로세스의 `PATH` 맨 앞에 둔다. 시스템 설정을 바꾸지 않는다. CLI를 직접 실행할 때는 사용하는 컴파일러와 런타임을 셸의 `PATH`에 준비한다. `--cxx`와 GUI의 도구 칸에는 옵션을 붙이지 않고 실행 파일 이름이나 경로 하나만 넣는다.

## 단일 파일의 검증 기준

`ezc emit examples/prefix.ez --release -o submission.cpp`를 실행한다. 파일 하나만 다른 빈 디렉터리로 옮겨 `g++ -std=c++20 -O2 submission.cpp -o solution`으로 빌드한다. C++ 표준 헤더와 문서화한 `__int128`과 정수 오버플로 내장 함수 확장만 허용한다. 입력·배열 생성 등의 필수 검사는 남기되 사용하지 않는 연산·디버그 단언·추적·생성기·IDE·GPT 의존성을 넣지 않는다. 결과는 같은 소스·프로필에서 경로와 무관하게 재현되어야 한다. [명세](SPEC.md)의 출력 경로 보호를 우선한다.

생성 전 원본 위치와 타입을 검사하고, 프로필에서 실제로 참조하는 도우미 함수와 그 의존성을 결정적 순서로 출력한다. [내보내기 회귀](../tests/test_export.py)와 [교차 비교](../tests/test_cpp_oracle.py)는 서로 다른 질문을 확인한다. 전자는 산출물의 재현성과 독립성을, 후자는 풀이의 결과와 반례 재생을 확인한다. 상세 경계는 [아키텍처](ARCHITECTURE.md)에 둔다.

## 공통 빌드와 실행

[빌드 계층](../compiler/jobs.hpp)은 소스를 읽어 임시 작업 폴더에 번역 단위를 만들고 컴파일러에 인자 배열로 전달한다. `--cxx`에는 실행 파일 하나를 지정한다. C++20과 Release `-O2`가 기본이며 `--debug`는 `-O0`을 사용한다. ez의 Debug 검사와 달리 직접 작성한 C++ 내부에는 ez 검사가 삽입되지 않는다.

기존 C++ 파일은 원래 소스 폴더를 `-iquote`로 추가해 따옴표 형태의 상대 include를 찾는다. 독립 C++ 빌드의 의존성은 `-MMD`로 수집한다. `build`·`run`에 `--export-cpp`를 주면 로컬 헤더를 펼친 제출본 자체를 빌드하고 성공한 경우에만 저장한다. `check`는 구문과 타입 검사를 하며 `main`을 실행하지 않는다.

예를 들어 [독립 C++ 정답기](../examples/stress_demo/oracle.cpp)와 [ez 풀이](../examples/kadane.ez)에 같은 최대 부분배열 합 입력을 줄 수 있다. 아래는 저장소 루트의 POSIX 셸에서 공통 실행기를 사용하는 예다. 세 원소가 모두 음수이므로 두 풀이의 정답은 −1이다.

```sh
printf '3\n-7 -11 -1\n' | build/ezc run examples/stress_demo/oracle.cpp --json
printf '3\n-7 -11 -1\n' | build/ezc verify examples/kadane.ez --against examples/stress_demo/oracle.cpp --json
```

첫 요청은 기준 출력 없이 실행하여 성공 시 OK, 두 번째 요청은 정답기와 비교하여 일치하면 AC다. `ezc build FILE -o PROGRAM`으로 보관한 실행 파일을 `ezc run`에 직접 넘기면 재컴파일하지 않는다. 각 명령 안에서 동일한 정규 경로의 소스는 한 번만 빌드하며, 작업 간 장기 캐시는 두지 않는다. [빌드·실행 회귀](../tests/test_jobs.py)는 공백 경로, 입력·출력 경로 충돌, 도구 실패, 시간·메모리·출력 한도와 정확 비교를 다룬다.

### 판정·측정·Studio 연결

[실행기](../compiler/runner.hpp)가 자식 프로세스를 관리한다. 풀이의 `wall_us`에 C++ 빌드 시간은 포함되지 않는다. Windows의 Job Object 최대 메모리와 Linux의 RSS는 집계 범위가 다르므로 같은 지표로 합산하지 않는다. 자원 한도와 프로세스 정리는 보안 격리를 보장하지 않는다. 로컬에서 신뢰한 소스, 실행 파일, 도구에만 사용한다.

M5에서 [작업 공간](../studio/src/workspace.rs)은 열린 풀이와 팀 헤더의 미저장 내용까지 포함해 임시 실행 폴더를 만든다. 원래 상대 경로를 유지하므로 `import cpp "team/search.hpp"`나 `#include "team/search.hpp"`가 같은 편집 내용을 읽는다. 한 루트 안에 후보, 정답기와 해당 의존성을 둔다. 잠금이나 외부 설치 파일의 변경 감지까지 제공하지 않는다.

- **F5**는 `ezc run --json`을 호출한다. ez 샘플에는 `--export-cpp`도 전달하므로 선택한 프로필의 미리보기를 얻을 수 있다. 독립 C++ 샘플은 네이티브 전처리기로 빌드한다. 따라서 F5에 성공해도 로컬 헤더를 펼치는 과정에서 Export가 실패할 수 있다.
- **Ctrl+Shift+E**는 항상 `ezc export FILE --target cpp --release`를 호출한다. 순수 ez는 변환 결과를 생성한다. 혼합 소스와 독립 C++은 단일 파일로 묶고 실제 컴파일과 링크를 거친다. 순수 ez도 최종 제출 전에 앞의 단독 빌드 절차로 확인할 수 있다.
- **Copy C++**과 **Save .cpp**는 현재 작업 버전에 해당하는 Release 출력이 있고 실행 중인 작업이 없을 때 사용할 수 있다. 저장하면 `.ez-export` 아래에 새 파일을 만든다. 미리보기와 출력 판정은 서로 독립적이므로 제출 전 판정도 확인한다.

### 교차 검증과 반례 축소

- M3의 [공통 판정기](../compiler/judge.hpp)는 `verify`에서 단일 입력, `stress`에서 시드 기반 입력을 다룬다. ez2cpp 산출물과 독립 C++을 각각 후보나 정답기로 지정할 수 있다. 두 프로그램은 같은 입력 바이트로 매 사례 새 프로세스에서 실행한다.
- 오답이 나면 `--out`으로 새 폴더에 저장하고 `--shrink`로 [지원하는 입력 구조](SHRINKING.md)와 제약을 유지하며 줄일 수 있다. 생성과 축소에는 후보의 `problem` 선언 또는 `--schema`가 필요하다. C++ 후보에는 외부 명세를 지정한다. 정답기·사용자 판정기의 오류는 후보의 오답과 구분한다. `replay`는 원본과 축소본을 현재 구성으로 다시 검사한다. 기존 Python 도구의 Kadane 시드 32는 해당 생성기에만 적용하며, 엔진 간 비교에는 저장된 입력 바이트를 쓴다.
- M4에서는 독립 C++과 혼합 프로젝트에도 같은 절차를 적용한다. 팀노트 헤더가 바뀌면 영향을 받는 조합을 다시 빌드한다. 후보와 정답기가 같은 팀노트 구현을 공유하면 그 사실을 표시하고 작은 전수 풀이도 함께 둔다.
- M5의 [ez Studio](IDE_DESIGN.md)에서는 **Verify**에서 정답기와 비교 규칙을 설정한 뒤 F6으로 한 사례, F7로 시드 기반 검사를 실행한다. **Cases**에서 원본과 축소본을 F9로 재생한다. **Output**에 공유 헤더 수가 표시되면 마우스를 올려 경로를 확인한다.

## M4 명시적 상호운용

[혼합 예제](../examples/m4/mixed.ez)는 [헤더](../examples/m4/team/search.hpp)의 정렬과 검색 래퍼를 사용한다. 아래 명령은 같은 입력을 혼합 실행과 단일 파일로 각각 확인한다. 두 경로 모두 1부터 센 첫 위치 `3`을 출력한다.

```sh
build/ezc check examples/m4/mixed.ez --cxx g++
printf '5 3 8 3 -1 2 3\n' | build/ezc run examples/m4/mixed.ez
build/ezc export examples/m4/mixed.ez --target cpp -o build/submission.cpp
g++ -std=c++20 -O2 build/submission.cpp -o build/submission
printf '5 3 8 3 -1 2 3\n' | build/submission
```

### 함수와 소유권

|ez 선언|C++20 값|계약|
|---|---|---|
|`int`·`bool`|`std::int64_t`·`bool`|값 전달. 같은 너비라도 `std::int64_t`와 다른 C++ 정수 타입은 거부한다.|
|`a: int[]`|`ez::IntView`|`a.values`는 `std::span<const std::int64_t>`, `a.lo`는 논리 하한이다.|
|`a: mut int[]`|`ez::MutIntView`|원소를 바꿀 수 있는 span이다. `void` 호출문에만 허용하며 같은 호출에서 동일 배열의 다른 뷰를 금지한다.|
|`-> void`|`void`|독립 호출문으로 실행한다. 값을 반환하는 외부 함수는 부수 효과가 없어야 한다.|

`import cpp "team/search.hpp"`와 `cpp { ... }`는 최상위 선언이다. 외부 정의는 나타난 순서로 ez 지원 코드 뒤에 놓인다. ez 표현식의 인라인 치환이나 지역 변수 캡처는 지원하지 않는다. `extern cpp fn`은 전역 함수 이름과 서명을 공개한다. ez 타입 검사 후 C++ 컴파일러가 정확한 함수 포인터 타입으로 오버로드를 선택한다. 서명 오류는 `#line`으로 ez 선언 행을 표시한다. 외부 코드 내부의 오류에는 C++ 컴파일러 진단이 포함된다.

STL은 래퍼 안에서 사용한다. `std::sort`, `std::lower_bound`, `std::binary_search`와 `std::reverse`를 시험했다. 검색에는 같은 기준으로 정렬된 구간이 필요하다. C++ 컨테이너와 반복자는 ez 값으로 노출하지 않는다. 뷰를 저장하거나 수명을 늘리거나 저장소를 교체하지 않는다. 좌표 변환·경계·정수 범위·예외·순수성은 래퍼의 계약이다. 신뢰한 코드만 사용한다.

### 헤더를 한 파일에 넣는 규칙

- [전처리 모듈](../compiler/cpp_source.hpp)이 큰따옴표로 지정한 로컬 파일을 포함한 파일의 폴더에서 찾는다. 정규화한 경로가 원본 소스 폴더 밖으로 나가면 거부한다. 중첩 include를 순서대로 펼치고 시스템 헤더의 `<...>` 지시문은 유지한다. 별도 설치한 시스템 헤더에 의존하면 제출 환경의 가용성을 직접 확인한다.
- 맨 앞의 `#pragma once`와 파일 전체를 감싼 표준적인 include guard를 인식한다. 같은 파일의 별칭은 파일 동일성으로 확인한다. 서로 다른 헤더가 한 가드를 차지하거나 가드를 재정의하면 실패한다. 보호 없는 반복 포함은 반복하고 보호 없는 순환은 거부한다.
- 임의의 전처리기를 구현하지 않는다. 조건부 로컬 include, 매크로 경로, 로컬 `__has_include`, `#include_next`, `__INCLUDE_LEVEL__` 등은 번들에서 거부한다. 경로·줄 번호·시각 의존 매크로, 토큰 붙이기 등으로 만든 지시자, 환경에 따라 달라지는 동작은 동등성을 보장하지 않는다. 독립 C++을 제출본 없이 빌드할 때는 네이티브 전처리기를 쓴다.
- 독립 C++ 또는 혼합 파일의 `export`는 임시 폴더에서 컴파일·링크에 성공한 다음에만 저장한다. `--export-cpp`는 해당 단일 파일을 작업의 빌드에 그대로 쓴다. 소스와 참조한 로컬 헤더를 출력 대상으로 쓰지 않는다. 대회 규정과 헤더의 이용 권한은 별도로 확인한다.

[검증표](TEST_REPORT.md) · [경계 설계](adr/0008-mixed-ps.md) · [실행 비용](BENCHMARKS.md)

## M9 선택형 C++ JIT 결정

**첫 연동 엔진은 Clang-Repl로 선정한다.** LLVM 본류에서 제공하는 증분 컴파일 경로와 별도 작업자에 연결할 수 있는 `clangInterpreter` API가 요구에 맞는다. Cling의 ROOT 전용 기능을 ez의 필수 조건으로 삼을 이유는 작다. [ROOT의 두 프로젝트 관계 설명](https://root.cern/blog/cling-in-llvm/)과 [Clang-Repl의 처리 과정](https://clang.llvm.org/docs/ClangRepl.html)을 근거로 한 설계 결정이다. 두 엔진을 이 프로젝트에서 설치하거나 실행해 비교한 결과는 없다.

### 후보 비교

|평가 항목|Clang-Repl|Cling|
|---|---|---|
|엔진과 용도|[Clang 문서](https://clang.llvm.org/docs/ClangRepl.html)는 C++ 조각을 증분 파싱하고 LLVM IR로 변환해 JIT 실행하는 과정, 값 회수, 선언 재사용과 `%undo`를 설명한다.|[CERN의 Cling](https://root.cern/cling/)은 Clang·LLVM 기반 대화형 C++ 실행과 메타 명령을 제공한다. ROOT와의 통합 경험이 있다.|
|Windows|[MSYS2 CLANG64 패키지](https://packages.msys2.org/packages/mingw-w64-clang-x86_64-clang?repo=clang64)에 `clang-repl.exe`가 있다. [LLVM의 Windows 이슈](https://github.com/llvm/llvm-project/issues/213568)에는 MSVC 런타임·STL 기호와 COFF 관련 실패 사례가 보고됐다. 동일 환경에서 재시험한다.|[Windows 빌드 설정](https://github.com/root-project/cling/blob/master/CMakeLists.txt)과 [conda-forge win-64 배포 사례](https://anaconda.org/channels/conda-forge/packages/cling/files)가 있다. [패키지 빌드 설정](https://github.com/conda-forge/cling-feedstock/blob/main/recipe/meta.yaml)에는 Windows 심벌 내보내기 패치와 전용 Clang 의존성이 있다.|
|패키징과 유지보수|설치된 호환 엔진을 재사용하는 경우가 가장 단순하다. 직접 배포하면 LLVM·Clang 버전, 리소스 헤더, C++ 표준 라이브러리와 JIT 런타임의 조합을 관리한다. 라이브러리 API를 쓰는 작업자는 지원 버전별로 다시 빌드하고 시험한다.|[공식 빌드 지침](https://github.com/root-project/cling)은 별도 `cling-latest` LLVM 브랜치와 Cling의 조합을 사용한다. 직접 유지하면 LLVM 버전 갱신 때 그 조합과 추가 패치도 검증해야 한다.|
|라이선스 검토|[LLVM 라이선스](https://llvm.org/LICENSE.txt)는 Apache 2.0과 LLVM 예외를 명시한다. 선택한 바이너리, 동봉 헤더와 런타임의 고지·재배포 조건을 각각 확인한다.|[Cling 라이선스](https://github.com/root-project/cling/blob/master/LICENSE.TXT)는 UI/NCSAOSL 또는 LGPL 선택지를 명시한다. 선택한 조건과 함께 LLVM·Clang과 별도 구성 요소의 조건도 확인한다.|

표의 Windows 자료는 배포·빌드 사례다. 실제 지원은 아래 검증을 통과한 OS·아키텍처·엔진·표준 라이브러리 조합에만 부여한다. JIT의 MSVC 호환성은 ez2cpp의 `__int128`을 받는 컴파일러 지원 범위와 별개다. 라이선스는 고정한 버전의 파일에서 재확인하고, 외부 배포는 소유자 승인 후에만 진행한다.

### 설치 용량의 근거

아래는 배포처가 공개한 패키지 기준값이다. 저장소의 최신 버전은 바뀔 수 있으므로 버전과 배포체를 함께 기재한다. MB는 각 배포처의 표기다.

|Windows x64 패키지|버전|다운로드|설치 후|
|---|---|---:|---:|
|MSYS2 CLANG64 [clang](https://packages.msys2.org/packages/mingw-w64-clang-x86_64-clang?repo=clang64), clang-repl.exe 포함|23.1.8-1|48.38 MB|297.46 MB|
|MSYS2 CLANG64 [clang-libs](https://packages.msys2.org/packages/mingw-w64-clang-x86_64-clang-libs?repo=clang64)|23.1.8-1|31.56 MB|98.92 MB|
|MSYS2 CLANG64 [llvm-libs](https://packages.msys2.org/packages/mingw-w64-clang-x86_64-llvm-libs?repo=clang64)|23.1.8-1|44.36 MB|154.45 MB|
|위 세 패키지의 부분합|23.1.8-1|124.30 MB|550.83 MB|
|MSYS2 CLANG64 [llvm](https://packages.msys2.org/packages/mingw-w64-clang-x86_64-llvm?repo=clang64), 위 합계에서 제외|23.1.8-1|88.26 MB|438.31 MB|
|conda-forge [cling](https://anaconda.org/channels/conda-forge/packages/cling/files), win-64 단일 패키지|1.2-h3089188_1|61.96 MB|미확인|

MSYS2의 세 패키지에는 JIT 밖의 도구가 들어 있고 CRT, 표준 라이브러리, 헤더 등 추가 의존성이 있다. 별도 `llvm` 패키지는 해당 `clang`의 선택 의존성으로 표시된다. Cling의 다운로드 크기에는 전용 `clangdev` 등 별도 의존성이 빠져 있다. 따라서 두 수치의 비율로 엔진 크기나 우열을 판단할 수 없다. **ez 기본 설치에서 JIT 때문에 추가할 LLVM 구성 요소의 목표는 0개다.** 선택 설치의 실제 추가 용량은 아직 측정하지 않았다.

### 작업자 경계와 채택 시험

1. **기능 확인** — 사용자가 지정한 로컬 설치에서 엔진 버전, 대상 ABI, 표준 라이브러리와 리소스 경로를 확인한다. 기본 설치와 AOT 경로는 엔진 탐색 실패에도 동작해야 한다. 자동 다운로드를 하지 않는다. 엔진이 없으면 JIT를 비활성화하고 독립 C++ 빌드·실행을 별도 선택지로 둔다.
2. **독립 세션** — Rust UI와 CLI가 버전 있는 요청을 별도 작업자 프로세스에 보낸다. 세션 ID·세대·요청 ID, 조각과 입력 바이트, 제한을 명시한다. 제어 채널과 사용자 표준 입출력을 분리해 결과 값·진단·원시 출력·종료 이유를 구분한다. 선언·식·짧은 함수 호출을 지원 대상으로 두며 완전한 `main` 프로그램은 AOT로 실행한다. 초기에는 신뢰하는 로컬 코드만 허용한다.
3. **호환성** — Windows x64와 Linux x64를 별도로 시험한다. Windows에서는 MinGW 계열과 MSVC 계열을 구분해 표준 헤더·런타임을 혼용하지 않는다. C++20 모드 확인, `std::vector` 정렬, `std::span`, 두 조각에 걸친 함수 호출, 템플릿, 팀노트 헤더, 한글·공백 경로, 구문 오류 후 정상 요청, 중복 선언·재정의의 처리 결과를 기록한다. 단순 산술 성공만으로 STL 지원을 발표하지 않는다.
4. **취소와 복구** — 무한 루프, 출력 초과, 비정상 종료, 편집 중 취소를 시험한다. 초기화는 작업자를 종료하고 새 프로세스로 시작한다. 이전 선언이 사라지고 늦은 응답과 자식 프로세스가 남지 않는지 검사한다. 입력 이력 재실행은 부작용이 있을 수 있으므로 명시적으로 선택한 경우에만 한다.
5. **비용과 판정** — 동일한 빈 환경과 C++ 개발 도구가 설치된 환경에서 각각 다운로드 바이트, 설치 전후 디스크 증가량, 작업자 시작과 첫 요청, 후속 요청 지연의 중앙값·p95, 최대 메모리를 측정한다. 동일한 헤더·함수·입력을 사용하고 버전과 횟수를 기록한다. 채점, 교차 비교와 제출 성능은 항상 새 AOT 프로세스에서 측정한다.

필수 STL·세션 복구·프로세스 종료 시험이 실패하면 해당 조합의 JIT 제공을 보류하고 재현 자료를 남긴다. Cling은 같은 조건으로 재평가할 대안이다. 엔진을 변경할 때는 호환성, 실제 설치 용량, 갱신 작업량과 선택 근거를 별도 결정 기록에 남긴다.
