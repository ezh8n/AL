# ez의 C++20 도구 체인

Windows x64 Full은 **LLVM-MinGW 20261215 UCRT x86_64**를 사용한다. `ezc.exe`는 ez 소스를 C++20으로 변환한다. 번들 Clang과 LLD는 클라이언트 컴퓨터에서 네이티브 실행 파일을 만든다. 실행할 때 LLVM, JIT, Python, MSYS2, Visual Studio를 별도로 설치할 필요가 없다. [Studio](IDE_DESIGN.md)의 F5와 [CLI 작업](EXECUTION.md)이 이 경로를 공유한다.

## 선택 규칙과 수용 기준

Studio는 컴파일러를 직접 찾지 않는다. 사용자가 지정한 경로가 있으면 모든 관련 명령에 `--cxx PATH`를 붙인다. 자동으로 복원하면 그 옵션을 생략한다. CLI는 설정을 저장하지 않는다.

1. 명시된 컴파일러가 최우선이다. 존재하지 않거나 동작하지 않으면 다른 컴파일러로 바꾸지 않는다.
2. Windows에서는 실행 중인 `ezc.exe` 옆의 `toolchain/bin/clang++.exe`를 찾는다. 이 경로의 LLVM-MinGW에는 `-std=c++20 -static`을 사용한다. 일부만 설치되었으면 손상된 파일과 재설치 방법을 알린다.
3. 번들이 없는 Lite·개발 환경에서는 PATH의 절대 경로에서 `g++`, `clang++` 순으로 찾는다. 프로젝트의 같은 이름 실행 파일은 자동 실행하지 않는다.

`--cxx`에는 공백이 있는 경로도 인자 하나로 전달한다. 옵션을 포함한 명령문은 받지 않는다. 경로를 직접 지정하면 해당 파일을 신뢰한다. 이름만 지정하면 절대 PATH 항목을 검색한다. 자동 탐색은 현재 디렉터리와 작업에 넘긴 소스 폴더의 하위 경로를 피하며 별칭도 검사한다. 연결된 파일을 직접 지목하는 명시 선택은 사용자가 판단한다. PATH는 재작성하지 않는다. 선택한 후보에 문제가 생겼을 때 조용히 다른 컴파일러로 소스를 재빌드하지 않는다.

Windows에서는 [실행 파일 매니페스트](../compiler/ezc.manifest)로 [프로세스 UTF-8 코드 페이지](https://learn.microsoft.com/en-us/windows/apps/design/globalizing/use-utf8-code-page)를 요청한다. 이 기능은 Windows 10 1903 이상에서 사용할 수 있다. CLI는 실행 파일의 실제 위치를 `GetModuleFileNameW`로 읽고 자식 프로세스는 `CreateProcessW`로 시작한다. 설치 폴더는 읽기만 한다. 임시 소스·실행 파일은 사용자 임시 폴더 아래 작업마다 별도 디렉터리에 쓰고 작업 종료 시 정리한다. `build -o`와 내보내기는 사용자가 지정한 위치에 쓴다.

## 상태 확인과 복구

기본 설치 사용자는 명령을 실행할 필요가 없다. 아래는 CLI에서 같은 진단을 재현하는 예다.

```powershell
.\ezc.exe doctor
.\ezc.exe doctor --json
.\ezc.exe doctor --cxx "D:\C++ Tools\bin\g++.exe" --json
```

`doctor`는 프로젝트 코드를 읽지 않는다. 컴파일러의 `--version` 첫 줄을 읽은 뒤 C++20, `std::span`, `__int128`을 쓰는 [고정된 코드](../compiler/toolchain.hpp)를 사용자 임시 폴더에서 컴파일·링크·실행한다. 64비트 범위를 넘는 중간 합을 구해 복원한 값이 `15`인지 확인한다. 버전 조회와 실행은 각각 15초, 컴파일·링크는 120초, 단계별 표준 출력·오류 합은 64 KiB까지다. 실제 빌드 때마다 진단 프로그램을 추가로 컴파일하지 않는다. 순수 ez 문법 검사·제출 소스 생성·정적 분석과 이미 빌드한 프로그램 실행은 네이티브 컴파일러 없이도 가능하다.

|JSON 키|의미|
|---|---|
|`ok`|전체 성공이면 `true`와 종료 코드 0, 실패하면 `false`와 종료 코드 2|
|`source`|`explicit` 명시 선택, `bundled` 내장, `system` PATH, `none` 미발견|
|`path`, `bundled_path`|선택한 컴파일러와 Windows 내장 후보의 경로. 미발견·해당 없음은 빈 문자열일 수 있다.|
|`version`, `message`|버전 첫 줄과 성공 또는 실패 사유·복구 안내|
|`checks.version`|버전 조회 성공 여부|
|`checks.cpp20`, `checks.int128`|두 기능을 함께 사용하는 코드의 컴파일·링크 성공 여부. 둘 다 거짓이면 통합 검사가 완료되지 않았다는 뜻이다.|
|`checks.run`|생성된 프로그램이 정상 종료하고 정확한 값을 출력했는지 여부|

- **명시 경로 오류**. Studio의 사용자 지정 선택을 초기화한다. CLI에서는 `--cxx`를 생략한다. 다른 버전을 선택할 때에는 위 명령으로 먼저 확인할 수 있다.
- **번들 누락·손상**. 실행 파일 옆의 `toolchain.version` 표식 또는 `toolchain/`이 있으면 Full로 판단한다. 고정 버전의 드라이버·컴파일러·링커·필수 DLL·대표 헤더·정적 라이브러리·시작 오브젝트를 검사한다. 누락된 파일이 있으면 첫 경로를 표시한다. DLL을 개별 다운로드하거나 PATH를 바꾸지 말고 Full을 다시 설치하거나 Portable 전체를 새 폴더에 푼다. 표식과 폴더가 모두 없어지면 Lite와 구별할 수 없다.
- **버전 확인 뒤 실패**. 누락된 다른 헤더·라이브러리, DLL 로딩, 쓰기 권한, 필수 기능 미지원은 실제 검사 단계와 오류 출력을 확인한다. 이 검사는 전체 배포 파일의 무결성 대조를 대신하지 않는다. 지정한 외부 컴파일러의 재배포 DLL·지원 언어와 실행 파일의 독립성은 해당 도구 구성에 달려 있다.

## 후보 선택 근거

비교 단위는 Windows x64에서 요구하는 헤더·링커·런타임까지 포함하는 배포 구성이다. [Clang 도구 구성](https://clang.llvm.org/docs/Toolchain.html)에 따라 같은 프런트엔드를 쓰더라도 표준 라이브러리·대상 ABI·시작 코드가 달라질 수 있다.

|후보|ez 생성 코드와 C++20·128비트 정수|배포·정적 링크·유지보수|
|---|---|---|
|[LLVM-MinGW UCRT](https://github.com/mstorsjo/llvm-mingw)|Clang 23.1.8, libc++, LLD, mingw-w64를 함께 제공한다. x64에서 실제 통합 검사와 ez 소스로 확인한다.|단일 고정 배포본에서 필요한 Windows x64 범위를 취한다. 컴파일러 실행용 DLL은 함께 제공하고 풀이 프로그램에는 C++ 런타임을 정적으로 연결한다. Windows의 UCRT·시스템 DLL은 사용한다.|
|[MinGW-w64 GCC](https://www.mingw-w64.org/getting-started/msys2/)|기존 Windows 회귀 대상이다. GNU 계열 저지와 가까운 libstdc++ 환경이다. [128비트 정수 확장](https://gcc.gnu.org/onlinedocs/gcc/_005f_005fint128.html)은 대상에 따라 다르다.|[정적 링크](https://gcc.gnu.org/onlinedocs/gcc/Link-Options.html)를 사용할 수 있다. GCC, binutils, libstdc++, 스레드 라이브러리의 버전과 배포 조건을 함께 관리해야 한다.|
|Clang + libc++ + LLD 직접 조합|대상에 맞는 C++20 헤더·ABI와 128비트 정수 지원을 직접 확인해야 한다.|정적 라이브러리, Windows 대상 헤더와 CRT, 컴파일러 내장 라이브러리까지 별도로 조합하고 호환 버전을 관리해야 한다. 선택한 LLVM-MinGW가 이 조합을 제공한다.|
|[Zig C++](https://ziglang.org/download/0.10.0/release-notes.html)|`zig c++`와 libc++를 제공한다. 이번 고정 버전·대상에서 ez 필수 기능, 정적 링크와 회귀 통과는 미확인이다.|직접 실행 파일 하나를 호출하는 CLI와 달리 하위 명령을 처리해야 한다. 대상별 라이브러리 빌드와 캐시의 최초 실행 비용·쓰기 경로 검증이 추가된다.|

우선순위는 오프라인 재현성과 기존 명령·런타임의 호환성이다. 컴파일 속도, 생성 코드의 실행 시간, 배포 크기는 대상과 포함 파일에 따라 다르다. 네 후보의 동일 조건 실측 순위는 없다. LLVM-MinGW를 가장 빠르거나 작다고 단정하지 않는다. [기존 실행 성능 측정](BENCHMARKS.md)과 [Windows 배포 측정](DISTRIBUTION.md)은 대상 및 빌드 옵션이 달라 직접 비교할 수 없다.

LLVM의 [Apache 2.0 및 LLVM 예외](https://llvm.org/LICENSE.txt)는 mingw-w64 등 모든 동봉 구성 요소에 일괄 적용되지 않는다. GCC 대안의 [런타임 예외](https://www.gnu.org/licenses/gcc-exception-3.1.html)와 컴파일러 자체의 재배포 의무도 구별한다. 정식 배포 구성과 고지 범위는 [라이선스](LICENSES.md)를 따른다. 각 대안의 배포를 선택할 때에는 의존 구성 요소별 고지·소스 제공 조건을 다시 확인한다.

온라인 저지에 제출할 때에는 [내보내기](CPP_INTEGRATION.md)로 만든 독립 C++20 파일을 쓴다. GNU 전용 헤더·확장과 특정 표준 라이브러리의 동작에 의존하는 팀 코드는 실제 저지에 맞는 컴파일러로 별도 확인한다. Windows 실행 성공만으로 온라인 AC를 보장하지 않는다.

## 개발자 회귀 검사

```powershell
python tests/test_toolchain.py --ezc build/ezc.exe --cxx g++ --bundle "D:\ez Studio\toolchain"
```

[검사 코드](../tests/test_toolchain.py)는 임시 설치본을 만들고 개발 도구가 PATH에 없는 자식 환경에서 한글·공백·그리스 문자를 포함한 설치·임시·프로젝트 폴더를 사용한다. 명시 선택, 자동 복원, 필수 DLL 누락, 프로젝트의 가짜 컴파일러, ez와 C++20 빌드, 번들을 치운 뒤 생성된 실행 파일의 단독 실행을 확인한다. `--bundle`을 생략하면 Windows의 실제 번들 검사는 건너뛴다. `--cxx`를 생략하면 시스템 컴파일러가 없어도 된다. 자식 환경을 제한하는 이 테스트로 운영체제에 개발 도구가 설치되지 않았거나 네트워크가 차단되었다고 판단할 수 없다.
