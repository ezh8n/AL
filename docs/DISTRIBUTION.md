# Windows x64 배포본 만들기

## 로컬 Windows 11과 독립 VM

설치형과 Portable에는 LLVM-MinGW, Lite에는 외부 도구를 사용하는 Studio와 CLI, CLI판에는 명령줄 도구를 넣었다. [로컬 배포 크기](../benchmarks/results/axes-sizes.json)와 [SHA-256](../benchmarks/results/axes-sha256.txt)으로 같은 버전의 다른 빌드와 구분한다. 로컬 설치 프로그램은 101,827,038바이트, Portable은 107,106,951바이트다. 세 ZIP의 5,656개 항목을 검사했다. ezc와 Studio가 든 압축 파일의 바이너리는 각각 원래 빌드와 동일하며 Portable의 도구 파일도 네이티브 회귀에 사용한 파일과 일치한다. 배포물은 서명되지 않은 개발판이다. [로컬 컴파일러](../benchmarks/results/axes-rust.json)와 같은 폴더에 넣은 Studio의 SHA-256은 `1afc74b5cffe28f93693affda7d8d62299a6a1a90000dd4a95bc7fe520f3ef24`다.

[배포 워크플로](../.github/workflows/windows-distribution.yml)는 사용자에게 제공할 파일을 모두 만든 뒤 테스트 전용 Studio를 별도 아티팩트로 만든다. 설치 프로그램과 계측 프로그램은 각각 빌드 작업에서 전달한 SHA-256과 일치해야 한다. 일반 사용자 VM에서는 기본 설치와 복원을 원본으로 확인한 뒤 설치된 ezc와 계측 프로그램을 사용한다. [GUI 검사](../benchmarks/m5_gui.ps1)는 편집 이벤트를 테스트 창에만 넣는다. 내보낸 실행 파일은 별도 폴더에서 실행해 15를 확인한다. 화면 자료 9개와 마지막 PASS를 확인하고 편집 응답 표본이 60개 이상이며 실행 중 표본을 포함하는지 검사한다. 95백분위 기준은 50ms 이하다.

로컬에서 배포용 Rust 빌드 캐시를 공유하려면 다음 명령을 실행한다. 배포용 실행 파일은 먼저 별도의 폴더에 보관한다. 계측 프로그램을 배포하지 않는다.

```powershell
$env:RUSTFLAGS = '-C target-feature=+crt-static'
./benchmarks/m5_gui.ps1 -WindowsMsvc -Offline -CleanPath -TargetDir build/cargo-release -Ezc 'C:\ez\ezc.exe'
```

## 일반 사용자로 설치하고 창을 복원하는 검사

[Windows 배포 작업](https://github.com/ezh8n/ez/actions/runs/50631060123)에서 dcca806을 빌드한 뒤 별도 VM 두 대가 같은 [설치 파일](https://github.com/ezh8n/ez/actions/runs/50631060123/artifacts/17367898746)을 받았다. 보관 기간은 7일이다. [원격 기록](../benchmarks/results/axes-vm.json)의 설치 파일 SHA-256은 `75a669731cf5e21ccfdc20c046c268985ce40d08c2df4da9714b80eb9166ba7a`다. 두 작업 모두 빌드 작업에서 따로 전달한 매니페스트 지문과 설치 파일 지문을 대조했다.

| 별도 작업 | 실제로 확인한 범위 |
|---|---|
| [install](https://github.com/ezh8n/ez/actions/runs/50631060123/job/156231758261) | 기존 격리 설치 검사. 네 종류의 파일을 확인하고 번들 Clang 23.1.8로 네이티브 실행 파일을 세 번 빌드했다. 1,001·482·498ms였다. |
| [desktop](https://github.com/ezh8n/ez/actions/runs/50631060123/job/156231758297) | 새 계정과 대화형 세션에서 기본 설치 13,607ms, 예제 빌드 및 실행 745ms, 첫 창 885ms, 복원 창 409ms였다. 한 번씩 측정했다. |

[실행 준비](../scripts/test-desktop.ps1)는 지정된 GitHub 호스팅 VM과 main 브랜치에서만 동작한다. 임시 계정으로 새 프로필을 로드하고 검사 후 계정을 제거한다. [일반 사용자 검사](../scripts/test-desktop-user.ps1)에서 Administrators 그룹의 구성원이 아님과 권한이 상승되지 않았음을 모두 확인한다. `/S`로 기본 위치에 설치해 현재 사용자의 제거 등록, 시작 메뉴 바로가기 대상, 시스템 경로만 남겼을 때 번들 컴파일러의 결과 15를 확인한다.

Studio는 한글 경로의 프로젝트로 시작한다. 실제 응답하는 창의 제목과 핸들을 확인해 정상 종료하고 활성 파일과 세션을 읽는다. 관리 대상 템플릿을 손상시킨 뒤 재설치로 복구하고 인자 없이 다시 실행한다. 동일한 프로젝트와 파일이 열린 채 세션이 다시 저장돼야 한다. 제거하면 프로그램·바로가기·등록이 사라지고 프로젝트·세션의 해시가 유지돼야 한다.

### Windows 렌더러

[첫 시도](https://github.com/ezh8n/ez/actions/runs/50630109145/job/156228726015)는 설치와 번들 컴파일을 통과한 뒤 첫 창이 열리기 전에 종료 코드 1을 반환했다. Windows에서 기본 렌더러를 DX12로 설정해 호환 GPU와 소프트웨어 어댑터를 사용할 수 있게 했다. 새 VM에서는 두 번 모두 `Dx12/Cpu`가 기록됐다. `EZ_STUDIO_RENDERER=glow`는 이전 OpenGL 경로를 선택하고, `software`는 CPU 어댑터만 허용한다. `EZ_STUDIO_RENDERER_DIAGNOSTICS=1`은 초기화된 장치 종류만 표준 오류에 쓴다. 장치 초기화 후의 실패를 자동으로 재시도하지 않는다.

서버는 Windows Server 2022 Datacenter 10.0.20348의 호스팅 이미지다. 계정이 새로 생성됐고 PATH를 제한했지만 이미지에 개발 도구가 설치되어 있으며 네트워크에 연결돼 있다. Windows 11의 개발 도구 없는 오프라인 VM과 설치 마법사의 수동 버튼 조작은 이 결과의 범위에서 제외한다.

## cd9df53 개발판과 독립된 Windows 설치 작업

[로컬 배포본](../benchmarks/results/future-sizes.json)은 ezc와 Studio 0.9.0 빌드다. [파일별 SHA-256](../benchmarks/results/future-sha256.txt)으로 구별한다. 설치형 100,187,615바이트와 Portable 105,410,256바이트는 LLVM-MinGW를 포함한다. Lite 5,064,080바이트와 CLI 1,422,963바이트는 사용자의 컴파일러를 찾는다. Windows 11에서 오프라인 캐시로 만든 ezc의 SHA-256은 `f92d3515d4c47dc10b92c35347fa9f6b9d6c0161d9d3b0b2c97d154e43342606`이다. ZIP 세 개의 모든 항목과 ezc 지문을 대조했다. 패키지 내부 문서는 빌드 시점의 사본이다.

[Windows 배포 워크플로](../.github/workflows/windows-distribution.yml)는 수동으로 실행하거나 main에서 배포 스크립트 변경으로 실행한다. 첫 작업에서 Windows x64용 ezc·Studio를 빌드하고 네 배포본을 생성한다. Lite·CLI의 외부 도구 사용과 Full의 번들 우선, 불완전한 설치 및 컴파일러 부재를 검사한다. 두 번째 작업은 별도 Windows 인스턴스에서 시험 스크립트와 전달된 아티팩트만 사용한다. 체크섬 파일 자체의 지문은 첫 작업의 출력에서 따로 받는다.

[검사 스크립트](../scripts/test-vm.ps1)는 다섯 파일의 이름, 지문과 배포본 네 개의 크기를 확인한다. `/ISOLATED`로 설치한 뒤 한글 경로, 손상된 템플릿 복구, 사용자 파일 보존을 검사한다. 시스템 경로만 남긴 뒤 번들 Clang으로 ez와 C++를 빌드하고 검증·축소·재생·스트레스·추적·프로파일·로컬 대화·제출 코드를 확인한다. 창을 열지 않는 작업에서는 세션 파일 대신 식별용 파일을 남겨 보존만 검사한다. 일반 Windows 데스크톱에서 같은 시험을 실행할 때는 `test-distribution.ps1`의 기본 창 검사를 유지한다.

[로컬 Windows 11 설치 시험](../benchmarks/results/future-distribution.json)은 일반 사용자로 창 응답, 초기 세션 저장, 독립 실행 파일, 번들 C++ 및 ez 혼합 실행, 재설치와 제거를 확인했다. 설치형 3,644ms, Portable 2,912ms에 첫 창이 열렸다. 같은 예제 빌드는 9,948ms·6,754ms·6,509ms가 걸렸다. 부하가 있는 상태의 기능 시험으로 기록한다. 템플릿 복구와 사용자 프로젝트 보존도 별도로 확인했다.

[검사 기록](TEST_REPORT.md)에 판본 선택 검사에서 발생한 실패와 재검사를 기록했다. 외부 도구를 사용한 Lite·CLI의 실행과 번들 도구 손상·외부 도구 부재의 진단을 확인했다.

### 독립 VM에서 실행한 결과

[40c8d40의 두 작업](https://github.com/ezh8n/ez/actions/runs/50621802142)이 모두 성공했다. [설치 기록](../benchmarks/results/future-vm.json)은 GitHub 호스팅, 별도 install 작업, `Virtual Machine` 모델, 하이퍼바이저 존재와 Windows Server 2022 Datacenter 10.0.20348 x64를 확인한다. 패키지를 빌드하는 도구나 작업 디렉터리는 전달하지 않았다. 번들 Clang 23.1.8로 동일 예제를 세 번 컴파일하는 데 1,025ms·518ms·486ms가 걸렸다.

- 원격 작업은 관리자 권한으로 실행했다. 도구가 사전 설치된 호스팅 이미지이며 네트워크를 차단하지 않았다. 세션 보존은 표식 파일로 검증했다. 일반 사용자 등록, 시작 메뉴, 새 Windows 데스크톱의 그래픽 동작은 이 결과로 판단할 수 없다.
- [VM에서 사용한 아티팩트](https://github.com/ezh8n/ez/actions/runs/50621802142/artifacts/17364423315)는 GitHub에서 7일간 보관하도록 설정했다. VM 설치본은 100,200,687바이트다. 로컬 배포본과 같은 컴파일러 소스지만 빌드 도구와 패키징 시점이 다르다. VM 기록의 SHA-256은 해당 원격 아티팩트에만 적용한다.

### 빌드 재현성

첫 [빌드 경로 오류](https://github.com/ezh8n/ez/actions/runs/50620266275)는 검색된 GCC 세 경로가 하나의 실행 파일명으로 합쳐진 문제였다. `-MingwBin`을 명시하면 해당 파일을 사용한다. 다음 [고지 수집 실패](https://github.com/ezh8n/ez/actions/runs/50620579206)는 GCC 16의 런타임 패키지 분리 때문이었다. 이제 구형과 분리형의 설치 경로 모두에서 필수 파일을 먼저 검사한다. [세 번째 실행](https://github.com/ezh8n/ez/actions/runs/50621080807)은 GNU 호스트에 연결하지 못했다. 배포에 쓰던 [LGPL 원문](../installer/LGPL-2.1.txt)을 소스에 포함하고 기존 고정 지문을 유지했다. 이 세 실행은 설치 시험에 진입하지 않았다.

## 후속판 4049ad9

[해시 목록](../benchmarks/results/next-sha256.txt)과 [용량](../benchmarks/results/next-sizes.json)은 같은 소스로 만든 네 가지 배포본에 대응한다. 설치형(100,169,089바이트)과 Portable(105,389,248바이트)은 LLVM-MinGW와 함께 제공한다. Lite(5,043,072바이트)와 CLI(1,401,955바이트)는 네이티브 빌드에 외부 도구가 필요하다.

저장된 의존성으로 Windows x64 Release를 빌드했다. 포장과 검사를 분리해 배포 경로의 [번들 검사](../benchmarks/results/next-native.json), [기존 실행 파일 대조](../benchmarks/results/next-windows.json), [Studio 동선](TEST_REPORT.md)을 따로 수행했다. 네이티브 빌드 33회에는 외부 C++ 도구가 검색되지 않도록 시스템 PATH만 사용했다. 배포판 내부 문서는 빌드 시점의 사본이다. 이번 결과는 새 가상 머신 또는 네트워크를 차단한 상태의 시험을 포함하지 않는다.

[격리한 설치 시험](../benchmarks/results/next-distribution.json)은 Windows 11 x64 일반 사용자로 설치·재설치·제거, 설정과 프로젝트 보존, 한글 경로와 Portable 실행을 검사했다. 설치형 첫 창 1,698ms, Portable 첫 창 5,019ms를 기록했다. 동일한 예제를 세 번 컴파일하는 데 각 11,046ms, 6,404ms, 5,314ms가 걸렸다. 이 시험은 실행 결과와 파일 보존을 검사하며 이 시간을 속도 목표의 통과 근거로 사용하지 않는다.

## 합성 개편판 9d5e44f

[파일 지문](../benchmarks/results/composition-sha256.txt), [용량](../benchmarks/results/composition-sizes.json),
[실행 기록](../benchmarks/results/composition-distribution.json)을 함께 확인한다.
Windows x64 설치본은 100,074,275바이트, Portable은 105,292,351바이트다.
두 패키지는 Studio와 LLVM-MinGW Clang 23.1.8을 포함한다. Lite 4,946,175바이트와
CLI 1,365,271바이트는 네이티브 빌드에 별도 C++ 도구가 필요하다.

`scripts/build-release.ps1 -Offline`으로 저장한 의존성을 사용해 새 작업 디렉터리에서 빌드했다.
시스템 PATH만 남긴 일반 사용자 환경에서 설치본 창이 1,580ms, Portable 창이 1,487ms에 열렸다.
같은 예제 세 번의 컴파일은 4,001ms, 2,993ms, 2,853ms였다. 한글·Ω 경로, 재설치, 템플릿 복구,
세션·프로젝트 보존, 부분 설치와 컴파일러 부재, verify·stress·재생·추적·프로파일·로컬 대화와
제출 코드의 독립 실행을 검사했다. [새 네이티브 검사](../benchmarks/results/composition-native.json)는
23개 사례를 28회 빌드한다. 이 결과는 독립 VM, 네트워크 차단 또는 모든 Windows 버전의 증거가 아니다.
패키지 안의 안내는 포장 시점의 스냅샷이다. 최신 측정은 이 저장소의 표와 지문에 남긴다.

## 2026-12-20 · 재귀와 DP 확장판

[최종 파일 지문](../benchmarks/results/follow-sha256.txt)과 [배포 검사](../benchmarks/results/follow-distribution.json)를 함께 확인한다. ezc 0.9.0은 호환 번호다. Windows x64 설치본은 100,005,498바이트, Portable은 105,208,532바이트다. 둘 다 Studio와 LLVM-MinGW Clang 23.1.8을 포함한다. Lite 4,862,356바이트와 CLI 1,298,769바이트는 네이티브 빌드에 별도 C++ 도구가 필요하다.

관리자 권한 없이 시스템 경로만 남긴 환경에서 한글과 Ω 경로 설치, 설치형과 Portable 창 열기, 재설치, 템플릿 복구, 제거 뒤 세션과 프로젝트 보존을 확인했다. 설치형 창은 2,750ms, Portable 창은 1,588ms에 열렸다. [신규 예제 10개](../benchmarks/results/follow-native.json)를 15회 빌드하고 5개는 두 실행 계획의 출력을 대조했다. [일반 GUI와 재시작 검사](STUDIO.md)는 별도 폴더에서 진행했다.

오프라인 빌드에 준비해 둔 도구 캐시를 사용했다. 완전히 새 OS와 차단된 네트워크는 확인하지 않았다. 설치 파일은 서명되지 않은 개발판이다. 패키지의 배포 안내는 빌드 시점의 사본이어서 최종 수치는 이 문서와 함께 제공한 검사 기록을 우선한다.

## 이전 개발판 34cc2e8

[Windows 11 배포 검사](../benchmarks/results/m20-distribution.json)와 [파일별 SHA-256](../benchmarks/results/m20-sha256.txt)을 함께 확인한다. 호환 번호 0.9.0을 유지한다. NSIS 설치본은 99,873,149바이트, Portable은 105,061,159바이트다. Lite와 CLI는 각각 4,714,983바이트와 1,196,148바이트이며 네이티브 컴파일에 별도 도구가 필요하다.

일반 사용자 권한과 시스템 경로만 남긴 PATH에서 번들 LLVM-MinGW Clang 23.1.8로 검사했다. 한글과 Ω가 든 별도 폴더에서 설치, 창 열기, 재설치, 템플릿 복구, 제거 후 프로젝트와 세션 보존을 확인했다. 첫 창은 설치형 1,624ms, Portable 2,026ms였다. 누락된 컴파일러·DLL 진단과 명시한 도구 경로도 확인했다. [추가 전략 검사](../benchmarks/results/m20-native.json) 및 [Studio 측정](STUDIO.md)은 같은 앱을 사용했다.

오프라인 옵션을 썼지만 네트워크를 물리적으로 끊거나 새 가상 머신에서 검증하지 않았다. 서명된 정식 배포본으로 간주하지 않는다.

일반 사용자는 **ez-Setup-x64.exe**를 실행한다. 기본 경로는 `%LOCALAPPDATA%\Programs\ez Studio`다. 설치 위치를 바꾸거나 바탕화면 바로가기와 .ez 연결을 선택할 수 있다. Full 설치본과 Portable은 필요한 C++20 컴파일러까지 포함한다. 압축을 푼 경우 `ez-studio.exe`를 실행하고 처음 열리는 예제에서 F5를 누른다. 샘플 합계는 15다.

|파일|내용|대상|
|---|---|---|
|`ez-Setup-x64.exe`|Studio, ezc, Windows x64용 LLVM-MinGW, 예제·템플릿·고지, 바로가기와 제거 프로그램|기본 오프라인 설치|
|`ez-Portable-x64.zip`|같은 Full 구성의 파일을 ZIP 루트에 배치|설치 없이 폴더째 이동|
|`ez-Lite-x64.zip`|Studio와 ezc, 예제·템플릿·고지|호환 C++20 도구가 이미 있는 환경|
|`ez-CLI-x64.zip`|ezc, 예제·템플릿·고지|명령행에서 별도 C++20 도구 사용|

Portable은 새 빈 폴더에 전부 푼다. `toolchain.version`과 `toolchain`은 `ezc.exe` 옆에 함께 둔다. 사용자 프로젝트는 설치 폴더 밖에 보관한다. 설치본 업데이트는 기존 설치 위치에 다시 실행한다. 제거는 Windows 설치된 앱 또는 설치 폴더의 `Uninstall.exe`에서 시작한다. 제거기는 설치 파일 목록만 삭제하고 사용자 작업 폴더와 설정은 유지한다.

## 개발자용 단일 명령

Windows x64 PowerShell 7.2 이상에서 저장소 루트 기준으로 실행한다.

```powershell
pwsh -File scripts/build-release.ps1
```

빌드 개발 환경에는 MSYS2 MINGW64의 GCC·windres와 라이선스 파일, Rust MSVC 대상·rust-docs, MSVC 링크 도구·Windows SDK, 첫 빌드의 공식 다운로드 접근이 필요하다. 이 요구 사항은 배포 파일을 만드는 개발자에게 적용된다. 이미 컴파일한 두 실행 파일에서 패키지만 만들려면 다음을 사용한다.

```powershell
pwsh -File scripts/package-windows.ps1 -BinaryDir build/release -DistributionDir build/dist
```

패키징은 GCC 및 Cargo 캐시의 실제 라이선스를 수집하므로 실행 파일을 만든 환경에서 진행한다. 기본 캐시는 `build/downloads`, 임시 조립 경로는 `build/packaging`이다. `-CacheDir`, `-WorkDir`, `-DistributionDir`로 변경할 수 있다. 필요한 Cargo 패키지와 공식 압축 파일이 캐시에 있으면 `-Offline`을 쓸 수 있다. `-SkipTests`는 설치·기능 검사를 별도로 수행할 때 사용한다. 패키징 자체는 구성과 체크섬, 내장 컴파일러의 정적 링크와 실행을 확인한다.

## 배포 도구와 재현성

[NSIS 3.11](https://sourceforge.net/projects/nsis/files/NSIS%203/3.11/)은 포터블 컴파일러, Unicode 경로, 사용자별 설치와 [무인 실행](https://nsis.sourceforge.io/Docs/Chapter3.html)을 한 스크립트에 구성할 수 있어 채택했다. [Inno Setup](https://jrsoftware.org/isinfo.php)은 설치·제거와 업데이트를 관리하는 마법사를 지원한다. [WiX](https://docs.firegiant.com/wix/)는 MSI 기반 관리 배포를 설계할 때 검토할 수 있다. 이번 구성은 별도 도구 설치 없이 빌드 폴더에서 NSIS를 실행하고 네트워크가 필요 없는 단일 EXE를 만든다.

- 공식 [LLVM-MinGW 20261215](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261215) UCRT x64 ZIP의 크기는 190,743,735바이트다. SHA-256은 `3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797`이다.
- `scripts/get-windows-tools.ps1`은 고정 URL과 SHA-256으로 압축 파일과 고지문을 검사한다. 캐시도 매번 확인하며 값이 다르면 중단한다. x64에 필요한 컴파일러, 링커, 표준 헤더·라이브러리, 런타임 DLL을 선별한다. 현재 `toolchain/`의 5,203개 파일 합계는 337,904,731바이트다. 별도 `licenses/`의 원본 소스와 고지는 이 수치에 포함하지 않는다.
- `sizes.json`의 `packages`는 각 배포 파일의 실제 크기다. `full_unpacked_bytes`는 Full Portable 원본 파일 크기의 합이며 `toolchain_bytes`는 내장 도구 폴더만 합산한다. 파일 시스템의 실제 할당량, 설치 제거기와 사용자 데이터는 별도다. `SHA256SUMS.txt`는 배포 파일 네 개와 크기 기록의 해시를 담는다. 이 해시는 코드 서명을 대신하지 않는다.

## 검증과 공개 범위

```powershell
pwsh -File scripts/test-installer.ps1 -DistributionDir build/dist
pwsh -File scripts/test-distribution.ps1 -DistributionDir build/dist
```

설치 시험은 `/S /ISOLATED /D=절대경로`로 새 임시 경로에 설치하고 같은 폴더에 다시 설치한 뒤 제거한다. `/D=`는 명령행 맨 끝에 둔다. 격리 모드는 사용자별 레지스트리, 파일 연결, 바로가기와 앱 자동 실행을 건너뛴다. 재설치에서 패키지 파일의 복원과 사용자 파일 보존을 점검한다. 이 시험은 다른 이전 버전에서의 마이그레이션이나 깨끗한 가상 머신, 일반 설치 UI 검증까지 대신하지 않는다.

GitHub Actions의 `windows-distribution.yml`은 수동 빌드에서 검증한 패키지를 워크플로 아티팩트로만 보관한다. 대형 도구·빌드 결과는 소스 이력에 추가하지 않는다. 공개 릴리스 게시, 코드 서명, 공개 라이선스 채택은 별도 결정이다. 실제 검증 범위는 저장소의 `docs/TEST_REPORT.md`, 외부 구성 요소의 조건은 패키지 안의 `licenses/LICENSES.md`를 확인한다.
