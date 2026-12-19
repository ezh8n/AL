# AL 0.1.1 검사 기록 · 2026-12-19

## 환경과 원본

- 로컬은 Windows 11 Home x64 10.0.26300, Intel Core Ultra 5 125H, GCC 15.2.0 (MSYS2 MinGW64, x86_64-w64-mingw32), Python 3.12.10, Rust/Cargo 1.91.1 (x86_64-pc-windows-msvc), Git 2.45.1이다. MSVC 호스트는 Rust 앱에 해당한다. AL의 생성 C++은 GCC로 빌드했다.
- 원본 `AL-Codex-20261219.zip`의 SHA-256은 `3D348722C7937CC0792F6A14FF6824445757ACD2344C2917BD5F055086D937D8`이다. 첫 커밋 `79ff7c8`의 31개 파일이 압축 파일의 원본과 일치했다. 기존 예제·테스트·Studio 소스와 Python 도구는 바이트 단위로 유지했다.
- 과거 Linux GCC 14.2.0에서 1,027건 및 교차 검사를 통과했다는 기록은 `git show 79ff7c8:docs/TEST_REPORT.md`로 확인할 수 있다. 이번 Windows 재실행과 구분한다. 원격 CI, Linux·macOS, Clang은 이번에 실행하지 않았다.

## 컴파일러 재현

원본 별도 작업 사본과 수정본에서 각각 빌드했다. Windows의 현재 PowerShell 세션에서만 기존 MSYS2 도구 경로를 추가했다. `make` 대신 동일한 GCC 및 Python 명령을 사용했다.

```powershell
$env:Path = "C:\msys64\mingw64\bin;" + $env:Path
New-Item -ItemType Directory -Force build | Out-Null
g++ -std=c++20 -O2 -Wall -Wextra compiler/alc.cpp -o build/alc.exe
.\build\alc.exe --version
python tests/test_compiler.py --alc build/alc.exe
python tests/test_cpp_oracle.py --alc build/alc.exe
```

|검사|0.1.0 원본|0.1.1 개발판|
|---|---|---|
|부트스트랩 빌드와 버전|통과|통과|
|기존 컴파일러 검사|1,027/1,027 통과|1,027/1,027 통과|
|C++ oracle과 비교|Debug 10 + Release 10 통과|Debug 10 + Release 10 통과|
|seed 32 의도적 WA와 축소 후 재생|통과|통과|
|[두 문제 형식 로컬 입력](../benchmarks/pilot.py)|5/5|5/5|

원본 첫 시도에서는 prefix 실행이 2초를 넘겼고 교차 검사의 생성기가 seed 1에서 TLE였다. 다음 시도에서는 g++ 하위 작업이 60초를 넘겼고 교차 검사 중 기대한 반례 메타데이터를 찾지 못했다. Rust 의존성 빌드 작업과 겹쳤으나 원인을 따로 입증하지 않았다. Rust 단위 검사 종료 후 같은 원본으로 재실행했다. 원본 테스트의 시드·검사 횟수·제한 시간은 바꾸지 않았다.

개발판 첫 전체 검사에서도 Debug sum 실행이 2초를 넘겨 중단됐다. 교차 검사와 새 검사를 마친 뒤 기존 컴파일러 검사만 단독 실행하자 1,027건이 통과했다. 테스트 도중의 시간 초과는 재현 환경의 관측값으로 남기며, 대회 문제의 시간 제한 판정으로 해석하지 않는다.

기존 1,027건은 시드 비교 1,000건, 정상 사례 10건, Debug 오류 7건과 컴파일 오류 10건으로 구성된다. 난수 생성기가 두 프로필에서 순차 진행하므로 같은 입력의 프로필 간 대조는 별도 검사에 추가했다. 교차 검사는 최대 부분배열 합을 독립적인 O(n²) C++ 구현으로 검사한다. 의도적 오답은 `[-7, -11, -1]`에서 `[-1]`로 축소되며 후보 출력은 0, 기준 출력은 −1이다.

## M1 회귀

원본에서 임시 소스의 상대 표기만 바꾼 `-o`가 원본을 C++로 바꾸고도 0으로 종료했다. `12x`는 12를 읽고 성공했으며 `-09223372036854775808`은 허용되지 않았다. 기존의 유효 입력은 그대로 유지하고 세 동작을 [규범](SPEC.md)에 맞췄다.

|명령|검사 내용|결과|
|---|---|---|
|`python tests/test_cli.py --alc build/alc.exe`|경로 별칭, 하드 링크, 기존 파일 보존, 잘못된 출력, 성공 경로|5개 테스트 통과, 건너뜀 없음|
|`python tests/test_numbers.py --alc build/alc.exe`|리터럴 진단 3건, 프로필별 유효 5건·잘못된 토큰 13건|39건 통과|
|`python tests/test_export.py --alc build/alc.exe`|단언 제거와 타입 검사, 의존성, 재생성, 빈 폴더 빌드, 동일한 난수 입력 20쌍의 독립 계산|통과. 최소 예제 8개를 `-fsyntax-only`로 각각 확인|

## 제출 파일 크기

`python benchmarks/pilot.py --alc build/alc.exe`를 각 버전에 대해 실행했다. 원본에는 이 스크립트가 없으므로 개발판에서 `--alc`에 원본 실행 파일 경로를 지정했다. 같은 예제와 플랫폼에서 생성된 Release 파일의 실제 바이트 수다. 줄바꿈 차이가 있는 플랫폼에서는 달라질 수 있다.

|예제|0.1.0|0.1.1|
|---|---:|---:|
|gcd|2,948|1,207|
|kadane|3,280|1,908|
|multi_case|3,188|1,986|
|negative_domain|3,076|2,201|
|prefix|3,588|2,414|
|sum|2,835|1,700|
|합계|18,915|11,416|

7,499바이트(39.6%) 감소했다. 이 측정은 제출 소스 길이에 한정된다. 작성 토큰, 실행 시간, 최대 메모리, 작성·디버깅 시간, Nim·손작성 C++와의 성능 비교, 전체 26개 문제의 판정과 온라인 AC는 미측정이다. [검증 계획](BENCHMARKS.md)을 참조한다.

## Rust

최초 `cargo check --workspace --offline`은 eframe 패키지가 캐시에 없어 실패했다. 의존성을 확보한 뒤 원본에서 `cargo check --workspace`와 `cargo test --workspace --offline`을 통과했다. Rust 1.91.1과 호환되는 버전을 우선하도록 Cargo의 `CARGO_RESOLVER_INCOMPATIBLE_RUST_VERSIONS=fallback`을 사용했다. 생성한 `Cargo.lock`을 프로젝트에 반영하고 다음 명령을 실행했다.

```powershell
cargo check --workspace -j 2 --offline --locked
cargo test --workspace -j 2 --offline --locked
cargo build -p al-studio --offline --locked -j 1
```

세 명령이 모두 성공했다. 단위 테스트는 공백 비교 1건이다. 실제 창에서 편집·저장·샘플 실행·복사를 조작해 보지는 않았다. 이미 준비된 캐시에서의 오프라인 빌드 결과이며, 인터넷 차단 상태의 새 설치나 전체 GUI 작업 흐름 검증은 남아 있다.
