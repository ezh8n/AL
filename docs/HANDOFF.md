# 다음 작업 · M6 알고리즘 계약과 상태 추적

[현재 지원 범위](STATUS.md) · [회귀 기준](TEST_REPORT.md) · [단계별 완료 조건](ROADMAP.md) · [검증 설계](VERIFICATION.md) · [화면 설계](IDE_DESIGN.md)

## 이어받는 기준선

**ez 0.6.0**에서 M5 Windows Studio를 구현했다. ez 소스 확장자는 `.ez` 하나다. `ezc`와 ez Studio는 순수 ez, 독립 C++20, 혼합 풀이에 같은 빌드·판정 경로를 사용한다. GitHub 프로젝트 이름은 `ezh8n/ez`다.

|M5에서 유지할 동작|구현과 확인 방법|
|---|---|
|문제별 파일과 헤더|[작업 공간](../studio/src/workspace.rs)은 미저장 탭을 실행 사본에 덮어쓰고 상대 경로를 유지한다. 외부 변경 충돌, 저장·재시작과 복원된 편집 내용을 확인한다.|
|샘플과 채점|[실행기](../studio/src/runner.rs)가 `run`·`verify`·`stress`·`replay`의 JSON과 종료 상태를 읽는다. 동일한 입력과 프로필로 CLI의 판정, 정답기·사용자 판정기, 공유 헤더 표시를 대조한다.|
|취소와 편집|[작업 관리](../studio/src/client.rs)에서 이전 편집 상태의 결과를 폐기한다. [프로세스 관리](../studio/src/process.rs)에서 취소 시 자손 정리를 확인한다. UI 스레드에서 빌드·실행 완료를 기다리지 않는다.|
|반례와 제출|`.ez-cases/`의 원본·축소본을 현재 풀이로 재생한다. 저장된 명령은 실행하지 않는다. Release 결과는 `.ez-export/`의 새 파일에 저장하고 다른 폴더에서 단독 빌드한다.|

Windows에서 [README](../README.md)에 따라 `ezc.exe`를 만들고 `cargo build --release --locked -p ez-studio`로 앱을 빌드한다. 두 실행 파일을 같은 폴더에 둔다. 실제 연동 검사는 `EZ_M5_EZC`에 컴파일러 절대 경로를 지정한다. 로컬 Cargo 캐시가 준비되면 저장소 루트에서 아래 명령을 실행한다.

```powershell
$env:EZ_M5_EZC = (Resolve-Path .\build\ezc.exe).Path
cargo test --workspace --locked --offline
cargo test --locked --offline -p ez-studio runner::tests::native_engine_sample_and_export -- --ignored
.\benchmarks\m5_gui.ps1 -Ezc build/ezc.exe -Offline
```

[Windows GUI 검사](../benchmarks/m5_gui.ps1)는 별도 세션과 임시 프로젝트를 사용한다. 기준 환경에서 1만 행 문서를 편집할 때 입력 수신부터 다음 프레임까지의 p95가 50ms 이하임을 확인했다. 실행 도중 편집한 표본도 포함한다. 측정 환경과 기록은 [검사 보고서](TEST_REPORT.md)를 따른다.

## M6 구현 제안

현재 `ezc replay`는 저장된 입력 두 개로 풀이를 다시 실행한다. M6에서는 기록된 변경을 따라 특정 시점의 자료구조와 변수 상태를 복원하는 기능을 추가한다. 아래 항목은 앞으로 정할 계약과 수용 사례다.

1. **검사 근거를 정의한다.** [검증 설계](VERIFICATION.md)에 따라 정적 증명, 실행 중 확인한 조건, 유한 테스트를 구분한다. 근거가 부족한 정적 판단은 `unknown`으로, 실행하지 않은 검사는 미실행으로 기록한다. 계약 ID와 소스 위치를 진단에 연결한다.
2. **작은 위반 사례부터 고정한다.** 이분 탐색의 구간 감소와 루프 불변식을 후보로 삼는다. 정상 종료, `continue`, `break`, 조기 반환에서 검사 시점을 정한다. 세그먼트 트리는 양쪽 항등원과 결합법칙이 깨지는 예를 별도로 준비한다.
3. **버전이 있는 추적 형식을 설계한다.** [IR](IR_DESIGN.md)의 소스 위치, 객체 ID, 관측점과 키, 변경 전후 값을 사용한다. 스냅샷에서 변경 이력을 적용한 결과와 직접 실행한 상태를 대조한다. 기록 예산을 소진하면 잘린 지점을 명시한다.
4. **두 실행의 첫 차이를 찾는다.** 예를 들어 최대 부분배열 합의 각 접두사 처리 직후 값을 비교한다. 두 풀이의 관측점을 맞추고 처음 달라진 뒤 다시 같아지는 입력까지 검사한다. 대응할 수 없는 지점과 잘린 로그를 구분해 Studio에 표시한다.
5. **제출 비용을 확인한다.** Release 파일에서 추적 이벤트와 버퍼가 모두 빠지는지 검사한다. 동일 입력으로 추적 활성·비활성 시 실행 시간과 메모리를 비교하고 [측정 규약](BENCHMARKS.md)에 맞춰 기록한다.

## 보존할 경계

- M4의 [자료구조](STDLIB.md)는 점 갱신까지 지원한다. C++은 신뢰하는 코드와 명시적 서명, 1차원 뷰를 사용한다. 선택형 JIT는 M9 과제다.
- 자동 축소는 명시된 [일곱 입력 형태](SHRINKING.md)와 재확인할 수 있는 WA에 한정한다. 입력 생성은 [ProblemSpec](PROBLEM_SPEC.md)의 스칼라와 배열 제약을 따른다.
- [실행기](EXECUTION.md)의 프로세스 제한은 보안 격리를 보장하지 않는다. Windows Job과 Linux 메모리의 집계 범위를 구분한다.
