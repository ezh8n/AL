# 로컬 검사와 단일 풀이 측정

설치한 `ezc`와 [C++20 도구 체인](TOOLCHAIN.md)만으로 아래 명령을 실행할 수 있다. 네트워크, Python, 프로젝트 설정 파일은 필요하지 않다. 신뢰하는 소스만 지정한다. [실행기](EXECUTION.md)의 자원 한도는 보안 격리를 제공하지 않는다.

## 설치 직후 확인

```sh
ezc test
ezc test --json
```

`ezc test`는 임시 디렉터리에 내장 ez 소스를 만들고 C++20으로 변환해 한 번 빌드한다. 입력 문자열에서 앞에 A, 뒤에 B가 있는 위치 쌍의 수를 접두 집계로 계산한다. `AB`의 답 1, `BBBAAA`의 답 0, `AABAB`의 답 5를 각각 독립된 프로세스로 확인한다. 호출한 디렉터리의 파일을 찾아 실행하지 않는다. 설치본의 컴파일·실행·비교 경로를 확인하는 검사다. 언어 전체 회귀에는 저장소의 `make test`와 `make test-cross`를 쓴다.

## 풀이 하나 검사하기

```sh
printf '3 1 2 -1\n' | ezc test examples/problem.ez --expected answer.txt
ezc test main.ez --input input.txt --expected answer.txt --debug --json
```

첫 예제는 [배열 합](../examples/problem.ez)의 입력과 정답 2가 든 `answer.txt`를 사용한다. 소스를 지정하면 `--expected FILE`이 필수이며, 빈 파일은 빈 출력을 뜻한다. 기본값은 ASCII 공백류로 구분한 토큰 비교다. `--exact`를 주면 줄바꿈과 마지막 공백을 포함한 원래 바이트를 비교한다. `--input FILE`을 생략하면 리디렉션된 표준 입력을 끝까지 읽는다. 표준 입력이 터미널이면 빈 입력을 쓴다.

## 빌드 한 번으로 실행 비용 재기

```sh
ezc benchmark main.ez --input input.txt --expected answer.txt --repeat 10 --warmup 2 --json
printf 'CPCK\n' | ezc benchmark solutions/extra/35159/auto.ez
```

[자동 선택 예제](BOJ_35159.md)의 출력은 3이다. 두 번째 명령은 기대값을 지정하지 않았으므로 실행이 성공하면 `OK`다. `AC`는 기대값을 지정하고 예열부터 마지막 측정까지 모두 일치했을 때만 준다. `--exact`는 `--expected`와 함께 쓴다.

- `--repeat N`은 본 측정 횟수로 1~1,000, 기본 5다. `--warmup N`은 예열 횟수로 0~100, 기본 1이다. 두 옵션은 `benchmark`에서만 받는다.
- Release 실행 파일과 입력 바이트를 한 번 준비하고 매번 새 프로세스를 시작한다. 예열과 본 측정에 같은 한도와 비교 규칙이 적용된다. 첫 실패에서 중단하고 완료된 본 측정 표본만 남긴다. 실패한 작업의 요약 통계는 `null`이다.
- 실행 시간은 프로세스 시작, 입출력과 종료를 포함한 벽시계 시간이다. 빌드와 정답 비교 시간은 제외한다. 본 측정의 중앙값과 MAD를 마이크로초 단위로 제공한다. MAD는 각 시간과 중앙값의 차이에 절댓값을 취한 뒤 그 중앙값을 구한다. 짝수 개면 가운데 두 값의 평균을 사용한다.
- 최대 메모리는 본 측정 중 관측한 최댓값이다. Linux에서는 직접 자식의 최대 RSS, Windows에서는 Job의 최고 커밋량이다. 두 플랫폼의 수치를 같은 메모리 정의로 비교할 수 없다. 한 입력의 프로세스 측정으로 점근 복잡도를 추론하거나 서로 다른 환경의 속도 차이를 단정할 수 없다.

## 공통 옵션과 결과

명령 바로 다음에 `.ez` 소스를 쓰고 옵션을 뒤에 둔다. `ezc test` 자체 검사에서는 소스와 입출력, 비교 옵션을 생략한다. `--cxx PATH`, `--opt`, `--release`, `--json`을 지원한다. `--debug`는 `test`에서만 가능하다. `--time-ms`, `--memory-mib`, `--output-bytes`는 [공통 규칙](EXECUTION.md#자원과-판정)을 따른다. 소스의 ProblemSpec 예산을 우선 적용하고 명령행에서 덮어쓸 수 있다. 명세에 따른 입력 유효성은 별도 `ezc validate`로 확인한다.

출력은 콘솔로 보낸다. `-o`, `--export-cpp`, `--out`을 받지 않으며 CLI가 만든 소스와 실행 파일은 전용 임시 폴더에만 기록한다. 원본 파일과 입력·기대값 파일에 쓰지 않는다. 셸에서 리디렉션할 때는 기존 파일을 덮어쓰지 않도록 경로를 확인한다.

`--json`을 쓰면 표준 출력에 [공통 판정 보고서](EXECUTION.md#자원과-판정) 한 개를 쓴다. `cases`는 실패와 예열을 포함해 시도한 실행 수, `builds`는 네이티브 컴파일 호출 수다. `stdout`, `stderr`, `wall_us`, `peak_bytes`는 마지막 실행에 해당하고 `max_child_bytes`는 예열과 실패까지 포함한 최대 메모리다. 빌드에 성공하면 도구 버전 `compiler`, 프로필 `profile`, 번역과 도구 버전 조회·네이티브 컴파일을 포함한 `build_us`를 제공한다.

| 추가 객체 | 의미 |
|---|---|
| `test` | `mode`가 `self` 또는 `sample`이다. `planned`는 예정된 건수, `passed`는 일치한 건수다. |
| `benchmark` | 요청한 `warmup`과 `repeat`, 정답 비교 여부 `checked`, 완료 여부 `complete`, 본 측정 목록 `samples`를 담는다. 각 표본에는 `wall_us`와 `peak_bytes`가 있다. 성공한 측정의 요약은 `median_us`, `mad_us`, `peak_bytes`다. |

실행 단계 전의 실패에는 해당 객체가 없을 수 있다. 종료 코드는 `OK`·`AC`가 0, 오답·컴파일 오류·실행 오류·한도 초과가 1, 요청·도구 오류가 2, 취소가 130이다. 로컬 판정은 공식 채점 기록에 포함되지 않는다.

[구현](../compiler/local_checks.hpp) · [회귀 검사](../tests/test_local_checks.py)
