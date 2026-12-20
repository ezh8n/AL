# ez

**Small Core. Powerful Composition. Zero-Cost Algorithms.**

[다변수 비용](docs/MULTIVARIATE.md)은 행 수와 열 수가 독립적으로 달라지는 경우를 계산한다. [동적 거리 DP](docs/DYNAMIC_DP.md)는 입력에 맞게 보관할 행 수를 정한다. [모듈](docs/MODULE_VISIBILITY.md)에서는 제네릭 함수와 트레이트를 공개하고 구체 구현에 쓰는 함수를 숨길 수 있다.

```sh
ezc plan examples/cost/axes.ez --json
echo "1000 10000 7 3" | ezc compare examples/functions/dynamic_dp.ez --release
echo 3 | ezc run examples/visibility/main.ez --release
```

첫 예제의 시간은 O(N·M), 보조 공간은 O(M)이다. 두 번째 예제는 7행과 전체 표가 모두 1298을 출력하는지 확인한다. 마지막 예제는 정수와 불리언에서 서로 다른 구현을 사용해 `777 1`을 출력한다.

지역 변수의 수명이 끝난 뒤에도 호출할 수 있는 [함수 값](docs/ESCAPING.md)을 추가했다. [행 DP](docs/WINDOW_DP.md)는 점화식에서 읽는 거리와 열을 분석해 필요한 행 수를 계산한다. [다중 yield](docs/MULTI_YIELD.md)와 [11049 분할 비용](docs/MATRIX_COST.md)은 수기 C++와 같은 입력으로 측정했다.

```sh
echo 3 | ezc run examples/functions/escaping.ez --release
ezc check examples/functions/window_dp.ez --explain
echo "13 6" | ezc compare examples/functions/window_dp.ez --release
```

첫 명령의 출력은 `4 5 5 17 11`이다. 마지막 예제는 3행을 재사용하는 구현과 전체 표를 비교한다. 두 구현 모두 20을 출력해야 한다.

[제네릭 제약](docs/BOUNDS.md), [참조·이동 캡처](docs/LIFETIMES.md), [여러 지점에서 yield하기](docs/MULTI_YIELD.md), [한 행 DP](docs/FORWARD_DP.md)를 써 볼 수 있다. [Studio](docs/STUDIO_TYPES.md)는 콜백 교체안을 검사하고 호출 그래프를 표시한다. [성능 재측정](docs/PERF_NEXT.md)과 [검사 결과](docs/TEST_REPORT.md)에서 검증 범위를 확인할 수 있다.

탐색의 상태와 전이, 구간 갱신을 합치는 규칙, DP 계산 순서를 ez 함수로 작성하고 교체할 수 있다.
[25개 실제 문제](docs/COMPOSITION_CASES.md)에서 각각의 교체 지점과 검증 범위를 확인할 수 있다.
다음은 [함수 두 개를 연결하는 예제](examples/functions/adapters.ez)다.

```sh
echo 10 | ezc run examples/functions/adapters.ez --release
ezc plan examples/functions/adapters.ez --opt --json
```

첫 명령은 35를 출력한다. 두 번째는 호출별 상계와 전개한 함수의 근거를 보여 준다.
[개발 현황](docs/STATUS.md)과 [수기 C++ 대비 비용](docs/COMPOSITION_BENCHMARKS.md)에
목표를 충족한 경우와 더 느려진 경우를 모두 공개한다.

**Think in algorithms. Write executable mathematics.**

ez는 [Algorithm-Oriented Programming](docs/ALGORITHM_ORIENTED_PROGRAMMING.md)을 지향하는 알고리즘 문제 풀이용 AOT 언어다. 명세와 전략을 분리하고, 비용 목표와 검증 방법을 같은 코드에 남긴다. 아래 명령은 저장소의 [구간 덧셈 예제](examples/algorithm/range.ez)를 사용한다.

```sh
ezc plan examples/algorithm/range.ez
echo "3 1 1 1 2 3 1 1 2 7 2 1 3" | ezc compare examples/algorithm/range.ez --json
ezc stress examples/algorithm/check.ez --trials 64 --boundary --shrink array
ezc export examples/algorithm/range.ez --target cpp -o submission.cpp
```

직접 계산과 자동 선택된 두 펜윅 트리가 모두 20을 출력한다. [Studio](docs/STUDIO.md)에서는 Complexity의 New RangeSum demo를 열고 Ctrl+Shift+A로 계획을, Ctrl+Shift+K로 두 실행의 결과를 확인한다. [정적 함수와 람다](docs/STATIC_FUNCTIONS.md), [Optional과 Result](docs/OUTCOMES.md), [상태 버전](docs/STATE_MANAGEMENT.md), [배낭과 선형 점화식](docs/DP_STRATEGIES.md)을 함께 제공한다.

[새 언어 기능과 실행 예제](docs/FOLLOWUP.md)에서 재귀 구조체, 명시적 값 캡처, 사용자 정의 연산, 비용 추론과 네 가지 DP 전개를 확인할 수 있다. 예를 들어 `ezc plan examples/bodies/range.ez --json`은 원소별 연산에서 두 펜윅 트리를 선택하는 이유를 보여 준다.

현재 기준은 [M9~M20 로드맵](docs/ROADMAP.md)과 [검증 상태](docs/STATUS.md)다. 아래의 기존 개발 이력과 0.9.0 호환 번호는 보존한다. 320문제 기록은 로컬 검사 결과다.

ez는 알고리즘 문제를 풀고 검증하며 독립 C++20 제출본을 생성하는 정적 타입 AOT 언어다.

**Think in algorithms. Write executable mathematics.** 문제의 제약과 계산을 기술하면 컴파일러가 증명할 수 있는 반복과 저장, 상태 복원을 맡는다. [설계 원칙](docs/PHILOSOPHY.md) · [현재 구현과 한계](docs/STATUS.md) · [M9~M17 로드맵](docs/ROADMAP.md)

```ez
read n: int
read a: int[n]
print sum(x*x for x in a where x > 0)
positive = collect(i for (i,x) in a where x > 0)
print len(positive)
```

[접두 집계의 실제 풀이](docs/BOJ_35159.md)는 선언형·직접 구현·명시적 전략·자동 변환과 C++20 기준을 함께 제공한다.

```sh
ezc test
ezc explain solutions/extra/35159/auto.ez --json
ezc run examples/m11/search.ez --debug
ezc export solutions/extra/35159/auto.ez --target cpp --release -o answer.cpp
```

[수열과 집합](docs/SEQUENCES.md) · [숫자 타입](docs/TYPE_SYSTEM.md) · [제네릭](docs/GENERICS.md) · [상태 복원](docs/STATE_MANAGEMENT.md) · [로컬 벤치마크](docs/LOCAL_CHECKS.md) · [Studio 단축키](docs/IDE_DESIGN.md)

## 실전 풀이부터 시작하기

[320문제와 풀이](docs/BOJ_320.md) · [표준 라이브러리](docs/PS_LIBRARY.md) · [직접 구현 예제 30종](docs/MANUAL_IMPLEMENTATION.md) · [남은 과제](docs/LANGUAGE_GAPS.md)

```ez
import ez.algorithm
v = vector()
while not eof():
    read x: int
    push_back(v,x)
sort(v)
for i in indices(v):
    print v[i]
```

공백으로 구분한 정수를 EOF까지 읽고 오름차순으로 출력한다. 소스를 `main.ez`로 저장하고 `ezc run main.ez`로 실행한다. `ezc export main.ez --target cpp --release -o main.cpp`는 제출용 단일 파일을 만든다. Studio의 `.ez` 편집기에서 **Library** 또는 **Ctrl+Space**로 모듈, 함수 서명, BOJ 번호를 검색한다. 빈 편집기에서 예제를 불러온 뒤 기존 샘플 실행과 내보내기를 그대로 사용한다. 로컬 검증과 공식 채점은 구분한다.

**ez 0.9.0**은 알고리즘 문제의 입력 조건을 정의하고, 풀이를 검증하고, C++20 제출 파일을 만드는 언어와 개발 도구다. ez 소스의 확장자는 `.ez`만 지원한다. 컴파일러 `ezc`와 Windows용 **ez Studio**에서 순수 ez, 독립 C++20, 두 언어를 혼합한 풀이를 실행할 수 있다.

한 작업 공간에서 샘플을 검사하고, 정답기와 출력이 달라지는 입력을 찾아 줄이고, 수정한 풀이로 반례를 재생한다. 입력 검증·생성, 명목 도메인, 다차원 배열, DSU·Fenwick Tree·Segment Tree를 지원한다. [알고리즘 계약](docs/CONTRACTS.md)을 검사하고 [두 풀이의 상태](docs/TRACE.md)를 나란히 재생할 수 있다.

[현재 동작과 미완료 항목](docs/STATUS.md) · [설계 목표](docs/VISION.md) · [로드맵](docs/ROADMAP.md) · [실행 기록](docs/TEST_REPORT.md)

## Windows에서 처음 실행하기

1. Windows x64에서 **ez-Setup-x64.exe**를 실행하고 시작 메뉴의 **ez Studio**를 연다. 설치 없이 쓰려면 **ez-Portable-x64.zip**을 새 폴더에 모두 풀고 `ez-studio.exe`를 실행한다. 두 Full 배포판에는 C++20 도구가 들어 있어 인터넷 없이 실행할 수 있다.
2. 첫 화면에서 **F5**를 누른다. [합계 예제](templates/main.ez)가 1부터 5까지 더한다. **Output**에 `15`와 `AC`가 나오면 준비가 끝났다.
3. **Ctrl+N**으로 ez 또는 C++20 예제를 만들고 **Ctrl+S**로 저장한다. **Ctrl+Shift+E**로 제출용 C++20을 만들거나 **Ctrl+Shift+B**로 실행 파일을 내보낸다.

Lite와 CLI에서 풀이를 빌드하려면 외부 C++20 컴파일러가 필요하다. [설치와 복구](docs/INSTALLATION.md) · [Studio 사용법](docs/IDE_DESIGN.md) · [배포본 구성](docs/DISTRIBUTION.md)

## 점화식과 실행 전략 살펴보기

Studio에서 [LIS 예제](examples/m8/lis.ez)를 열고 [입력](examples/m8/lis.in)을 **Samples**에 넣는다. 이전 예제의 기대값을 `4`로 바꿔 **F5**로 검사한다. **Complexity**에서 **Ctrl+Shift+P**를 누르면 요청한 `tails` 전략과 실제 선택 근거를 확인할 수 있다. [두 행을 번갈아 쓰는 예제](examples/m8/rows.ez)는 [입력](examples/m8/rows.in) `4 5`에 `6`을 출력한다.

CLI에서는 `ezc check examples/m8/lis.ez --explain`으로 실행 전에 전략을 확인한다. [점화식 안내](docs/DP.md)는 최적화를 적용할 수 없어 기준 계산으로 돌아가는 경우도 설명한다.

## 개발자용 소스 빌드

Windows PowerShell에서 C++20과 `__int128`을 지원하는 x64 MinGW-w64의 `g++`와 `windres`를 PATH에 준비한다. 회귀 검사에는 Python 3도 필요하다. 기존 MSYS2를 쓴다면 현재 셸에서 `$env:Path = "C:\msys64\mingw64\bin;" + $env:Path`처럼 설정할 수 있다. 한글 경로를 처리하려면 [UTF-8 매니페스트](compiler/ezc.manifest)를 아래와 같이 리소스로 컴파일해 함께 링크한다.

```powershell
New-Item -ItemType Directory -Force build | Out-Null
windres -I compiler compiler/ezc.rc -O coff -o build/ezc-res.o
g++ -std=c++20 -O2 -static -pthread compiler/ezc.cpp build/ezc-res.o -o build/ezc.exe
.\build\ezc.exe --version
.\build\ezc.exe doctor --json
.\build\ezc.exe check examples/sum.ez
.\build\ezc.exe emit examples/sum.ez --release -o build/sum.cpp
g++ -std=c++20 -O2 build/sum.cpp -o build/sum.exe
"5`n1 2 3 4 5" | .\build\sum.exe
```

예상 출력은 `15`다. `--debug`는 단언과 상세 진단을 추가한다. 두 프로필 모두 잘못된 정수 연산과 배열 접근을 차단한다. Linux에서는 GCC 또는 Clang을 사용한다.

```sh
make
build/ezc emit examples/sum.ez --release -o build/sum.cpp
g++ -std=c++20 -O2 build/sum.cpp -o build/sum
printf '5\n1 2 3 4 5\n' | build/sum
make test
make test-cross
```

## 반복 횟수를 예측하고 실행값과 대조하기

```powershell
.\build\ezc.exe profile examples/m7/cost.ez --static
.\build\ezc.exe profile examples/m7/cost.ez --input examples/m7/cost.in
```

[예제](examples/m7/cost.ez)는 최대 네 행을 읽는다. 실제 입력에는 세 행이 있고 둘째 행에서 멈춘다. `iterations`의 상계는 4, 실제 값은 2다. Studio에서 **Complexity**를 열고 **Ctrl+Shift+P**를 누르면 [지표별 결과](docs/COST.md)를 확인할 수 있다.

## 대화형 문제를 로컬에서 검사하기

```powershell
.\build\ezc.exe interact examples/m7/lost.ez --protocol cf1167b --seed 42 --record lost.record
.\build\ezc.exe interact examples/m7/lost.cpp --replay lost.record
.\build\ezc.exe interact examples/m7/sphinx.cpp --protocol sphinx --sweep
```

첫 명령은 [ez 풀이](examples/m7/lost.ez)와 판정기의 질문·응답을 새 파일에 기록한다. 둘째는 [C++ 풀이](examples/m7/lost.cpp)의 질문을 원문과 대조한다. 셋째는 64개의 숨은 상태에 각각 여섯 가지 응답 전략을 검사한다. [대화형 실행 안내](docs/INTERACTIVE.md)에서 한도와 첫 불일치의 의미를 확인할 수 있다. Studio에서는 **Interactive**를 열고 **Ctrl+Shift+I**로 실행한 뒤 **Ctrl+Shift+L**로 재생한다.

## 최종 답이 같은 두 풀이의 첫 차이 찾기

```powershell
.\build\ezc.exe check examples/m6/prefix.ez --contracts
.\build\ezc.exe trace examples/m6/prefix.ez --input examples/m6/rejoin.in
```

Studio에서 `examples/m6` 폴더를 열고 `prefix.ez`를 선택한다. **Samples** 입력에 `3 -2 3 -4`를 넣는다. **Trace**에서 B로 `buggy.ez`를 선택하고 **F10**으로 두 풀이를 실행한다. **F11**은 첫 차이, **Rejoin**은 이후 처음 다시 같은 값이 나온 지점이다. 최종 답은 둘 다 3이다.

|처리한 원소|정상 풀이의 최선 합|빈 구간을 허용한 풀이|
|---|---:|---:|
|−2|−2|0|
|−2, 3|3|3|
|−2, 3, −4|3|3|

추적은 `track`으로 지정한 셀과 `observe`로 표시한 값과 복원 블록의 자동 이벤트를 기록한다. 기본 예산은 1만 이벤트다. [화면 사용법](docs/IDE_DESIGN.md) · [검사 근거](docs/CONTRACTS.md) · [측정 결과](docs/BENCHMARKS.md) · [인계](docs/HANDOFF.md)

## Windows에서 ez Studio 직접 빌드하기

위에서 만든 `build/ezc.exe`와 Rust/Cargo, 해당 플랫폼의 빌드 도구를 사용한다. 프로젝트 루트에서 아래 명령을 실행한다. Cargo의 기본 출력 경로를 기준으로 Studio와 `ezc.exe`를 같은 폴더에 둔다. 첫 빌드에는 의존성을 내려받아야 할 수 있다. `Cargo.lock`에 고정된 패키지가 로컬에 준비되어 있으면 `--offline`을 추가할 수 있다.

```powershell
cargo build --release --locked -p ez-studio
Copy-Item -LiteralPath .\build\ezc.exe -Destination .\target\release\ezc.exe
.\target\release\ez-studio.exe .\examples
```

Studio와 `ezc`의 [도구 선택 순서](docs/TOOLCHAIN.md)는 명시한 경로, 내장 LLVM-MinGW, 시스템 PATH의 `g++`·`clang++`다. 실행 중 MSYS2의 기본 설치 위치를 자동으로 찾지 않는다. 직접 빌드한 Studio에서는 **Tools → C++20**에 절대 경로를 지정하거나 실행 전 PATH를 설정한다. 신뢰하는 로컬 코드와 도구만 실행한다. [실행 한도](docs/EXECUTION.md)는 보안 격리를 보장하지 않는다.

설치본과 ZIP을 만들 때는 [배포 환경](docs/DISTRIBUTION.md)을 준비하고 PowerShell 7.2 이상에서 `pwsh -File scripts/build-release.ps1`을 실행한다.

### 오답 한 건을 고치고 제출 파일 만들기

1. `examples` 폴더에서 `stress_demo/buggy.ez`를 선택한다. **Samples**에 `3 -7 -11 -1`을 넣고 **Compare expected output**을 켠 뒤 `-1`을 입력한다. **F5**로 실행하면 의도한 오답인 `WA`가 나온다.
2. **Verify**에서 **Oracle**에 `stress_demo/oracle.cpp`, **Schema**에 `stress_demo/arrays.ez`를 입력한다. **Shrink**에서 `array`를 고르고 **F6**을 누른다. 경로는 열린 폴더를 기준으로 적는다.
3. **Cases**에서 원본과 축소된 `1 -1`을 확인한다. 첫 수는 배열 길이다. `kadane.ez`로 바꾸고 **F9**를 누르면 두 입력 모두 `AC`가 된다. **F7**로 같은 정답기와 스키마를 사용해 새 입력도 검사할 수 있다.
4. **Ctrl+Shift+E**로 Release C++20을 생성하고 **Save .cpp**로 저장한다. 반례는 작업 공간의 `.ez-cases/`에, 제출 파일은 `.ez-export/`에 남는다. 기존 제출 파일이 있으면 새 이름을 쓴다.

**Ctrl+P**로 폴더를 열고 **Ctrl+N**으로 파일을 만든다. **Ctrl+S**는 현재 파일을 저장한다. 실행할 때 열린 풀이와 헤더의 미저장 편집 내용은 임시 폴더에 반영된다. 실행 도중 편집하면 이전 결과를 폐기한다. **Esc**로 실행을 중지할 수 있다. **Shift+F5**는 모든 샘플을 실행한다. 전부 비교해 일치해야 전체 `AC`가 되며, 비교를 생략한 샘플이 있고 실패가 없으면 `OK`다.

## C++ 실행과 혼합 제출

`check`·`build`·`run`은 독립 C++20 파일을 받는다. 다음 명령은 먼저 [수기 C++](examples/stress_demo/oracle.cpp)을 실행하고, 이어서 [ez 풀이](examples/m4/mixed.ez)에서 [팀 헤더](examples/m4/team/search.hpp)의 STL 정렬·탐색을 호출한다. 두 출력은 각각 `-1`과 `3`이다.

```powershell
.\build\ezc.exe check examples/stress_demo/oracle.cpp
'3 -7 -11 -1' | .\build\ezc.exe run examples/stress_demo/oracle.cpp
.\build\ezc.exe export examples/m4/mixed.ez --target cpp --release -o build/submission.cpp
g++ -std=c++20 -O2 build/submission.cpp -o build/submission.exe
'5 3 8 3 -1 2 3' | .\build\submission.exe
```

[연동 규칙](docs/CPP_INTEGRATION.md)에는 헤더 경로, 읽기 전용·가변 뷰와 제출 시 제약을 정리했다. 생성한 C++ 파일 하나로 빌드한다. 로컬에서 신뢰한 코드만 사용한다.

## 자료구조로 구간 합 갱신하기

```text
a: int[4] = 1
f: fenwick[1..=4] = a
t: segtree[1..=4] = a
add(f,3,5)
set(t,3,6)
print query(f,2,5), query(t,2,5)
```

세 번째 값을 6으로 만든 뒤 `[2,5)`의 합을 구해 `8 8`을 출력한다. [DSU](examples/m4/dsu.ez), [Fenwick Tree](examples/m4/fenwick.ez), [Segment Tree](examples/m4/segtree.ez) 예제는 음수 하한의 명목 도메인을 쓴다. [표준 라이브러리](docs/STDLIB.md)에서 사용자 결합 함수, 빈 구간, 오버플로와 연산별 비용을 확인할 수 있다.

## 오답을 줄여서 다시 검사하기

Windows에서 다음 세 명령을 차례로 실행한다. Linux에서는 `.\build\ezc.exe`를 `build/ezc`로 바꾼다. 첫 명령은 최대 부분배열 합을 독립적인 전수 풀이와 대조한다. 두 번째는 의도적으로 빈 배열을 허용한 풀이의 WA를 저장하고 `[-7,-11,-1]`을 `[-1]`로 줄인다. 마지막 명령은 올바른 풀이로 두 입력을 다시 검사한다.

```powershell
.\build\ezc.exe stress examples/kadane.ez --against examples/stress_demo/oracle.cpp --schema examples/stress_demo/arrays.ez --seed 32 --trials 10
.\build\ezc.exe verify examples/stress_demo/buggy.ez --against examples/stress_demo/oracle.cpp --schema examples/stress_demo/arrays.ez --input examples/stress_demo/negative.in --shrink array --out counterexample/demo
.\build\ezc.exe replay examples/kadane.ez --against examples/stress_demo/oracle.cpp --case counterexample/demo
```

두 번째 명령은 의도한 오답으로 종료 코드 1을 반환한다. `--out`은 새 폴더여야 한다. 한도·저장 파일·사용자 판정기는 [실행 명세](docs/EXECUTION.md), 지원하는 구조는 [축소 규칙](docs/SHRINKING.md)에 정리했다. 신뢰하는 로컬 프로그램만 실행한다.

## 구현된 문법으로 구간 합 구하기

```text
read n, q: int
read a: int[1..=n]
p: int[0..=n] = 0
for i in indices(a):
    p[i] = p[i-1] + a[i]
repeat q:
    read l, r: int
    assert 1 <= l and l <= r and r <= n
    print p[r]-p[l-1]
```

[예제](examples/prefix.ez)는 1번부터 시작하는 배열을 읽고 0번 칸을 포함하는 누적합을 별도로 만든다. `int[-k..=k]`도 같은 규칙을 따른다. `problem`과 `domain`은 M2부터 지원한다. 검증에는 [M3 명령](docs/EXECUTION.md)을 사용한다. [명세](docs/SPEC.md)와 [문법](docs/GRAMMAR.md)에서 사용 가능한 범위를 확인한다.

## 한 명세로 입력 검사와 생성

[problem.ez](examples/problem.ez)에 배열 길이와 원소의 허용 범위를 적었다. 프로젝트 루트에서 다음과 같이 사용한다.

```powershell
'3 -2 0 2' | .\build\ezc.exe validate examples/problem.ez --stats
.\build\ezc.exe generate examples/problem.ez --boundary --count 5
.\build\ezc.exe generate examples/problem.ez --seed 42 --count 10000 | .\build\ezc.exe validate examples/problem.ez --count 10000
```

마지막 명령이 성공하면 출력 없이 종료한다. `--stats`는 각 사례의 입력 토큰 수, 배열 원소 수·바이트, 선언 예산을 JSON으로 출력한다. 생성기는 사례마다 한 줄을 쓰며 제출용 실행 파일은 한 사례씩 받는다. 스키마와 별도의 `read`는 섞을 수 없다. [ProblemSpec 문서](docs/PROBLEM_SPEC.md)에서 생성 한도·재현 방법과 잘못된 입력 예시를 확인할 수 있다.

[grid.ez](examples/grid.ez)는 `int[n,m]`으로 읽은 값을 `int[row,col]`에 옮긴 뒤 행마다 합계를 낸다. `row`와 `col`의 크기가 같아도 `b[j,i]`처럼 두 축을 바꿔 쓰면 컴파일 오류다.

```powershell
.\build\ezc.exe export examples/grid.ez --target cpp --release -o build/grid.cpp
g++ -std=c++20 -O2 build/grid.cpp -o build/grid.exe
'2 3 1 2 3 -1 -2 4' | .\build\grid.exe
```

예상 출력은 세 줄에 차례대로 `6`, `1`, `7`이다. Linux에서는 다음과 같이 입력 배치도 확인할 수 있다.

```sh
build/ezc generate examples/grid.ez --seed 42 --count 10000 |
    build/ezc validate examples/grid.ez --count 10000
```

## 함수와 재귀

```text
fn fact(n: int) -> int:
    if n <= 1:
        return 1
    return n * fact(n - 1)
print fact(6)
```

기대값은 `720`이다. [상호 재귀 예제](examples/recursion.ez)는 0부터 20까지의 입력으로 팩토리얼과 짝수 여부를 계산한다. Windows에서는 다음 명령으로 제출 파일을 만들고 실행한다.

```powershell
.\build\ezc.exe export examples/recursion.ez --target cpp --release --opt -o build/recursion.cpp
g++ -std=c++20 -O2 build/recursion.cpp -o build/recursion.exe
"6" | .\build\recursion.exe
```

출력은 `720 1`이다. `--opt`는 안전한 정수 리터럴 식을 접는다. [아키텍처](docs/ARCHITECTURE.md)에서 구문·타입·IR·ez2cpp의 경계를, [검사 기록](docs/TEST_REPORT.md)에서 세 도구 체인과 구현 단계별 결과를 확인할 수 있다.

## Windows 검사

```powershell
python tests/test_compiler.py --ezc build/ezc.exe
python tests/test_cpp_oracle.py --ezc build/ezc.exe
python tests/test_cli.py --ezc build/ezc.exe
python tests/test_numbers.py --ezc build/ezc.exe
python tests/test_export.py --ezc build/ezc.exe
python tests/test_spans.py --ezc build/ezc.exe
python tests/test_functions.py --ezc build/ezc.exe
python tests/test_optimization.py --ezc build/ezc.exe
python tests/test_release.py --ezc build/ezc.exe
python tests/test_differential.py --ezc build/ezc.exe
python tests/test_problem.py --ezc build/ezc.exe
python tests/test_generate.py --ezc build/ezc.exe
python tests/test_domains.py --ezc build/ezc.exe
python tests/test_dimensions.py --ezc build/ezc.exe
python tests/test_dp_reference.py --ezc build/ezc.exe
python tests/test_dp_strategies.py --ezc build/ezc.exe
python -B benchmarks/m2_portability.py --ezc build/ezc.exe
g++ -std=c++20 -O2 -pthread tests/test_runner.cpp -o build/test_runner.exe
.\build\test_runner.exe
g++ -std=c++20 -O2 tests/test_shrink.cpp -o build/test_shrink.exe
.\build\test_shrink.exe
g++ -std=c++20 -O2 tests/test_cpp_source.cpp -o build/test_cpp_source.exe
.\build\test_cpp_source.exe
python tests/test_native.py --ezc build/ezc.exe
python tests/test_interop.py --ezc build/ezc.exe
python tests/test_mixed.py --ezc build/ezc.exe
python tests/test_ps.py --ezc build/ezc.exe
python tests/test_ps_runtime.py --cxx g++
python tests/test_jobs.py --ezc build/ezc.exe
python tests/test_verify.py --ezc build/ezc.exe
python tests/test_checker.py --ezc build/ezc.exe
python tests/test_witnesses.py --ezc build/ezc.exe
python tests/test_cases.py --ezc build/ezc.exe
g++ -std=c++20 -O2 tests/test_pipeline.cpp -o build/test_pipeline.exe
.\build\test_pipeline.exe
```

교차 검사는 정상 풀이와 C++ 완전 탐색을 대조한 후 의도적 오답으로 seed 32의 실패 축소와 재생을 확인한다. 직접 반례 폴더를 보려면 다음처럼 실행한다. `--out`에는 존재하지 않는 새 경로가 필요하다.

```powershell
.\build\ezc.exe emit examples/stress_demo/buggy.ez -o build/buggy.cpp
g++ -std=c++20 -O2 build/buggy.cpp -o build/buggy.exe
python tools/stress.py --candidate build/buggy.exe --oracle examples/stress_demo/oracle.py --generator examples/stress_demo/generator.py --seed 32 --trials 1 --shrink array --out build/counterexample
```

예상 결과는 WA와 종료 코드 1이다. 길이와 정수 배열 형식 외 제약을 자동으로 보존하지 않는다. [검증 규약](docs/VERIFICATION.md)에 저장 내용과 한계를 정리했다.

## Studio 회귀 검사

저장소 루트에서 Rust 단위 검사와 실제 `ezc` 연동 검사를 실행한다. 마지막 명령은 Windows의 실제 Studio 창에 편집·실행 이벤트를 보내고 재시작과 화면 갱신 지연을 확인한다. `-Offline`은 로컬 Cargo 캐시가 준비된 환경에서 사용한다.

```powershell
cargo check --workspace --locked
cargo test --workspace --locked
$env:EZ_M5_EZC = (Resolve-Path .\build\ezc.exe).Path
cargo test --locked -p ez-studio -- --ignored
.\benchmarks\m5_gui.ps1 -Ezc build/ezc.exe -Offline
```

기준 Windows 환경의 1만 행 문서에서 편집 입력을 받은 시점부터 다음 프레임까지 걸린 시간의 95백분위수(p95)가 50ms 이하임을 확인했다. 측정 환경과 검증 범위는 [검사 기록](docs/TEST_REPORT.md)에서 확인한다.

## 설계와 협업

- [경쟁 언어·도구 비교](docs/COMPETITIVE_ANALYSIS.md), [벤치마크와 목표](docs/BENCHMARKS.md), [문제 목록](benchmarks/corpus.csv)
- [타입 시스템](docs/TYPE_SYSTEM.md), [구조와 비용 분석](docs/ARCHITECTURE.md), [표준 라이브러리](docs/STDLIB.md)
- [C++ 연동](docs/CPP_INTEGRATION.md), [IDE 설계](docs/IDE_DESIGN.md), [개발 규칙](AGENTS.md), [다음 작업](docs/HANDOFF.md)

GitHub 프로젝트 이름은 `ezh8n/ez`다. [저장소 운영](docs/GITHUB.md)과 실제 대회의 생성 코드 사용 규정을 확인한다.
