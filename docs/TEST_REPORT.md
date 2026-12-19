# ez Core 0.5.0 · M4 검사 기록

2026-12-19 로컬 검증. 기준선은 `5a30f51`이다. [M3](TEST_REPORT_0.4.0.md) · [M2](TEST_REPORT_0.3.0.md) · [M1](TEST_REPORT_0.2.0.md) 기록과 이전의 원시 측정을 보존했다. 최종 컴파일러 소스는 `f2d7063`이다.

## 단계별 변경과 검증

|단계|진행 결과|
|---|---|
|기준선 · `eaafd9b`|M3 원본 GCC의 `make test test-cross`를 실행한 후 [ADR 0008](adr/0008-mixed-ps.md)과 [M4 계약](M4_API.md)을 작성했다.|
|독립 C++20 · `429dabd`|[세 확장자와 헤더](../tests/test_native.py), 공통 빌드, `verify`와 CLI 파일 보호를 GCC로 검사했다.|
|외부 서명 · `8768dbf`|[블록·주석·가드 검사](../tests/test_cpp_source.cpp), [스칼라·뷰·STL과 거부 사례 15건](../tests/test_interop.py)을 실행했다. 기존 재귀·위치·실행기·사례 저장도 검사했다.|
|혼합 제출 · `b7d057c`|[제출본 테스트](../tests/test_mixed.py)가 두 소스의 제출 파일만 각각 빈 폴더로 옮겨 재빌드했다. 중첩·중복 헤더, 원본 경로 변경, 기존 출력과 헤더 보호, 혼합·순수 ez·수기 C++ 비교, 헤더 삭제 후 저장한 스키마의 재생을 확인했다.|
|DSU · `b04336a`|Clang 빌드에서 BFS와 대표 라벨에 2,789개 연산을 대조했다. 독립 빌드 4개, 실행 26회, 거부 9건이다.|
|Fenwick Tree · `fcd600f`|직접 합산, 초기 배열 소유권과 길이, 상쇄되는 점 오버플로, 축·최적화 회귀를 확인했다. 누적 7,862개 연산, 빌드 8개, 실행 60회, 거부 18건이다.|
|Segment Tree · `081fc66`|직접 합산과 순서가 중요한 함수 합성, 음수 항등원, 빈 구간·끝 좌표, 미사용 구현 제거와 링크를 확인했다. 누적 14,484개 연산, 빌드 16개, 실행 104회, 거부 36건이다. GCC UBSan으로 별도 런타임 검사도 통과했다.|
|검토 후 수정 · `f2d7063`|`--export-cpp`가 있는 경우에도 후보의 누락 헤더를 CE로 판정했다. 펼치면 동작이 바뀔 수 있는 `__INCLUDE_LEVEL__`를 번들에서 거부하도록 회귀를 추가했다.|

[자료구조 테스트](../tests/test_ps.py)는 같은 고정 연산열을 두 프로필에서 실행했다. 연산 수는 같은 입력을 두 번 세지 않은 수치다. Python 독립 모형과 [IR 직접 평가기](../tests/reference.hpp)를 함께 썼다. 저장 노드의 합이 넘치는 AOT 고유의 실패는 네이티브 실행에서 별도 확인했다. [런타임 검사](../tests/test_ps_runtime.py)는 복사 생성 차단, 극단적인 하한과 상한, 연산 수, 비가환 결합을 검사한다.

## 전체 회귀

- Windows 11 x64 MinGW-w64 GCC 15.2.0, WSL2 Ubuntu 24.04 x86-64 GCC 13.3.0과 Clang 18.1.3에서 C++20 `-O2`로 실제 컴파일러와 예제를 빌드했다. Linux는 서로 다른 사본에서 아래 명령을 실행했다. Windows는 [README](../README.md)의 개별 명령으로 같은 검사를 수행했다.
- 원본 1,027건, 진단 위치 13건, 함수 음성 18건·재귀 실행 14건, 정수 39건, 방출과 최적화, IR·C++·Python 60건, 기존 C++ 대조 20건 및 시드 32의 실패 축소·재생이 통과했다.
- M2 입력 전수 156건, 스키마 거부 18건, 난수·경계 각 10,000건, 동적 3,072건, 좌표와 다차원 검사, [이전 방출물 36개와 격자 20,000건](../benchmarks/m2_portability.py)을 확인했다.
- M3 실행기 14건, 일곱 구조·결정적 축소 15건·잘못된 구조 29건, [저장·재생과 예산](../tests/test_cases.py), [정답기 귀속과 빌드 횟수](../tests/test_verify.py), [다중 정답](../tests/test_checker.py), [매칭과 허용오차](../tests/test_witnesses.py)를 유지했다.

```sh
make test test-cross CXX=g++
# 별도의 깨끗한 사본
make test test-cross CXX=clang++
python3 -B benchmarks/m2_portability.py --ezc build/ezc
python3 tests/test_ps_runtime.py --cxx g++ --ubsan
python3 -B benchmarks/m4/run.py --ezc build/ezc --stage all
```

Windows 기본 예제 6개의 Release 소스 합계는 14,298바이트로 유지됐다. BOJ 형식의 로컬 예제 다섯 건과 [표준 라이브러리](STDLIB.md)의 ez 예제 세 개, [README](../README.md)의 새 자료구조 코드와 독립 C++·혼합 제출 명령을 확인했다.

Rust Studio는 `cargo test --workspace --locked --offline`의 일반 검사 4건과 `EZ_M5_EZC`를 새 CLI 경로로 설정한 `cargo test --workspace --locked --offline -- --ignored`의 실제 샘플·내보내기 통합 검사 1건을 통과했다. Studio 편집기는 아직 임시 폴더에 버퍼를 저장한다. 원본 옆의 헤더가 필요한 혼합 프로젝트에는 CLI를 사용한다.

## 측정과 적용 한계

[수기 C++ 비교](BENCHMARKS.md)는 같은 입력과 알고리즘을 적용한 Linux GCC 실행이다. `39d1970`의 기본 5종에 가변 뷰 정렬을 추가한 뒤 `9badec2`에 두 회차를 기록했다. 여섯 부하에서 회차별로 각각 준비 3회와 본 측정 21회를 양쪽에서 번갈아 실행했다. 두 회차를 합친 576회의 결과가 독립 정답과 일치했다. 고정 분포 실험이며 다른 입력의 속도를 보장하지 않는다.

외부 C++의 순수성·예외·수명과 사용자 결합 함수의 대수 법칙은 작성자의 책임이다. [허용하는 헤더](CPP_INTEGRATION.md) 밖의 전처리 환경은 보장하지 않는다. Windows GUI 전체 동선, JIT, macOS, 실제 온라인 제출과 원격 CI는 이번 검증 범위에 포함하지 않았다.
