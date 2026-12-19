# 로컬 인터랙티브 풀이 검사

풀이가 질문을 쓰고 응답을 기다리는 문제에서는 최종 답만 비교하면 어느 차례부터 잘못됐는지 알기 어렵다. `ezc interact`는 풀이와 내장 판정기를 별도 프로세스로 실행하고 줄마다 양방향 통신을 기록한다. 신뢰하는 로컬 코드만 사용한다. 이 실행은 대회 서버에 접속하지 않는다.

## 한 실행을 다시 검사하기

저장소 루트에서 빌드한 `ezc`를 PATH에 두고 실행한다. Windows에서는 `ezc` 자리에 `.\build\ezc.exe`를 써도 된다. 공백이 들어간 경로는 따옴표로 감싼다. 기록 경로는 새 파일이어야 한다.

```sh
ezc interact examples/m7/lost.ez --protocol cf1167b --seed 42 --record lost.record
ezc interact examples/m7/lost.cpp --replay lost.record
ezc interact examples/m7/sphinx.cpp --protocol sphinx --hidden 0,42,2024 --lie-at 3 --lie-value 100000 --delay-ms 20 --record sphinx.record
ezc interact examples/m7/sphinx.cpp --replay sphinx.record
```

첫 두 명령은 [ez 풀이](../examples/m7/lost.ez)와 [C++ 풀이](../examples/m7/lost.cpp)가 같은 순서로 네 곱을 물었는지 확인한다. 두 풀이가 모두 정답이어도 질문 순서가 다르면 재생은 `MISMATCH`다. 다른 전략을 판정하려면 동일한 `--hidden`으로 각각 새로 실행한다. [Studio](IDE_DESIGN.md)의 **Interactive** 화면에서는 **Run judge**와 **Replay last**를 쓴다.

## 출력과 응답

```ez
query cf1167b 1, 1
read product: int
```

`query cf1167b`는 물음표와 정수 둘, `answer cf1167b`는 느낌표와 정수 여섯 개를 쓴다. `query sphinx`와 `answer sphinx`는 접두사 없이 정수 세 개를 쓴다. 정수는 공백 하나로 구분한다. 네 문장 모두 한 줄을 쓰고 즉시 출력 버퍼를 비운다. 플랫폼에 따라 줄 끝은 LF 또는 CRLF다. 일반 `print`의 버퍼링은 그대로다. 응답은 `read`로 읽는다. `problem:` 입력은 끝까지 소비하므로 대화형 풀이에서는 `read`를 사용한다. 함수 안에서는 다른 입출력과 마찬가지로 쓸 수 없다.

|프로토콜|숨은 상태와 판정|
|---|---|
|[Codeforces 1167B](https://codeforces.com/problemset/problem/1167/B)|4, 8, 15, 16, 23, 42의 순열을 시작 전에 고정한다. 두 위치는 각각 1~6이고 같아도 된다. 최대 네 번 두 위치의 곱을 알려 준다. 잘못된 질문과 다섯 번째 질문에는 0을 돌려주고 해당 질의를 수락하지 않는다. 풀이가 더 출력하면 별도로 보고한다. 마지막 답은 전체 순열이다.|
|[ICPC World Finals 2023 A](https://icpc.global/worldfinals/problems/2023-ICPC-World-Finals/icpc2023.pdf#page=1)|정확히 다섯 차례 0~10의 계수 세 개를 받는다. 응답은 0~100000 정수다. 기본은 숨은 세 값과 계수의 내적이다. `--lie-at 1..5`와 `--lie-value 0..100000`을 짝지으면 한 번만 바꾼다. 지정한 값이 정답과 같거나 정직한 답을 범위 안에서 줄 수 없으면 `JUDGE_ERROR`다. 여섯 번째 줄은 음이 아닌 세 값의 최종 답이다.|

`--hidden`에 쉼표로 나눈 값을 주면 해당 상태를 사용한다. Sphinx의 명시 값은 각각 0~2147483647이다. 생략하면 64비트 `--seed`로 상태를 생성한다. 기본 시드는 1이다. Sphinx는 모든 계수 조합에 응답할 수 있도록 0~3333에서 각각 뽑는다. 시드와 실제 사용한 상태를 모두 보고한다. 로컬 판정기의 정수 토큰은 10진 표기이며 공백과 탭을 허용한다.

## 고정된 전략 집합 검증

```sh
ezc interact examples/m7/lost.ez --protocol cf1167b --sweep
ezc interact examples/m7/sphinx.cpp --protocol sphinx --sweep
```

실행 파일을 한 번 만들고 각 사례마다 새 자식 두 개를 시작한다. 첫 실패에서 멈추고 `cases`와 해당 숨은 상태·전략·대화를 남긴다. 모두 성공하면 마지막 대화를 남긴다. CF는 사전 순서로 720개 순열을 모두 검사한다. Sphinx는 각 값을 0~3으로 제한한 64개 상태마다 정직한 응답과 다섯 위치의 거짓 응답을 검사한다. 이 범위에서 거짓값 100000은 항상 참값과 다르다. 384회 검사로 다른 숨은 값이나 가능한 모든 거짓 응답에 대한 정당성이 증명되지는 않는다. [Sphinx 예제](../examples/m7/sphinx.cpp)는 처음 세 질문으로 각 값을 묻고 두 가지 가중합으로 오류 위치를 찾는다.

`--sweep`은 `--record`·`--hidden`·거짓 응답 지정과 함께 쓰지 않는다. 전체 집합을 한 건씩 저장하고 재생하려면 [벤치마크 도구](../benchmarks/m7_interact.py)를 쓴다.

## 시각, 한도와 종료

- `--time-ms`는 각 자식의 전체 실행 시간이며 기본 2000ms다. `--idle-ms`는 어느 쪽에서도 완성된 줄을 관측하지 못한 시간으로 기본 1000ms다. 허용 범위는 1~60000ms다. 두 자식을 시작한 직후부터 대기를 잰다. 프로세스 생성 시간은 각 자식의 전체 시간에 포함된다. `--delay-ms`는 각 응답 직전 0~60000ms를 대기한다. 기본 0이다. 누적 지연이 전체 시간 안에 들어야 한다.
- `--memory-mib`와 `--output-bytes`는 각 자식에 적용한다. 메모리 기본은 별도 제한 없음, 출력은 자식별 표준 출력과 오류를 합해 1MiB다. [실행기](EXECUTION.md)의 프로세스 그룹과 Windows Job, 취소 경로를 사용한다. 격리된 보안 환경을 제공하지 않는다.
- `interaction.messages`의 `turn`은 1부터 시작하며 질문과 응답이 같은 번호를 쓴다. 마지막 답도 한 회차다. `from`, `text`, `bytes`는 방향과 표시 문자열, 원본 바이트 길이다. `at_us`는 세션 시작부터 중계기가 완성된 줄 또는 마지막 조각을 관찰할 때까지의 시간이다. `delivery_us`는 관찰부터 반대편 파이프 쓰기 완료까지의 추가 시간이다. `delivered`가 참일 때만 해석한다. 상대가 실제로 읽은 시각이나 풀이 내부 flush 호출 여부는 알 수 없다.
- `queries`는 수락한 질의 수다. `limit`은 프로토콜 예산이다. 두 프로세스의 종료 코드·경과 시간·메모리를 구분한다. 정상 정답은 `AC`, 잘못된 최종 값은 `WA`, 순서·문법·횟수 위반은 `PROTOCOL_ERROR`다. `IDLE`, `TLE`, `MLE`, `OLE`, `RE`와 취소는 공통 판정과 별개로 메시지 접두사를 보존한다. `IDLE`만으로 버퍼링 오류를 단정할 수 없다.

## 대화 파일 v1

[구현](../compiler/interactive.hpp)의 `EZDIALOG 1` 헤더에는 프로토콜·시드·거짓 응답 위치와 값·지연·숨은 상태가 들어간다. `SESSION`에는 판정, 중계 상태, 잘림, 한도, 자식별 종료 상태와 측정값, 프레임 수를 둔다. 각 프레임은 `S` 또는 `J`, 회차, 관찰·전달 시간, 전달 여부와 길이를 쓴 다음 원본 바이트를 길이만큼 저장한다. 마지막 줄은 `END`다. 표시용 JSON의 문자 변환과 무관하게 CRLF·NUL까지 구분한다. 서명된 기록이 아니므로 작성자나 시각의 진위를 보장하지 않는다.

최대 4096개 메시지와 4MiB 파일을 지원한다. 기록 파일 전체가 한도를 넘으면 저장은 실패한다. 잘린 기록과 중단된 세션은 `INCOMPLETE`로 처리한다. 알 수 없는 버전, 잘못된 프레임이나 모순된 응답은 거부한다. 재생 전 숨은 상태와 전략에 비춰 응답을 검사하고, 재생 시에는 저장해 둔 응답을 원래 순서와 설정 지연으로 돌려준다. 실제 운영체제 스케줄은 재현하지 않는다. 현재 풀이가 보낸 첫 다른 줄이나 누락·추가된 줄에서 `turn`, `expected`, `actual`을 보고하고 뒤의 응답은 보내지 않는다. 파일에서 외부 명령이나 소스 경로를 가져오지 않는다.

`interact --replay`, M3의 `replay --case`, [M6 상태 추적](TRACE.md)은 서로 다른 자료를 읽는다. 원본 출력과 숨은 상태가 있는 대화 파일은 개인 작업 폴더에 보관한다.
