# Windows 배포본의 권리 고지

ez 자체의 공개 라이선스는 저장소 소유자가 결정한다. 이 문서는 포함된 외부 구성 요소의 출처와 고지 위치를 설명한다. 외부 프로젝트의 이용 조건으로 ez 코드의 복제·배포 권한을 정하지 않는다. 공개 릴리스 전에는 실제 산출물과 아래 고지, 소스 제공 내역, 프로젝트 자체의 배포 권한을 함께 검토한다.

## 모든 배포판

`licenses/cli/`에는 ezc를 빌드한 MSYS2 설치에서 GCC 런타임, MinGW-w64 CRT, winpthreads와 libwinpthread 고지를 복사한다. [GCC Runtime Library Exception 3.1](https://www.gnu.org/licenses/gcc-exception-3.1.html)의 대상 런타임과 빌드 과정에 대한 조건을 확인한다. `gcc-libs/COPYING3`와 `COPYING.RUNTIME`을 함께 유지한다. GCC 컴파일러 자체는 넣지 않는다. 도구를 교체하면 해당 설치본의 고지와 예외 적용 여부를 다시 확인한다.

## Studio 포함 배포판

`licenses/studio/`에 Rust 표준 라이브러리의 `COPYRIGHT-library.html`과 라이선스 모음, `THIRD-PARTY.txt`를 넣는다. [Cargo metadata](https://doc.rust-lang.org/cargo/commands/cargo-metadata.html)를 Windows MSVC 대상으로 실행해 잠금 파일의 패키지명·버전·라이선스 식·저자·원문 파일을 모은다. 빌드 의존성 등 실제 링크 범위보다 넓을 수 있다. epaint 기본 글꼴의 별도 고지도 포함한다. 고지 수집에 실패한 항목은 배포 전에 검토한다.

## Full 설치본과 Portable

- [LLVM-MinGW 20261215](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261215)의 Windows x64 UCRT 구성에서 필요한 파일을 변경 없이 선별한다. `toolchain/LICENSE.TXT`와 `licenses/toolchain/`에 [LLVM의 라이선스와 예외](https://llvm.org/LICENSE.txt), Clang·LLD·compiler-rt·libc++·libc++abi·libunwind·OpenMP별 고지를 포함한다. 각 디렉터리와 파일 안에 별도 조건이 있으면 함께 적용한다.
- [컴파일러 실행 래퍼](https://github.com/mstorsjo/llvm-mingw/blob/20261215/wrappers/clang-target-wrapper.c)의 저작권·허가 문구와 빌드 스크립트를 보존하기 위해 `llvm-mingw-20261215.tar.gz` 소스를 동봉한다. 같은 버전의 [MinGW-w64 빌드 설정](https://github.com/mstorsjo/llvm-mingw/blob/20261215/build-mingw-w64.sh)이 지정한 커밋은 `6bbf64ca2c67b4571e8bd46024f6cdfe2f9c4875`다.
- MinGW-w64에는 [기본 조건](https://github.com/mingw-w64/mingw-w64/blob/6bbf64ca2c67b4571e8bd46024f6cdfe2f9c4875/COPYING) 외에도 파일별로 다른 조건이 있다. Windows 헤더 중 일부에는 [LGPL 2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html) 등이 적용된다. 해당 소스를 확인할 수 있도록 `licenses/toolchain/`에 같은 커밋의 MinGW-w64 전체 원본 압축 파일, `LGPL-2.1.txt`, CRT·winpthreads·winstorecompat 등 `COPYING*`을 넣는다. 이 파일들은 컴파일 때 실행하지 않는다.
- BusyBox, GNU Make, Python, LLDB, gendef, widl은 포함하지 않는다. 앱에서 컴파일러를 호출할 때 시스템 개발 도구의 실행 파일을 복사하지 않는다. 도구를 추가하면 필요한 고지와 소스 제공 조건을 별도로 검토한다.

## 설치 프로그램

[NSIS 3.11](https://sourceforge.net/projects/nsis/files/NSIS%203/3.11/)로 만들고 zlib 압축을 선택한다. [NSIS 라이선스](https://nsis.sourceforge.io/License) 원문을 `licenses/NSIS-COPYING.txt`에 보관한다. NSIS 개발 키트와 패키지 빌드 도구는 설치하지 않는다.

빌드 단계에서 고정한 자료의 SHA-256과 공식 URL은 저장소의 `scripts/get-windows-tools.ps1`에 있다. 버전이 바뀌면 원본 해시, 라이선스, 소스 커밋과 패키지 내부 파일을 함께 갱신한다. 이 고지 목록만으로 외부 배포의 모든 법적 조건을 충족했다고 단정할 수 없다.
