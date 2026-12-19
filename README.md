# AL / Algorithm Language

**v0.1.0 · Codex 개발 인수인계 — competitive programming language + Rust IDE prototype**

AL은 알고리즘 문제 풀이에 특화된 프로그래밍 언어다. 이 압축 파일은 프로젝트 첫 단계의 소스, 설계 명세, 개발 계획, 예제 및 테스트를 담고 있다. IDE 실행 파일은 포함하지 않는다.

## Codex에서 이어서 개발하기

1. 압축 해제 후 `AL-Codex`를 Codex 프로젝트 폴더로 연다. `AGENTS.md` 및 `docs/HANDOFF.md`가 개발 기준이며, `CODEX_START.md`에는 첫 작업 프롬프트가 있다.
2. GitHub 계정 `ezh8n` 연결은 `docs/GITHUB.md`를 참고한다. 권장 저장소는 `ezh8n/AL`(private, 제안)이며 실제 원격 연결/생성/push는 아직 수행하지 않았다.
3. 아래 명령으로 기준선을 검증한다. `make test-cross`(Windows: `python tests/test_cpp_oracle.py --alc build/alc.exe`)는 독립 C++ oracle과 AL 실행 결과를 비교한다.
4. 다음 단계는 Rust IDE 빌드 검증 및 공통 runner와 C++ native 실행 모드 개발이다. `docs/CPP_INTEGRATION.md`에 C++ 혼합·JIT 인터프리터까지 단계별 설계와 테스트 기준을 정의했다. 이 기능은 아직 IDE에서 동작하지 않는다.

## 지금 구현된 것

- 실제 동작하는 AL → C++20 부트스트랩 컴파일러 (`compiler/alc.cpp`).
- 스칼라 타입 검사, 도메인 배열, 입출력, 조건/반복, 내장 함수, Debug/Release.
- 예제 6개와 실패 반례 데모, 1,027개 체크를 통과한 테스트 스위트.
- seed 기반 differential runner와 정수 배열 전용 counterexample shrinker (`tools/stress.py`).
- Rust 전용 IDE의 소스 (`studio/`): 편집, 단일 샘플, 출력 비교, 코드 변환, 릴리스 C++ 복사. Rust 툴체인이 없는 환경이라 빌드/실행은 미검증이다.

## Windows (PowerShell) 시작하기

64비트 GCC/MinGW-w64 또는 Clang, Python 3(테스트용), 최신 안정 Rust/Cargo(IDE용)를 설치하고 PATH에 등록한다. 압축을 푼 프로젝트 루트에서 아래 명령을 실행한다.

```powershell
New-Item -ItemType Directory -Force build
g++ -std=c++20 -O2 -Wall -Wextra compiler/alc.cpp -o build/alc.exe
.\build\alc.exe --version
.\build\alc.exe emit examples/sum.al --release -o build/sum.cpp
g++ -std=c++20 -O2 build/sum.cpp -o build/sum.exe
"5`n1 2 3 4 5" | .\build\sum.exe
python tests/test_compiler.py --alc build/alc.exe
```

출력: `15`. Debug로 변환할 때 `--debug`를 사용한다.

```powershell
cargo run --release -p al-studio
```

GUI 빌드와 실제 화면 테스트는 다음 검증 게이트다. `alc` 경로의 초기값은 `build/alc.exe`(존재하는 경우), C++ 컴파일러 초기값은 `g++`이다. 필요하면 IDE에서 절대 경로를 입력한다. GUI 첫 빌드에는 crates.io 의존성 다운로드가 필요할 수 있다.

## Linux / macOS

GCC 또는 Clang을 설치한 후:

```sh
make
build/alc emit examples/sum.al --release -o build/sum.cpp
g++ -std=c++20 -O2 build/sum.cpp -o build/sum
printf '5\n1 2 3 4 5\n' | build/sum
make test
cargo run --release -p al-studio
```

Linux GCC 14.2로 컴파일러 및 생성 코드의 테스트를 실행했다. Windows/macOS, Clang, Rust GUI 빌드는 검증하지 않았다. macOS는 설치한 컴파일러 이름에 맞춰 `make CXX=clang++` 등을 사용한다. Linux GUI 의존성은 eframe 0.32.0 문서(https://docs.rs/crate/eframe/0.32.0)를 참고한다.

## 첫 AL 코드

```text
read n, q: int
read a: int[1..=n]
p: int[0..=n] = 0
for i in indices(a):
    p[i] = p[i-1]+a[i]
repeat q:
    read l, r: int
    assert 1 <= l and l <= r and r <= n
    print p[r]-p[l-1]
```

`int[1..=n]`의 실제 인덱스는 1부터 n까지다. 별도의 1-based padding이 필요하지 않으며 `indices(a)`가 해당 도메인을 따른다. Debug는 잘못된 인덱스, 정수 오버플로 및 assert 실패를 AL 줄 번호로 진단한다. Release의 유효하지 않은 연산은 결과가 정의되지 않는다.

## Differential testing

의도적으로 틀린 `examples/stress_demo/buggy.al`은 최대 부분배열 합에서 모든 원소가 음수인 경우 오답을 출력한다. 이를 컴파일하고 seed 32에서 검사한다.

```sh
build/alc emit examples/stress_demo/buggy.al -o build/buggy.cpp
g++ -std=c++20 -O2 build/buggy.cpp -o build/buggy
python3 tools/stress.py --candidate build/buggy --oracle examples/stress_demo/oracle.py --generator examples/stress_demo/generator.py --seed 32 --trials 1 --shrink array --out build/counterexample
```

Windows에서는 실행 파일 경로를 `build/buggy.exe`로 바꾸고 `python`을 사용한다. 결과는 WA(종료 1)이며 원본 입력 `[−7, −11, −1]`을 `[−1]`로 줄인다. 원본과 축소 입력, seed, 정답/오답을 저장한다. 축소는 **첫 토큰 n, 이후 정확히 n개의 정수** 형식만 지원한다. 문제 제약을 만족하는 축소인지 사용자가 확인해야 한다. 로컬 신뢰 코드에만 사용하며 프로세스 트리 및 메모리 샌드박스는 미구현이다.

## Project files

- `AGENTS.md`, `CODEX_START.md`, `docs/HANDOFF.md` — Codex 개발 규칙, 시작 프롬프트, 현재 상태와 다음 스프린트.
- `docs/CPP_INTEGRATION.md`, `docs/GITHUB.md` — C++ 실행/혼합/JIT 설계, GitHub 연결 안내.
- `docs/ROADMAP.md` — 장기 기능, 단계별 계획 및 검증 게이트.
- `docs/SPEC.md` — 현재 v0.1 문법 및 실행 의미론.
- `docs/ARCHITECTURE.md` — 현재 구조와 차후 모듈 경계.
- `docs/TEST_REPORT.md` — 실제 검사 결과 및 제한.
- `compiler/` — 컴파일러.
- `studio/` — Rust GUI 초안.
- `examples/`, `tests/`, `tools/` — 실제 예제, 테스트와 스트레스 도구.

## 명확한 제한

초기 컴파일러를 C++20으로 작성한 것은 실행 검증을 위한 선택이며 IDE는 Rust로 구현한다. 함수/재귀, 문자열, 다차원 배열, 고급 자료구조, 모듈, 입력 스키마 및 구조적 축소 기능은 이후 단계다. 표준 라이브러리 및 1,000개 문제 검증은 아직 완료되지 않았다. 대회에서 생성 코드를 사용하는 것이 허용되는지는 해당 대회의 규정을 확인한다. AL 프로그램의 실행에는 GPT가 필요하지 않다.
