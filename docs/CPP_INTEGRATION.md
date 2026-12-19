# AL2CPP와 C++ 개발 환경

## 실행 경로와 상태

**M1의 우선순위는 AL2CPP의 안정화다.** AL2CPP는 `alc emit`에서 AL 프로그램을 자체 완결적인 C++20 소스로 변환하는 백엔드다. C++ 컴파일러가 실행 파일을 만드는 과정과 JIT가 대화형 조각을 실행하는 과정은 각각 독립적이다. M1에서는 새 JIT 의존성이나 혼합 문법을 도입하지 않는다.

|경로|처리|단계|
|---|---|---|
|AL AOT|`alc emit` → 단일 C++20 파일 → GCC/Clang 계열 → 실행 파일|현행 CLI, M1 안정화|
|독립 C++ AOT|직접 작성한 `.cpp` → 같은 네이티브 도구 체인|현재 외부 컴파일·stress 비교 가능. M3 공통 실행기와 M4 독립 모드, M5 화면 연결|
|AL과 C++ 혼합|명시한 래퍼·로컬 헤더·블록을 한 번역 단위에 조립|M4 설계|
|C++ JIT|Clang-Repl 기반 별도 프로세스에서 증분 실행|M9 설계 결정, 연동·동작 미검증|

현재 `python tests/test_cpp_oracle.py --alc build/alc.exe`는 Windows에서 독립 C++ 정답기와 AL 생성물을 실제 AOT 빌드하여 비교한다. Linux에서는 실행 파일의 `.exe`를 뺀다. 진행 상황과 한계는 [STATUS](STATUS.md)를 따른다.

## M1 단일 파일의 검증 기준

`alc emit examples/prefix.al --release -o submission.cpp`를 실행한다. 파일 하나만 다른 빈 디렉터리로 옮겨 `g++ -std=c++20 -O2 submission.cpp -o solution`으로 빌드한다. C++ 표준 헤더와 문서화한 `__int128`과 정수 오버플로 내장 함수 확장만 허용한다. 입력·배열 생성 등의 필수 검사는 남기되 사용하지 않는 연산·디버그 단언·추적·생성기·IDE·GPT 의존성을 넣지 않는다. 결과는 같은 소스·프로필에서 경로와 무관하게 재현되어야 한다. [명세](SPEC.md)의 출력 경로 보호를 우선한다.

생성 전 원본 위치와 타입을 검사하고, 프로필에서 실제로 참조하는 도우미 함수와 그 의존성을 결정적 순서로 출력한다. [내보내기 회귀](../tests/test_export.py)와 [교차 비교](../tests/test_cpp_oracle.py)는 서로 다른 질문을 확인한다. 전자는 산출물의 재현성과 독립성을, 후자는 풀이의 결과와 반례 재생을 확인한다. 상세 경계는 [아키텍처](ARCHITECTURE.md)에 둔다.

## M3–M5 공통 빌드와 실행 계획

Rust 실행기는 GUI 없는 CLI와 같은 요청을 사용한다. `BuildRequest`는 언어, 소스 스냅샷, 도구 경로와 버전, 인자 배열, 프로젝트 루트와 프로필을 가진다. AL 번역과 네이티브 빌드는 별도 단계다. C++ 모드는 번역을 건너뛰고 원래 파일의 상대 include 기준을 유지한다. 자식 프로그램에는 셸 문자열을 전달하지 않는다.

`RunRequest`는 빌드한 산출물과 입력 바이트, 시간·출력 제한, 취소 토큰, 선택 판정기를 묶는다. 빌드 시간을 풀이 시간에서 제외한다. 의존 헤더·옵션·컴파일러 변경을 추적하기 전에는 장기 캐시를 두지 않는다. [판정 규칙](VERIFICATION.md)에 따라 원본 바이트, 종료 상태와 판정을 보존한다. 두 언어에서 같은 입력의 정상 실행·불일치·컴파일 실패·0이 아닌 종료·시간 제한·출력 제한·취소와 정리를 확인한다.

### 교차 검증과 반례 축소

- M3에서는 AL2CPP 산출물과 독립 C++ 정답기를 동일한 입력 바이트로 실행한다. 후보와 정답기의 역할은 설정으로 지정한다. 빌드는 구성마다 한 번만 하고 사례별 실행은 새 프로세스에서 시작한다.
- M4에서는 독립 C++과 혼합 프로젝트에도 같은 절차를 적용한다. 팀노트 헤더가 바뀌면 영향을 받는 조합을 다시 빌드한다. 후보와 정답기가 같은 팀노트 구현을 공유하면 그 사실을 표시하고 작은 전수 풀이도 함께 둔다.
- M5의 Rust 기반 [AL Studio](IDE_DESIGN.md)는 문제별 작업 공간의 AL·C++ 편집기에서 같은 사례, 팀노트, Stress Lab, 반례 탐색기를 연다. 선택한 소스와 헤더의 버전, 입력과 정답기, 시드, 비교 규칙, 축소 예산을 CLI와 공유한다.
- 불일치가 발생하면 [검증 규약](VERIFICATION.md)에 따라 입력 제약과 실패 조건을 유지하며 줄인다. 정답기의 실패와 후보의 오답을 구분한다. 기존 Kadane 사례의 시드 32를 이용해 원본과 축소본을 양쪽 실행 경로에서 재생한다. 새 JIT 세션이나 과거 편집 상태가 이 결과에 영향을 줄 수 없어야 한다.

## M4 명시적 상호운용

아래는 **미지원 예시**다. 코드 블록과 헤더는 각각 독립적으로 도입하며 래퍼에 공개된 이름만 AL에서 사용할 수 있게 한다.

```text
import cpp "teamnote/hld.hpp"
cpp {
    std::int64_t parent_of(std::int64_t v) { return team::parent(v); }
}
extern cpp fn parent_of(v: int) -> int
```

1. `int`와 `bool`을 `std::int64_t`와 `bool` 값으로 전달한다. 오버로드는 래퍼가 해결하며 반환형과 인수를 생성된 번역 단위에서 검사한다. 예외는 래퍼 안에서 처리한다.
2. 읽기 전용 배열은 연속 뷰와 논리 하한·길이로 넘긴다. 소유권은 AL 호출자에게 있고 뷰는 호출 뒤 저장할 수 없다. 명시된 가변 뷰는 동일 저장소의 별칭과 재할당을 제한한다. `std::vector` 변환에 복사가 필요하면 크기와 비용을 표시한다.
3. STL·템플릿은 래퍼 안에서 구체화하고 C++ 클래스·임의 참조·수명 자동 추론을 첫 범위에서 제외한다. 원시 블록의 문자열·주석·중괄호를 C++ 경계로 처리해야 하며 내부 연산에 AL Debug 보장을 적용하지 않는다.
4. 프로젝트 루트에 등록한 헤더만 오프라인으로 해석한다. 번들에는 허용된 로컬 의존성을 순서대로 펼치고 표준 include를 유지한다. 중복 가드와 조건부 매크로 의미를 보존할 수 없거나 파일이 누락되면 위치를 진단하고 내보내기를 중단한다. 라이선스와 출처를 기록한다.

수용 사례는 숫자 래퍼, 빈 뷰, 음수·1 기반 인덱스, DSU/HLD 팀노트, 중복 include, 잘못된 시그니처와 단독 재빌드다. 같은 입력의 순수 AL·혼합·독립 C++ 출력을 비교한다.

## M9 선택형 C++ JIT 결정

**첫 연동 엔진은 Clang-Repl로 선정한다.** LLVM 본류에서 제공하는 증분 컴파일 경로와 별도 작업자에 연결할 수 있는 `clangInterpreter` API가 요구에 맞는다. Cling의 ROOT 전용 기능을 AL의 필수 조건으로 삼을 이유는 작다. [ROOT의 두 프로젝트 관계 설명](https://root.cern/blog/cling-in-llvm/)과 [Clang-Repl의 처리 과정](https://clang.llvm.org/docs/ClangRepl.html)을 근거로 한 설계 결정이다. 두 엔진을 이 프로젝트에서 설치하거나 실행해 비교한 결과는 없다.

### 후보 비교

|평가 항목|Clang-Repl|Cling|
|---|---|---|
|엔진과 용도|[Clang 문서](https://clang.llvm.org/docs/ClangRepl.html)는 C++ 조각을 증분 파싱하고 LLVM IR로 변환해 JIT 실행하는 과정, 값 회수, 선언 재사용과 `%undo`를 설명한다.|[CERN의 Cling](https://root.cern/cling/)은 Clang·LLVM 기반 대화형 C++ 실행과 메타 명령을 제공한다. ROOT와의 통합 경험이 있다.|
|Windows|[MSYS2 CLANG64 패키지](https://packages.msys2.org/packages/mingw-w64-clang-x86_64-clang?repo=clang64)에 `clang-repl.exe`가 있다. [LLVM의 Windows 이슈](https://github.com/llvm/llvm-project/issues/213568)에는 MSVC 런타임·STL 기호와 COFF 관련 실패 사례가 보고됐다. 동일 환경에서 재시험한다.|[Windows 빌드 설정](https://github.com/root-project/cling/blob/master/CMakeLists.txt)과 [conda-forge win-64 배포 사례](https://anaconda.org/channels/conda-forge/packages/cling/files)가 있다. [패키지 빌드 설정](https://github.com/conda-forge/cling-feedstock/blob/main/recipe/meta.yaml)에는 Windows 심벌 내보내기 패치와 전용 Clang 의존성이 있다.|
|패키징과 유지보수|설치된 호환 엔진을 재사용하는 경우가 가장 단순하다. 직접 배포하면 LLVM·Clang 버전, 리소스 헤더, C++ 표준 라이브러리와 JIT 런타임의 조합을 관리한다. 라이브러리 API를 쓰는 작업자는 지원 버전별로 다시 빌드하고 시험한다.|[공식 빌드 지침](https://github.com/root-project/cling)은 별도 `cling-latest` LLVM 브랜치와 Cling의 조합을 사용한다. 직접 유지하면 LLVM 버전 갱신 때 그 조합과 추가 패치도 검증해야 한다.|
|라이선스 검토|[LLVM 라이선스](https://llvm.org/LICENSE.txt)는 Apache 2.0과 LLVM 예외를 명시한다. 선택한 바이너리, 동봉 헤더와 런타임의 고지·재배포 조건을 각각 확인한다.|[Cling 라이선스](https://github.com/root-project/cling/blob/master/LICENSE.TXT)는 UI/NCSAOSL 또는 LGPL 선택지를 명시한다. 선택한 조건과 함께 LLVM·Clang과 별도 구성 요소의 조건도 확인한다.|

표의 Windows 자료는 배포·빌드 사례다. 실제 지원은 아래 검증을 통과한 OS·아키텍처·엔진·표준 라이브러리 조합에만 부여한다. JIT의 MSVC 호환성은 AL2CPP의 `__int128`을 받는 컴파일러 지원 범위와 별개다. 라이선스는 고정한 버전의 파일에서 재확인하고, 외부 배포는 소유자 승인 후에만 진행한다.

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

MSYS2의 세 패키지에는 JIT 밖의 도구가 들어 있고 CRT, 표준 라이브러리, 헤더 등 추가 의존성이 있다. 별도 `llvm` 패키지는 해당 `clang`의 선택 의존성으로 표시된다. Cling의 다운로드 크기에는 전용 `clangdev` 등 별도 의존성이 빠져 있다. 따라서 두 수치의 비율로 엔진 크기나 우열을 판단할 수 없다. **AL 기본 설치에서 JIT 때문에 추가할 LLVM 구성 요소의 목표는 0개다.** 선택 설치의 실제 추가 용량은 아직 측정하지 않았다.

### 작업자 경계와 채택 시험

1. **기능 확인** — 사용자가 지정한 로컬 설치에서 엔진 버전, 대상 ABI, 표준 라이브러리와 리소스 경로를 확인한다. 기본 설치와 AOT 경로는 엔진 탐색 실패에도 동작해야 한다. 자동 다운로드를 하지 않는다. 엔진이 없으면 JIT를 비활성화하고 독립 C++ 빌드·실행을 별도 선택지로 둔다.
2. **독립 세션** — Rust UI와 CLI가 버전 있는 요청을 별도 작업자 프로세스에 보낸다. 세션 ID·세대·요청 ID, 조각과 입력 바이트, 제한을 명시한다. 제어 채널과 사용자 표준 입출력을 분리해 결과 값·진단·원시 출력·종료 이유를 구분한다. 선언·식·짧은 함수 호출을 지원 대상으로 두며 완전한 `main` 프로그램은 AOT로 실행한다. 초기에는 신뢰하는 로컬 코드만 허용한다.
3. **호환성** — Windows x64와 Linux x64를 별도로 시험한다. Windows에서는 MinGW 계열과 MSVC 계열을 구분해 표준 헤더·런타임을 혼용하지 않는다. C++20 모드 확인, `std::vector` 정렬, `std::span`, 두 조각에 걸친 함수 호출, 템플릿, 팀노트 헤더, 한글·공백 경로, 구문 오류 후 정상 요청, 중복 선언·재정의의 처리 결과를 기록한다. 단순 산술 성공만으로 STL 지원을 발표하지 않는다.
4. **취소와 복구** — 무한 루프, 출력 초과, 비정상 종료, 편집 중 취소를 시험한다. 초기화는 작업자를 종료하고 새 프로세스로 시작한다. 이전 선언이 사라지고 늦은 응답과 자식 프로세스가 남지 않는지 검사한다. 입력 이력 재실행은 부작용이 있을 수 있으므로 명시적으로 선택한 경우에만 한다.
5. **비용과 판정** — 동일한 빈 환경과 C++ 개발 도구가 설치된 환경에서 각각 다운로드 바이트, 설치 전후 디스크 증가량, 작업자 시작과 첫 요청, 후속 요청 지연의 중앙값·p95, 최대 메모리를 측정한다. 동일한 헤더·함수·입력을 사용하고 버전과 횟수를 기록한다. 채점, 교차 비교와 제출 성능은 항상 새 AOT 프로세스에서 측정한다.

필수 STL·세션 복구·프로세스 종료 시험이 실패하면 해당 조합의 JIT 제공을 보류하고 재현 자료를 남긴다. Cling은 같은 조건으로 재평가할 대안이다. 엔진을 변경할 때는 호환성, 실제 설치 용량, 갱신 작업량과 선택 근거를 별도 결정 기록에 남긴다.
