# Windows x64 의존성

## 실행하는 사람

Full 설치본과 Full Portable은 Windows x64에서 예제 편집부터 C++20 빌드와 로컬 실행까지 필요한 파일을 함께 제공한다. 설치 후 핵심 경로에는 인터넷, Git, Python, Rust, MSYS2, Visual Studio와 별도의 C++ 개발 환경이 필요 없다. Lite와 CLI에서 네이티브 빌드를 하려면 사용자가 선택하거나 시스템에 설치된 호환 컴파일러가 있어야 한다.

|작업|어떤 구성 요소를 사용하는가|
|---|---|
|편집, 프로젝트와 설정 복구|`ez-studio.exe`, Windows 창·그래픽·사용자 파일 시스템|
|순수 ez 검사, 입력 검증·생성, 정적 비용 분석|`ezc.exe`의 프런트엔드와 분석기|
|순수 ez의 C++20 소스 생성|`ezc.exe`의 ez2cpp와 내장 런타임 코드|
|혼합 ez와 독립 C++의 검사·내보내기|ezc와 선택한 C++ 도구가 원문·헤더와 서명 또는 링크를 확인한다.|
|F5, 실행 파일 생성, 채점, 축소, 계약·추적, 동적 비용 분석|Studio에서 ezc를 호출한다. ezc가 C++20 컴파일러와 풀이를 자식 프로세스로 관리한다. 선택한 정답기와 판정기도 실행 대상이다.|
|로컬 대화형 실행|ezc가 풀이와 판정기의 프로세스를 관리한다. 기본 제공 프로토콜은 별도 스크립트 실행기를 요구하지 않는다.|

외부 라이브러리, 별도 DLL 또는 스크립트 실행기를 필요로 하는 사용자 코드는 그 의존성을 갖춰야 한다. 저장소의 이전 Python 도구와 벤치마크는 별도 개발·검증 경로다.

## 설치할 파일과 링크 방식

- `ez-studio.exe`는 Rust의 Windows MSVC 대상을 사용하고 [CRT 정적 링크 옵션](https://doc.rust-lang.org/reference/linkage.html#static-and-dynamic-c-runtimes)을 켠다. `ezc.exe`는 x64 MinGW-w64 GCC의 `-static`으로 링크한다. [빌드 스크립트](../scripts/build-release.ps1)는 CLI의 UTF-8 [응용 프로그램 매니페스트](../compiler/ezc.manifest)를 리소스로 삽입한다. [Microsoft의 프로세스별 UTF-8 설정](https://learn.microsoft.com/en-us/windows/apps/design/globalizing/use-utf8-code-page)은 Windows 10 1903 이상이 기준이다. 실제 검사한 Windows 버전은 [검사 기록](TEST_REPORT.md)을 따른다.
- Full 구성은 실행 파일 옆의 `toolchain.version`과 `toolchain/bin/clang++.exe`를 함께 둔다. `clang-23.exe`, `ld.lld.exe`, 대상 설정 파일, `libLLVM-23.dll`, `libclang-cpp.dll`, `libc++.dll`, `libunwind.dll` 등이 같은 도구 폴더에 들어간다. 이 DLL들은 컴파일러와 링커가 사용하는 파일이므로 완성한 풀이가 별도로 요구하는지와 구별한다.
- `toolchain/include`에는 libc++와 Windows 헤더, `lib/clang/23`에는 Clang 전용 헤더와 x64 런타임, `x86_64-w64-mingw32/lib`에는 시작 오브젝트와 정적·가져오기 라이브러리가 있다. [수집 스크립트](../scripts/get-windows-tools.ps1)는 고정한 공식 배포본에서 이 구성을 뽑고 파일과 고지를 검사한다.
- [도구 선택 코드](../compiler/toolchain.hpp)는 번들로 컴파일할 때 `-std=c++20 -static`을 지정한다. 다른 컴파일러를 선택한 경우에는 그 도구의 링크 방식과 추가 의존성을 확인한다. Windows 자체의 시스템 DLL은 남는다. [Universal CRT](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment)는 Windows 10 이상에서 운영체제 구성 요소다.
- 앱과 도구는 설치 위치 기준으로 찾는다. 설정·작업 파일과 원본 프로젝트는 별도 위치에 둔다. 컴파일러만 복사하거나 `toolchain`의 일부를 제거하면 헤더·링커·DLL이 부족할 수 있다. Full 설치본으로 같은 위치에 다시 설치하거나 Portable 전체를 새 폴더에 푼다.

자세한 진단은 [도구 선택과 복구](TOOLCHAIN.md)를 참고한다. `ezc doctor --json`은 도구의 버전과 필수 파일을 확인하고 C++20 헤더·`__int128`을 쓰는 짧은 프로그램을 컴파일하고 실행해 본다. 이 진단은 사용자 코드의 모든 외부 의존성을 보증하지 않는다.

## DLL 확인 범위

0.9.0용 Windows x64 빌드 두 개와 배포용 도구로 `-std=c++20 -O2 -static`을 적용한 [C++ 템플릿](../templates/main.cpp)의 PE 가져오기 표를 `llvm-readobj --coff-imports`로 확인했다. 아래는 직접 가져온 이름을 대소문자 구별 없이 묶은 결과다.

|대상|직접 참조한 Windows 구성 요소|
|---|---|
|`ezc.exe`|`KERNEL32.dll`, `msvcrt.dll`|
|`ez-studio.exe`|`kernel32`, `shlwapi`, `api-ms-win-core-synch-l1-2-0`, `user32`, `gdi32`, `advapi32`, `shell32`, `uiautomationcore`, `oleaut32`, `ole32`, `bcryptprimitives`, `opengl32`, `imm32`, `dwmapi`, `uxtheme`, `ntdll`|
|C++ 템플릿의 실행 파일|`KERNEL32.dll`과 `api-ms-win-crt-*` 계열|

이 세 파일의 직접 참조에서 `VCRUNTIME*`, `MSVCP*`, `libstdc++`, `libgcc`, `libwinpthread`, `libc++` 배포 DLL은 발견되지 않았다. 실행 중에 동적으로 여는 라이브러리, 그래픽 드라이버 및 임의의 사용자 코드까지 확인한 결과로 확대하지 않는다.

## 패키지를 만드는 사람

[배포 스크립트](DISTRIBUTION.md)는 PowerShell 7.2 이상, MSYS2의 x64 GCC·windres·라이선스 파일, Rust와 Cargo의 Windows MSVC 대상, rust-docs, Windows SDK와 링크 도구를 사용한다. 첫 실행에서 Windows의 curl과 .NET ZIP 지원을 이용해 고정한 도구와 고지 자료를 준비한다. [NSIS 개발 키트](https://sourceforge.net/projects/nsis/files/NSIS%203/3.11/)는 임시 빌드 폴더에만 푼다. 캐시와 Cargo 의존성이 있으면 `-Offline`으로 같은 절차를 실행할 수 있다.

번들, DLL, 링크 옵션을 변경할 때에는 [외부 구성 요소의 조건](LICENSES.md)을 다시 확인하고, 실행 파일과 도구의 실제 가져오기 목록 및 외부 개발 도구를 찾을 수 없는 환경에서의 실행을 함께 점검한다. 개발 PC에서 PATH를 제한한 시험과 개발 도구가 설치되지 않은 Windows 가상 머신 시험은 구분해 기록한다.

## 배포본별 교차 확인

[선택 검사](../scripts/test-editions.ps1)는 Full에 GCC가 있는 PATH를 제공해 내장 도구가 우선하는지 확인한다. `--cxx`로 외부 GCC를 지정한 뒤 Lite·CLI의 자동 탐색과 샘플도 실행한다. 마지막으로 격리한 불완전한 사본에서 LLVM DLL 누락과 복구 안내를 확인하고 시스템 도구가 없는 CLI에서 진단을 확인한다. [전체 검사 기록](TEST_REPORT.md)에는 실행한 배포본과 제한 사항을 남긴다.
