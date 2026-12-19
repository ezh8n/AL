# ez 백엔드와 공통 의미론

ez는 AOT 컴파일 언어다. 백엔드는 프로필이 적용된 구조화 [ez IR](IR_DESIGN.md)을 입력받는다. 최종 실행 파일은 네이티브 도구 체인이 만든다. 핵심 도구는 설치 후 오프라인에서 실행하며 GPT를 이용하지 않는다.

|이름|우선순위와 출력|시작·수용 조건|
|---|---|---|
|ez2cpp|P0, 독립 C++20 번역 단위|M1 필수. GCC·Clang 독립 빌드, 동일 입력 차등 검증, 결정적 출력, 원본 대비 비용 측정|
|ez-Interpreter|P1, 직접 실행|M1은 테스트 전용 IR 평가기로 의미론 대조. 제품화에는 오류·스택·자원 한도와 CLI 계약 필요|
|ez-Trace|P1, ez2cpp의 추적 프로필|M6. [v1 이벤트](TRACE.md)와 계약 요약, 기록 한도 초과 표시, Studio의 상태 복원 및 두 풀이 비교|
|ez2llvm|P2, 네이티브 목적 코드|C++ 경로의 측정된 병목과 이식 이익이 있을 때만 진행. 연산 오류와 호출 규약을 IR 기준으로 검증|
|ez2wasm|P3, 브라우저 모듈|브라우저 수요와 호스트 I/O 규약, 64비트 정수·메모리·스택 한도 대조 후 채택|

[M4 연동](CPP_INTEGRATION.md)은 ez2cpp에서만 지원한다. `driver::Translation`이 외부 원문을 `CppEmitter`에 별도로 준다. 공통 `Backend::generate`는 순수 ez IR에 사용한다. 독립 C++ 실행은 같은 네이티브 작업 계층을 쓴다. [자료구조](STDLIB.md)는 ez2cpp의 전용 저장소와 참조 평가기의 독립 모델에서 검증한다.

## ez2cpp 방출 순서

도달 가능한 함수와 연산을 수집해 표준 헤더와 필요한 헬퍼를 결정한다. 사용자가 제공한 C++ 헤더와 블록, 함수 전방 선언과 외부 서명 검사, 함수 정의, 진입점 순으로 쓴다. 소스명 충돌을 피하기 위해 컴파일 요청 안에서 결정적인 ID를 사용한다. 절대 경로·시각·로컬 헤더를 제출 파일에 쓰지 않는다. CLI의 파일 동일성 검사는 생성과 분리한다.

정수는 i64다. 산술 범위 및 인덱스 위반을 C++의 정의되지 않은 동작에 맡기지 않는다. 순서가 관측될 수 있는 부분식은 순서가 명시된 문장으로 평가하고 단락 피연산자는 필요한 경로에서만 실행한다. 검사가 없는 원시 C++ 접근은 전제를 입증한 경우에만 허용한다. [최적화 원칙](OPTIMIZATION.md)을 참조한다.

Release에는 강제 GC, 필수 VM, 가상 호출 기반 숫자 객체, 배열 전체의 숨은 복사, 단언·계약·추적·IDE·JIT가 필요하지 않다. 소유 배열은 연속 저장을 위해 실제 할당한다. 스칼라는 값 전달하며 재귀는 네이티브 스택을 사용한다. 스택 한도에 대한 자동 보장은 없다.

## 진단 프로필과 추적

[프런트엔드](../compiler/sema.hpp)는 모든 프로필에서 진단문의 이름과 인자 타입을 확인한다. [IR 생성](../compiler/pipeline.hpp)에서 프로필에 따라 진단문을 남길지 결정한다. `--opt`는 이 프로필과 독립적인 IR 최적화 선택이다.

|프로필|네이티브 빌드|생성한 번역 단위|
|---|---|---|
|Release|기본 `-O2`|단언·계약·추적문과 그 인자 평가를 제거한다. 계약 메타데이터와 이벤트 버퍼를 생성하지 않는다.|
|Debug|`-O0`|단언과 [계약 검사](CONTRACTS.md)를 실행한다. `track`과 `observe`는 제거한다.|
|Trace|`ezc trace`에서 `-O2`|Debug 검사와 계약을 유지하고, 명시한 추적문에서만 이벤트를 기록한다.|

추적은 ez2cpp가 생성한 C++20 프로그램을 공통 실행기로 실행한다. [방출기](../compiler/ez2cpp.hpp)는 기본 런타임 뒤에 [계약 요약](../compiler/contracts.hpp)과 [기록 코드](../compiler/trace.hpp)를 붙인다. 진입점에서 기록 파일과 한도를 받고, 각 추적문에서 먼저 한도를 확인한 다음 키와 값을 순서대로 평가한다. 이전 값과 이벤트 순번은 실행 후 [드라이버](../compiler/jobs.hpp)가 복원한다. 자세한 기록 형식과 부분 실행의 의미는 [추적 규약](TRACE.md)을 따른다.

## M2 공통 실행 규칙

제출본과 [IR 평가기](../tests/reference.hpp)가 같은 입력 순서, 값 구간 검사, 배열 좌표와 행 우선 배치를 따른다. Release·Debug·Trace 모두 `problem` 사례의 끝을 확인한 후 본문에 진입한다. [검증기](../compiler/problem_io.hpp)는 배열을 할당하지 않고 같은 스키마에 맞는 입력인지 확인한다. 검증 성공은 실제 메모리 확보나 풀이의 성공을 보증하지 않는다.

## 드라이버와 확장

현재 [Backend::generate](../compiler/ez2cpp.hpp)는 읽기 전용 `ir::Program`과 Debug 여부를 받아 단일 소스 문자열을 반환한다. 이 가상 함수의 호출은 컴파일러 안에서만 일어난다. 직접 평가가 필요한 테스트는 [별도 드라이버](../tests/reference.cpp)에서 같은 IR을 받아 입력·출력 스트림을 사용한다.

두 번째 제품 백엔드가 필요해지면 공통 요청을 `Program + Profile + Target + Options`로 묶고, 결과를 소스·목적 파일·실행 세션 중 하나와 진단 목록으로 구분한다. 파일 쓰기, 네이티브 빌드, 프로세스 실행과 판정은 드라이버가 맡는다. 컴파일러가 프로필을 한 번만 결정하게 하여 IR의 단언 처리와 백엔드의 모드가 어긋나는 요청을 금지한다.

|CLI|상태와 경계|
|---|---|
|`ezc validate main.ez`, `ezc generate main.ez`|현재. 명세에서 입력을 검사·생성한다. 실행 파일을 만들지 않는다.|
|`ezc check main.ez`|소스 진단과 타입 검사. 혼합 ez는 네이티브 검사까지 진행한다. 파일 출력 없음|
|`ezc check main.ez --contracts`|정적 계약 상태를 JSON으로 출력한다. 풀이를 실행하지 않아 실행 횟수는 0이다.|
|`ezc check main.cpp`, `ezc run main.cpp`|M4 독립 C++20의 구문·타입 검사와 실행. `--cxx`로 네이티브 도구를 고른다.|
|`ezc export main.cpp --target cpp`|한 파일로 펼친 로컬 헤더와 제출본의 링크 검사. [제약과 예제](CPP_INTEGRATION.md)|
|`ezc emit main.ez`, `ezc export main.ez --target cpp`|현재. 동일한 ez2cpp와 출력 보호 규칙|
|`ezc build main.ez --release`, `ezc run main.ez`|M3 공통 실행기. 네이티브 빌드와 실행 상태 분리|
|`ezc verify main.ez --expected out`, `ezc stress main.ez --against ref.cpp`|M3 [판정·축소·재생](EXECUTION.md). `ezc replay`는 저장한 입력 두 건을 검사한다|
|`ezc trace main.ez`|M6. 입력 한 건을 실행해 이벤트와 계약 요약을 JSON에 담는다.|
|`ezc emit main.ez --trace`|M6. 독립 계측에 쓸 진단용 C++20 소스를 생성한다. 제출용 `export`는 `--trace`를 받지 않는다.|
|`ezc profile main.ez`|M7 계획. 프로파일러 비용을 제출본에서 제외한다.|
|`ezc repl --lang cpp`|M9. 독립 C++ 세션에서 엔진 오류를 처리|

Rust Studio는 샘플 검사에 `run --json`, 제출본 생성에 `export --release --target cpp`, 추적에 `trace`를 호출한다. 채점과 반례 재실행에는 [CLI와 같은 실행 규칙](EXECUTION.md)을 적용한다.

백엔드 경계는 IR을 읽는 컴파일러 내부 인터페이스다. 생성물의 언어·지원 프로필·도구 요구 사항을 구분한다. 타깃이 지원하지 않는 기능은 명시적으로 실패한다. ez2cpp 이외의 타깃을 구현한 것처럼 C++을 대신 출력하지 않는다. C++ 대화형 실행기는 ez IR을 받지 않는 별도 [JIT 작업자](CPP_INTEGRATION.md)다. 미래 백엔드에는 동일한 유효 출력, 단락·오류 순서, 런타임 종료 분류, 같은 테스트 입력과 허용된 자원 조건을 적용한다.
