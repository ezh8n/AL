# 대화형 풀이의 질의 순서와 예산

[ez.dialog](../stdlib/dialog.ez)는 질의를 보낼 차례인지, 응답을 기다릴 차례인지, 종료했는지 기억한다. [Sphinx 예제](../examples/m14/sphinx.ez)는 이 상태를 확인한 뒤 최상위 문장에서 실제 입출력을 한다. 프로토콜별 줄 형식과 로컬 채점기는 [대화형 실행](INTERACTIVE.md)에 정리돼 있다.

## 한 차례 처리하기

```ez
import ez.dialog

d: int[dialog_size()] = 0
dialog_begin(d,4)
sent = dialog_request(d)
if sent:
    query cf1167b 1, 2
    read reply: int
    accepted = dialog_reply(d,reply != 0)
```

이 코드는 Codeforces 1167B의 첫 질의만 보여 준다. `query`가 줄을 쓰고 즉시 출력 버퍼를 비운다. `dialog_request`는 출력 전에 질의가 허용되는지 검사하고 예산을 하나 줄인다. 이 프로토콜에서 0은 중단 신호다. `accepted`가 거짓이면 더 출력하지 않는다.

- `dialog_size()`는 필요한 정수 칸 수 2를 반환한다. 배열은 0부터 시작한다. `dialog_begin(d,budget)`은 음이 아닌 질의 한도로 새 대화를 시작한다.
- `dialog_state(d)`는 준비 0, 응답 대기 1, 최종 답 전송 승인 2, 중단 −1을 반환한다. `dialog_remaining(d)`은 남은 질의 수를 알려 준다.
- `dialog_request(d)`는 준비 상태이고 예산이 남았을 때만 성공한다. `dialog_reply(d,accepted)`는 응답 대기 중이고 응답이 유효할 때 준비 상태로 돌아간다.
- `dialog_finish(d)`는 준비 상태에서만 성공한다. 성공했다면 최상위에서 `answer`로 최종 답을 한 번 출력한다. 최종 답은 질의 예산을 쓰지 않는다. 정확한 질의 횟수를 요구하는 문제라면 호출 전에 남은 예산도 확인한다.

세 전이 함수는 성공 여부를 반환한다. 진행 중 잘못된 전이를 시도하거나 거부된 응답을 받으면 중단 상태가 된다. 종료와 중단 상태에서는 이후 전이가 모두 실패한다. 상태 전이는 하나에 O(1) 시간과 O(1) 공간을 쓴다. 입출력 자체에는 송수신 바이트 수에 비례하는 비용이 든다. 배열은 실제 전송이나 채점기 판정을 확인하지 못하며, 응답 허용 범위와 조기 종료 조건은 호출자가 지정한다.

## Sphinx의 응답 복구

첫 세 질의에서 각각 하나의 값을 직접 묻는다. 다음 두 질의는 세 값의 합과 가중치 1, 2, 3을 붙인 합이다. 응답 하나 이하만 바뀐다는 조건에서 둘 중 한 합이라도 일치하면 처음 세 값은 모두 맞는다. 둘 다 일치하지 않으면 첫 세 응답 중 하나가 바뀌었다. 일반 합과 직접 계산한 합의 차이를 d라고 할 때, 가중합의 차이가 d의 몇 배인지로 위치를 찾아 해당 값에 d를 더한다. Sphinx에서는 0도 정상 응답이다. [전체 풀이](../examples/m14/sphinx.ez)는 응답 범위와 질의 다섯 번의 완료를 확인한 뒤 답한다.

```sh
ezc interact examples/m14/sphinx.ez --protocol sphinx --sweep --json
ezc interact examples/m14/sphinx.ez --protocol sphinx --hidden 0,42,2024 --lie-at 2 --lie-value 0 --record sphinx.record --json
ezc interact examples/m14/sphinx.ez --replay sphinx.record --json
```

새 기록 경로를 사용한다. 두 번째 명령은 둘째 응답을 0으로 바꿔도 최종 답이 `0 42 2024`로 복원되는지 확인한다. 세 번째 명령은 저장한 응답과 현재 풀이의 대화를 재생한다.

## 독립 검사

```sh
python -B tests/test_m14.py --ezc build/ezc --cxx g++ --group dialog
```

[상태 검사 예제](../examples/m14/dialog.ez)는 모의 요청·응답·종료를 정수로 받아 전이 결과와 상태, 남은 예산을 출력한다. [독립 검사기](../tests/m14/dialog.py)는 가능한 정상 대화의 접두사 집합을 만들고 매 전이를 대조한다. 예산 0~2에서 길이 5인 명령열 3,072개를 전수 검사하며 경계 4건과 무작위 160건을 더한다. 대화 상태 테스트와 실제 송수신 검사는 별개다.

WSL에서 GCC 13과 Clang 18로 Debug와 Release 각각 상태 검사 3,236건을 통과했다. 실제 Sphinx 로컬 채점에서 세 값이 각각 0~3인 64개 상태마다 정직한 경우와 다섯 개의 응답 교체 위치를 검사해 384건이 AC였다. 별도의 `0,42,2024` 사례도 Clang 실행과 GCC 재생에서 AC였다. 이 범위 밖의 모든 숨은 상태와 교체 값에 대한 전수 결과는 아니다.
