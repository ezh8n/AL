# AL 현재 상태 · 2026-12-19

**M0 감사 및 설계, M1 컴파일러 안정화 진행 중.** AL Core 0.1.1은 개발판이다. 사용법은 [README](../README.md), 실제 실행 결과는 [검사 기록](TEST_REPORT.md), 전체 일정과 통과 조건은 [ROADMAP](ROADMAP.md)을 따른다.

## 달라진 점

|경계|원본 0.1.0에서 확인한 동작|현재 변경과 근거|
|---|---|---|
|CLI 출력|다른 표기인 같은 파일에 방출하면 소스가 덮어써졌다|출력 스트림을 열기 전에 파일 동일성을 검사한다. [별칭·하드 링크·기존 출력 보호](../tests/test_cli.py)|
|정수 처리|`12x`가 12로 읽혔고 앞에 0을 붙인 int 최솟값을 거부했다|정수 뒤의 토큰 경계와 최솟값 처리를 일치시킨다. [두 프로필 경계 검사](../tests/test_numbers.py)|
|C++20 방출|모든 런타임 함수와 Debug 분기를 항상 포함했다|[런타임 선택](../compiler/runtime.hpp)을 분리했다. Release에서 단언만 참조한 연산도 제외한다. [단독 빌드와 같은 입력 대조](../tests/test_export.py)|
|Rust 앱|스냅샷의 Linux 기록에서는 미빌드|Windows Rust 1.91.1에서 의존성을 고정한 뒤 오프라인 빌드와 공백 비교 단위 테스트를 통과했다. 실제 GUI 조작은 미검증이다.|
|평가|한정된 예제와 C++ oracle|4개 출처의 [문제 26개](../benchmarks/corpus.csv)를 선정했다. 이 중 2개 형식으로 로컬 5건을 확인했다. 전체 벤치마크와 온라인 제출은 하지 않았다.|

원본은 `AL-Codex-20261219.zip`이며 첫 로컬 커밋은 `79ff7c8`이다. 원본의 `tests/test_compiler.py`, `tests/test_cpp_oracle.py`, `examples/`, `tools/`, `studio/`를 유지했다. 프로젝트에 원격을 추가하거나 외부로 push·배포하지 않았다. CI는 Linux GCC와 Clang에 대해 정의했고 이 작업에서 원격 실행하지 않았다.

## 사용 가능한 기능과 한계

- [Core](SPEC.md)와 [문법](GRAMMAR.md)은 단일 파일, int·bool, 블록, 변경 가능한 1차원 int 배열, 입출력, 조건·반복, 내장 함수와 단언을 정의한다. 인덱스의 논리 하한은 음수도 허용한다. [이름 있는 도메인](TYPE_SYSTEM.md)은 제안이다.
- 프런트엔드는 [alc.cpp](../compiler/alc.cpp)에서 파싱·타입 검사·C++ 표현 생성을 함께 한다. 상주 AST·HIR, 열 단위 진단, 사용자 함수와 재귀는 남아 있다. Release의 잘못된 산술·접근에는 안전 보장이 없다. 상대 경로·하드 링크 검사와 별개로 Windows 비ASCII 파일명·진단은 검증이 필요하다.
- [차등 검사](VERIFICATION.md)는 별도 Python 도구가 외부 프로그램을 실행한다. WA 축소는 정수 배열 한 형식만 처리한다. 일반 제약·구조 보존을 보장하지 않는다. 현재 실행기는 신뢰하는 로컬 코드용이다. 직접 자식 한도만으로 전체 프로세스 트리나 메모리를 제한할 수 없다.
- [Studio](IDE_DESIGN.md)는 단일 AL 샘플 프로토타입이다. 편집 후 과거 결과를 복사할 위험이 남아 있다. [독립 C++ 모드·혼합·JIT](CPP_INTEGRATION.md), [표준 라이브러리](STDLIB.md), `problem`·`verify`, 계약·추적·비용 분석·인터랙티브·선언식은 후속 설계다.

## 설계 근거와 다음 순서

[목표](VISION.md)와 [선행 연구](COMPETITIVE_ANALYSIS.md)는 한 제약 변경이 입력·검사·축소·분석까지 전달되는지 검증할 방법을 정한다. [아키텍처](ARCHITECTURE.md)는 결과의 근거와 `unknown` 처리 범위를 정의한다. 결정 기록은 [공유 문제 명세](adr/0001-problem-model.md), [인덱스 역할](adr/0002-domains.md), [부트스트랩](adr/0003-bootstrap.md), [판정 근거](adr/0004-evidence.md)에 있다.

다음 작업은 [M1 토큰 위치와 진단 분리](HANDOFF.md)다. 이후 함수·재귀, Linux 회귀와 성능 검증이 남는다. 코드 토큰 50%, 실행 시간 1.10배, 메모리 근접성 및 사람의 작업 시간 단축은 [측정 목표](BENCHMARKS.md)다. 현재 확인한 출력 파일의 바이트 수와 구분한다.
