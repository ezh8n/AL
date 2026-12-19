# Windows x64에 ez 0.9.0 설치하기

처음 쓰는 경우 **ez-Setup-x64.exe**를 권장한다. 설치에 필요한 파일과 C++20 컴파일러가 모두 들어 있다. 설치와 샘플 실행에 인터넷, Python, MSYS2, Visual Studio가 필요 없다.

|받은 파일|시작 방법|풀이 빌드에 쓰는 도구|
|---|---|---|
|`ez-Setup-x64.exe`|실행 후 시작 메뉴에서 **ez Studio** 열기|내장 LLVM-MinGW|
|`ez-Portable-x64.zip`|새 폴더에 모두 풀고 `ez-studio.exe` 실행|내장 LLVM-MinGW|
|`ez-Lite-x64.zip`|새 폴더에 모두 풀고 `ez-studio.exe` 실행|외부 C++20 컴파일러|
|`ez-CLI-x64.zip`|모두 풀고 해당 폴더에서 PowerShell로 `.\ezc.exe --version` 실행|외부 C++20 컴파일러|

## 설치 위치 고르기

설치 프로그램은 현재 사용자 계정에 설치한다. 설치 경로는 4~145자로 지정한다. 기본 위치는 `%LOCALAPPDATA%\Programs\ez Studio`다. 다른 폴더를 고를 때는 쓰기 가능한 빈 폴더를 사용한다. 시작 메뉴 바로가기가 만들어지며, 바탕화면 바로가기와 `.ez` 파일 연결은 선택할 수 있다.

Portable은 압축 파일 안에서 바로 실행하지 말고 폴더 전체를 꺼낸다. `ez-studio.exe`, `ezc.exe`, `toolchain.version`과 `toolchain` 폴더를 함께 둔다. 설치 위치와 별도로 개인 프로젝트를 보관한다.

## 첫 풀이 실행과 저장

1. 파일을 지정하지 않고 Studio를 처음 열면 연습용 `main.ez`가 보인다. **F5**를 누른다. [합계 예제](../templates/main.ez)가 [기본 입력](../templates/sample.in)의 정수 다섯 개를 더한다. **Output**에 `15`와 `AC`가 나오면 성공이다.
2. **Ctrl+S**로 저장한다. 기본 연습 폴더는 `%LOCALAPPDATA%\EZ Studio\Practice`다. 기존 세션이 열렸다면 **Ctrl+N → ez**로 새 이름의 예제를 만들 수 있다. **C++20**도 같은 합계 문제로 시작한다. 기존 샘플이 남아 있으면 아래 입력을 넣고 **Compare expected output**을 켜서 기대값을 `15`로 맞춘다.

   ```text
   5
   1 2 3 4 5
   ```

3. **Ctrl+P**로 파일이나 작업 폴더를 연다. 예제를 수정할 때는 `examples` 아래의 원하는 폴더를 작업 폴더로 복사한다. [LIS 점화식](../examples/m8/lis.ez)을 열고 **Complexity → Static only**를 누르면 `tails`를 선택한 근거가 나온다. [샘플](../examples/m8/lis.in)의 정답은 `4`다. [두 행 계산](../examples/m8/rows.ez)과 비교하려면 [DP 안내](DP.md)를 참고한다.
4. **Ctrl+Shift+E → Save .cpp**로 제출 파일을 저장하거나 **Ctrl+Shift+B**로 실행 파일을 만든다. 작업 폴더의 `.ez-export`에 각각 `submission.cpp`와 `solution.exe`가 생긴다. 같은 이름이 있으면 번호가 붙는다.

## F5가 실패할 때

먼저 **Tools → Check toolchain**을 누른다. 성공하면 **Toolchain ready**와 컴파일러 경로·버전이 표시된다. PowerShell에서는 `ezc.exe`가 있는 폴더에서 `.\ezc.exe doctor --json`으로 같은 검사를 실행한다. 진단은 작은 검사 프로그램을 컴파일하고 실행한다.

|증상|확인할 사항|
|---|---|
|이전에 지정한 경로가 사라졌다|**Tools → Restore automatic**으로 ezc와 C++20 경로를 초기화하고 다시 진단한다.|
|Full에서 실행 파일이나 DLL을 찾지 못한다|Studio를 닫고 같은 설치 위치에 설치 프로그램을 다시 실행한다. Portable은 새 폴더에 전체 압축을 다시 푼다.|
|Lite 또는 CLI에서 컴파일러를 찾지 못한다|C++20과 `__int128`을 지원하는 Windows x64 도구를 준비한다. **Tools → C++20**에 신뢰하는 실행 파일의 절대 경로를 넣거나 CLI에서 `.\ezc.exe doctor --json --cxx "C:\msys64\mingw64\bin\g++.exe"`처럼 실제 위치를 지정한다.|
|진단은 통과했는데 `WA`가 나온다|선택한 샘플의 입력과 기대값을 다시 확인한다. 새 소스를 열어도 기존 샘플이 유지될 수 있다.|
|저장이나 내보내기가 실패한다|작업 폴더와 사용자 임시 폴더의 쓰기 권한 및 여유 공간을 확인한다.|

명시한 경로가 최우선이다. 자동 선택은 내장 도구가 있으면 이를 사용하고, 없는 경우 시스템 PATH에서 `g++`와 `clang++` 순으로 찾는다. MSYS2의 기본 폴더를 자동 검색하거나 시스템 PATH를 바꾸지 않는다. [도구 선택과 진단](TOOLCHAIN.md)에서 자세한 조건을 확인할 수 있다.

## 업데이트와 제거

설치본은 Studio를 닫고 기존 설치 위치에 다시 설치한다. 제거는 Windows의 **설치된 앱** 또는 설치 폴더의 `Uninstall.exe`에서 시작한다. 사용자 작업 폴더와 설정은 유지된다. Portable은 새 폴더에 새 버전을 풀고 기존 작업 폴더를 연다.

[Studio 단축키와 실행 방법](IDE_DESIGN.md) · [배포 파일 구성과 빌드](DISTRIBUTION.md) · [검사 기록](TEST_REPORT.md)
