# M3 실행 명세와 수용 조건

## 명령

`alc build FILE -o PROGRAM`은 로컬 AOT 산출물을 만든다. `alc run FILE`은 표준 입력 또는 `--input FILE` 한 건으로 실행한다. `--expected FILE`을 주면 전체 ASCII 공백 토큰을 비교한다. `--exact`는 바이트 비교다. `--debug`, `--release`(기본), `--opt`, `--cxx PATH`, `--export-cpp FILE`, `--json`을 지원한다. 컴파일러 명령은 셸 문장이 아닌 단일 실행 파일이다.

`alc verify FILE`은 입력 한 건을 판정한다. `alc stress FILE --seed S --trials N [--boundary]`는 시작 시드부터 M2 생성 순서를 따른다. `--schema FILE`로 외부 명세를 줄 수 있다. `--against PROGRAM`은 같은 입력을 먼저 실행한 정답기다. `--checker PROGRAM`은 입력·실제 출력·선택적 참조 출력 파일 경로를 차례로 받는다. 종료 코드 0은 AC, 1은 WA, 그 외는 도구 오류다. 표준 출력 첫 줄은 실패 식별자다. 정확 비교와 사용자 판정을 동시에 선택하지 않는다.

`--time-ms N`, `--memory-mib N`, `--output-bytes N`은 자식 실행 한도다. 명시하지 않으면 후보 ProblemSpec의 예산을 밀리초 올림·바이트 단위로 적용한다. 기본 시간은 2초, 메모리는 미지정, 출력은 두 스트림 합계 1 MiB다. 종료 상태 0은 빌드·실행 성공 또는 검사 범위 AC, 1은 후보의 CE·RE·TLE·MLE·OLE·WA, 2는 잘못된 요청·입력 또는 도구 오류다. 취소는 별도로 구별한다. 단순 실행 성공은 OK다.

`--out DIR`은 첫 실패를 새 폴더에 저장한다. `--shrink array|graph|tree|permutation|string|grid|queries --budget N`으로 구조·제약과 실패가 유지되는 변경만 받는다. 재검사도 한도 안에서 처리한다. `alc replay FILE --case DIR`은 원본과 축소본을 모두 현재 판정 구성에서 다시 검사한다. 재생은 seed 재생성과 구분한다.

## 검증 순서

1. M2 전체 검사를 기준선으로 삼고 실제 빌드와 자식 종료, 시간·메모리·출력·취소, 공백 및 오답 경계를 점검한다.
2. 두 프로필과 독립 C++ 정답기로 같은 입력, 첫 실패, 원인 분리, 구성당 빌드 횟수와 시드 재현성을 대조한다.
3. 정답이 여러 개인 구성, 잘못된 구성, 판정기 자체 실패를 분리한다.
4. 일곱 구조에서 유효 사례 및 잘못된 사례, 실패 변경 거부, 예산 경계와 저장 후 수정 전·후 재생을 검사한다. Windows GCC, Linux GCC·Clang과 Studio 공유 경로를 확인하고 고정 1천 건을 실측한다.
