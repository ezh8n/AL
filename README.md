# AL · Algorithm Language

알고리즘 문제의 입력 조건, 풀이, 검증, 분석과 제출을 한 작업 흐름으로 연결하는 언어다. 현재는 **Core 0.5.0 개발판**으로, 문제 입력의 검증·생성, 명목 도메인과 다차원 배열을 지원하고 독립 실행할 수 있는 C++20 파일을 생성한다. CLI에서 빌드·실행과 정답기 비교, 사용자 판정, 구조별 반례 축소·재생을 지원한다. 독립 C++20 실행과 AL·C++ 혼합 제출, DSU·Fenwick Tree·Segment Tree를 제공한다. Rust 기반 AL Studio는 같은 실행기로 샘플을 검사한다.

[현재 동작과 미완료 항목](docs/STATUS.md) · [설계 목표](docs/VISION.md) · [로드맵](docs/ROADMAP.md) · [실행 기록](docs/TEST_REPORT.md)

## 첫 실행

Windows PowerShell에서 C++20과 `__int128`을 지원하는 64비트 GCC/MinGW-w64, 검사에 사용할 Python 3을 PATH에 준비한다. 예를 들어 기존 MSYS2 MinGW64 설치를 쓰는 경우 현재 셸에서 `$env:Path = "C:\msys64\mingw64\bin;" + $env:Path`로 설정한다.

```powershell
New-Item -ItemType Directory -Force build | Out-Null
g++ -std=c++20 -O2 -Wall -Wextra compiler/alc.cpp -o build/alc.exe
.\build\alc.exe --version
.\build\alc.exe check examples/sum.al
.\build\alc.exe emit examples/sum.al --release -o build/sum.cpp
g++ -std=c++20 -O2 build/sum.cpp -o build/sum.exe
"5`n1 2 3 4 5" | .\build\sum.exe
```

예상 출력은 `15`다. `--debug`는 단언과 상세 진단을 추가한다. 두 프로필 모두 잘못된 정수 연산과 배열 접근을 차단한다. Linux에서는 GCC 또는 Clang을 사용한다.

```sh
make
build/alc emit examples/sum.al --release -o build/sum.cpp
g++ -std=c++20 -O2 build/sum.cpp -o build/sum
printf '5\n1 2 3 4 5\n' | build/sum
make test
make test-cross
```

## C++ 실행과 혼합 제출

`check`·`build`·`run`은 독립 C++20 파일을 받는다. 다음 명령은 먼저 [수기 C++](examples/stress_demo/oracle.cpp)을 실행하고, 이어서 [AL 풀이](examples/m4/mixed.al)에서 [팀 헤더](examples/m4/team/search.hpp)의 STL 정렬·탐색을 호출한다. 두 출력은 각각 `-1`과 `3`이다.

```powershell
.\build\alc.exe check examples/stress_demo/oracle.cpp
'3 -7 -11 -1' | .\build\alc.exe run examples/stress_demo/oracle.cpp
.\build\alc.exe export examples/m4/mixed.al --target cpp --release -o build/submission.cpp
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

세 번째 값을 6으로 만든 뒤 `[2,5)`의 합을 구해 `8 8`을 출력한다. [DSU](examples/m4/dsu.al), [Fenwick Tree](examples/m4/fenwick.al), [Segment Tree](examples/m4/segtree.al) 예제는 음수 하한의 명목 도메인을 쓴다. [표준 라이브러리](docs/STDLIB.md)에서 사용자 결합 함수, 빈 구간, 오버플로와 연산별 비용을 확인할 수 있다.

## 오답을 줄여서 다시 검사하기

Windows에서 다음 세 명령을 차례로 실행한다. Linux에서는 `.\build\alc.exe`를 `build/alc`로 바꾼다. 첫 명령은 최대 부분배열 합을 독립적인 전수 풀이와 대조한다. 두 번째는 의도적으로 빈 배열을 허용한 풀이의 WA를 저장하고 `[-7,-11,-1]`을 `[-1]`로 줄인다. 마지막 명령은 올바른 풀이로 두 입력을 다시 검사한다.

```powershell
.\build\alc.exe stress examples/kadane.al --against examples/stress_demo/oracle.cpp --schema examples/stress_demo/arrays.al --seed 32 --trials 10
.\build\alc.exe verify examples/stress_demo/buggy.al --against examples/stress_demo/oracle.cpp --schema examples/stress_demo/arrays.al --input examples/stress_demo/negative.in --shrink array --out counterexample/demo
.\build\alc.exe replay examples/kadane.al --against examples/stress_demo/oracle.cpp --case counterexample/demo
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

[예제](examples/prefix.al)는 1번부터 시작하는 배열을 읽고 0번 칸을 포함하는 누적합을 별도로 만든다. `int[-k..=k]`도 같은 규칙을 따른다. `problem`과 `domain`은 M2부터 지원한다. 검증에는 [M3 명령](docs/EXECUTION.md)을 사용한다. [명세](docs/SPEC.md)와 [문법](docs/GRAMMAR.md)에서 사용 가능한 범위를 확인한다.

## 한 명세로 입력 검사와 생성

[problem.al](examples/problem.al)에 배열 길이와 원소의 허용 범위를 적었다. 프로젝트 루트에서 다음과 같이 사용한다.

```powershell
'3 -2 0 2' | .\build\alc.exe validate examples/problem.al --stats
.\build\alc.exe generate examples/problem.al --boundary --count 5
.\build\alc.exe generate examples/problem.al --seed 42 --count 10000 | .\build\alc.exe validate examples/problem.al --count 10000
```

마지막 명령이 성공하면 출력 없이 종료한다. `--stats`는 각 사례의 입력 토큰 수, 배열 원소 수·바이트, 선언 예산을 JSON으로 출력한다. 생성기는 사례마다 한 줄을 쓰며 제출용 실행 파일은 한 사례씩 받는다. 스키마와 별도의 `read`는 섞을 수 없다. [ProblemSpec 문서](docs/PROBLEM_SPEC.md)에서 생성 한도·재현 방법과 잘못된 입력 예시를 확인할 수 있다.

[grid.al](examples/grid.al)은 `int[n,m]`으로 읽은 값을 `int[row,col]`에 옮긴 뒤 행마다 합계를 낸다. `row`와 `col`의 크기가 같아도 `b[j,i]`처럼 두 축을 바꿔 쓰면 컴파일 오류다.

```powershell
.\build\alc.exe export examples/grid.al --target cpp --release -o build/grid.cpp
g++ -std=c++20 -O2 build/grid.cpp -o build/grid.exe
'2 3 1 2 3 -1 -2 4' | .\build\grid.exe
```

예상 출력은 세 줄에 차례대로 `6`, `1`, `7`이다. Linux에서는 다음과 같이 입력 배치도 확인할 수 있다.

```sh
build/alc generate examples/grid.al --seed 42 --count 10000 |
    build/alc validate examples/grid.al --count 10000
```

## 함수와 재귀

```text
fn fact(n: int) -> int:
    if n <= 1:
        return 1
    return n * fact(n - 1)
print fact(6)
```

기대값은 `720`이다. [상호 재귀 예제](examples/recursion.al)는 0부터 20까지의 입력으로 팩토리얼과 짝수 여부를 계산한다. Windows에서는 다음 명령으로 제출 파일을 만들고 실행한다.

```powershell
.\build\alc.exe export examples/recursion.al --target cpp --release --opt -o build/recursion.cpp
g++ -std=c++20 -O2 build/recursion.cpp -o build/recursion.exe
"6" | .\build\recursion.exe
```

출력은 `720 1`이다. `--opt`는 안전한 정수 리터럴 식을 접는다. [아키텍처](docs/ARCHITECTURE.md)에서 구문·타입·IR·AL2CPP의 경계를, [검사 기록](docs/TEST_REPORT.md)에서 세 도구 체인과 구현 단계별 결과를 확인할 수 있다.

## Windows 검사

```powershell
python tests/test_compiler.py --alc build/alc.exe
python tests/test_cpp_oracle.py --alc build/alc.exe
python tests/test_cli.py --alc build/alc.exe
python tests/test_numbers.py --alc build/alc.exe
python tests/test_export.py --alc build/alc.exe
python tests/test_spans.py --alc build/alc.exe
python tests/test_functions.py --alc build/alc.exe
python tests/test_optimization.py --alc build/alc.exe
python tests/test_release.py --alc build/alc.exe
python tests/test_differential.py --alc build/alc.exe
python tests/test_problem.py --alc build/alc.exe
python tests/test_generate.py --alc build/alc.exe
python tests/test_domains.py --alc build/alc.exe
python tests/test_dimensions.py --alc build/alc.exe
python -B benchmarks/m2_portability.py --alc build/alc.exe
g++ -std=c++20 -O2 -pthread tests/test_runner.cpp -o build/test_runner.exe
.\build\test_runner.exe
g++ -std=c++20 -O2 tests/test_shrink.cpp -o build/test_shrink.exe
.\build\test_shrink.exe
g++ -std=c++20 -O2 tests/test_cpp_source.cpp -o build/test_cpp_source.exe
.\build\test_cpp_source.exe
python tests/test_native.py --alc build/alc.exe
python tests/test_interop.py --alc build/alc.exe
python tests/test_mixed.py --alc build/alc.exe
python tests/test_ps.py --alc build/alc.exe
python tests/test_ps_runtime.py --cxx g++
python tests/test_jobs.py --alc build/alc.exe
python tests/test_verify.py --alc build/alc.exe
python tests/test_checker.py --alc build/alc.exe
python tests/test_witnesses.py --alc build/alc.exe
python tests/test_cases.py --alc build/alc.exe
g++ -std=c++20 -O2 tests/test_pipeline.cpp -o build/test_pipeline.exe
.\build\test_pipeline.exe
```

교차 검사는 정상 풀이와 C++ 완전 탐색을 대조한 후 의도적 오답으로 seed 32의 실패 축소와 재생을 확인한다. 직접 반례 폴더를 보려면 다음처럼 실행한다. `--out`에는 존재하지 않는 새 경로가 필요하다.

```powershell
.\build\alc.exe emit examples/stress_demo/buggy.al -o build/buggy.cpp
g++ -std=c++20 -O2 build/buggy.cpp -o build/buggy.exe
python tools/stress.py --candidate build/buggy.exe --oracle examples/stress_demo/oracle.py --generator examples/stress_demo/generator.py --seed 32 --trials 1 --shrink array --out build/counterexample
```

예상 결과는 WA와 종료 코드 1이다. 길이와 정수 배열 형식 외 제약을 자동으로 보존하지 않는다. [검증 규약](docs/VERIFICATION.md)에 저장 내용과 한계를 정리했다.

## AL Studio

설치한 Rust/Cargo와 해당 플랫폼 빌드 도구를 사용한다. 첫 의존성 확보에는 네트워크가 필요할 수 있다. `Cargo.lock`은 버전을 고정하며 패키지 본문을 포함하지 않는다.

```sh
cargo check --workspace --locked
cargo test --workspace --locked
cargo run --locked -p al-studio
```

의존성 캐시가 준비되면 `--offline`을 추가할 수 있다. Studio의 버전은 0.1.0으로 컴파일러와 독립적이다. 기본값으로 프로젝트의 `build/alc.exe` 또는 `build/alc`와 `g++`를 사용한다. **신뢰하는 로컬 코드만 실행한다.** Studio는 `alc run --json`으로 샘플을 실행한다. Windows Job과 Linux 프로세스 그룹의 차이는 [실행 규칙](docs/EXECUTION.md)에 설명했다. 편집하면 과거 결과를 무효화한다. 반례 관리와 사용자 판정기는 CLI에서 사용할 수 있다.

## 설계와 협업

- [경쟁 언어·도구 비교](docs/COMPETITIVE_ANALYSIS.md), [벤치마크와 목표](docs/BENCHMARKS.md), [문제 목록](benchmarks/corpus.csv)
- [타입 시스템](docs/TYPE_SYSTEM.md), [구조와 비용 분석](docs/ARCHITECTURE.md), [표준 라이브러리](docs/STDLIB.md)
- [C++ 연동](docs/CPP_INTEGRATION.md), [IDE 설계](docs/IDE_DESIGN.md), [개발 규칙](AGENTS.md), [다음 작업](docs/HANDOFF.md)

현재 프로젝트는 로컬 개발본이다. 실제 대회에서 생성 코드를 사용할 때는 해당 규정을 확인한다.
