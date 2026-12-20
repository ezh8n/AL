# 점화식 선언과 전략 확인

ez 0.9.0은 이전 좌표에서 최솟값·최댓값을 고르는 1차원 점화식과, 행 번호가 더 작은 셀에서 다음 행을 만드는 2차원 점화식을 지원한다. `dp`를 만나면 그 자리에서 표를 계산한다. 결과는 선언한 블록 안에서 읽을 수 있다. 선택한 전략과 그 이유는 코드를 실행하지 않고 확인할 수 있다.

## 1차원에서 가장 긴 증가 부분수열 구하기

다음 [LIS 예제](../examples/m8/lis.ez)에서 `d[i]`는 i에서 **끝나는** 엄격 증가 부분수열의 최대 길이다. 전체 답은 그중 가장 큰 값이다.

```text
read n: int
read a: int[n]
dp d[i: indices(a)] = max(d[j]+1 where j in lo(a)..<i and a[j] < a[i] default 1) using tails
best = 0
for i in indices(a):
    observe length, i, d[i]
    maximize best, d[i]
print best
```

[입력](../examples/m8/lis.in)의 원소는 `3 1 2 2 5 4 6`이다. 각 위치의 길이는 `1 1 2 2 3 3 4`가 된다. 두 번째 2는 앞의 2보다 크지 않으므로 길이가 2에 머문다. 출력은 `4`다. 입력 배열이 비어 있으면 계산할 좌표가 없고 이 예제는 초기값 `0`을 출력한다.

### 기준 계산 순서와 경로 복원

1. `indices(a)`는 익명 축 한 개를 가진 배열의 논리 구간을 사용한다. `i: L..<R` 또는 `i: L..=R`도 가능하다. 경계는 한 번 계산한다. 음수 하한과 빈 구간은 일반 배열 규칙을 따른다.
2. i를 작은 값부터 방문한다. 각 i에서 j는 같은 하한부터 i 직전까지 순회한다. `where`에 적은 하한과 끝은 이 범위에 맞는지 구조적으로 검사한다. 이 하한을 매번 다시 평가하지 않는다.
3. `and` 뒤 조건이 참일 때만 후보식을 한 번 평가한다. `max`는 엄격히 더 큰 값, `min`은 엄격히 더 작은 값으로 갱신한다. 동률이면 처음 고른 j를 유지한다.
4. 만족하는 후보가 하나도 없을 때만 `default` 뒤의 식을 평가한다. 후보가 있으면 기본값과 비교하지 않는다.

선행 좌표가 필요하면 선언 끝에 `choice`를 붙인다. 다음 코드는 결과 이름을 생략해 표 이름이 `dp`다.

```text
read a: int[1..=4]
dp[i: 1..=4] = min(dp[j]-1 where j in 1..<i and a[j] <= a[i] default 10) choice prev
for i in indices(a):
    print dp[i], prev[i]
```

입력이 `3 2 3 3`이면 출력은 차례대로 `10 1`, `10 2`, `9 1`, `8 3`이다. 세 번째 원소에서 후보 1과 2의 값이 9로 같아 1을 고른다. 후보가 없으면 `prev[i] = i`다. 마지막 좌표 4에서 역추적하면 4 → 3 → 1에서 멈춘다. 원래 좌표를 그대로 저장하므로 음수 하한도 처리할 수 있다.

## 2차원에서 두 행만 보관하기

[두 번째 예제](../examples/m8/rows.ez)는 첫 행의 열 번호로 시작한다. 그 다음부터 같은 열과 오른쪽 열의 직전 행 값 중 더 큰 값에 1을 더한다. 마지막 열의 오른쪽은 첫 열이다.

```text
problem:
    rows: int in 1..=100000
    cols: int in 1..=10000
dp g[i: rows, j: cols] = j then max(g[i-1,j], g[i-1,(j+1)%cols]) + 1 using rolling
print g[rows-1,0]
```

높이와 폭은 각각 한 번 평가하고 좌표는 0부터 시작한다. 각 행은 열 번호가 작은 순서로 처리한다. 첫 행은 `then` 앞의 식만 계산한다. 그 뒤에는 `then` 뒤의 식만 계산한다. 두 길이 중 하나가 0이면 셀을 계산하지 않는다. 위 입력 제약은 두 길이 모두 양수로 제한한다.

[입력](../examples/m8/rows.in)이 `4 5`일 때 첫 열은 0 → 2 → 4 → 6으로 바뀐다. 출력은 `6`이다. `reference`는 20칸을, `rolling`은 10칸을 쓴다. 같은 표에 `print g[0,0]`을 덧붙이면 과거 행이 필요하므로 전체 표를 유지한다.

## 전략을 고르고 확인하기

|요청|컴파일러가 선택할 수 있는 구현|
|---|---|
|생략 또는 `using reference`|원래 순서로 모든 후보나 셀을 계산한다.|
|`using tails`|엄격 증가 LIS 길이의 정확한 형태일 때 이진 탐색을 사용한다. `choice`와 함께 쓰면 기준 구현을 선택한다.|
|`using rolling`|전체 표 크기와 마지막 행만 관측한다는 조건을 확인한 뒤 직전 행만 읽으면 2행, 최대 거리 D의 이전 행을 읽으면 최대 D+1행을 교대로 쓴다.|
|`using auto`|점화식에 맞는 [후보](DP_STRATEGIES.md)를 검토한다. 여러 선행 행을 읽을 때는 [순환 행 수](WINDOW_DP.md)를 추론한다.|

전략의 적용 조건은 [최적화 정책](OPTIMIZATION.md)을 따른다. `using`을 생략한 선언에 `--opt`만 붙여도 전략은 `reference`다. 지원하는 전략의 전제를 확인하지 못하면 기준 구현으로 돌아간다. 알 수 없는 전략, 잘못된 타입, 순환 또는 증명하지 못한 의존성은 컴파일 오류다. 예를 들어 후보식의 `d[i]`, `d[j+1]`, 기본식의 `d[j]`와 첫 행 초기식의 `g[0,0]`은 거부한다. [문법](GRAMMAR.md) · [타입 규칙](TYPE_SYSTEM.md)

저장소 루트에서 다음 명령으로 결정과 관측값을 확인할 수 있다. Windows에서는 `build/ezc.exe`를 사용한다.

```sh
build/ezc check examples/m8/lis.ez --explain
build/ezc trace examples/m8/lis.ez --input examples/m8/lis.in
build/ezc profile examples/m8/rows.ez --static
build/ezc profile examples/m8/rows.ez --input examples/m8/rows.in
```

`check --explain`은 성공 시 `version`이 1인 JSON 객체를 출력한다. `dp` 배열에는 선언별로 `name`(표 이름), `line`(1부터 세는 선언 행), `requested`(요청), `selected`(실제 구현), `reason`(근거 또는 보류 사유)이 들어간다. 선언이 없으면 빈 배열이다. 첫 명령에서는 3행의 `d`에 대해 요청과 선택이 모두 `tails`다. `--contracts`와 동시에 사용할 수 없다.

[`profile`](COST.md)의 `profile.dp`에도 같은 결정이 포함된다. `metrics`에서 `array_cells`의 정적 상계와 실제 횟수를 비교할 수 있다. 두 번째 예제의 `rolling` 상계는 제약 전체에 대한 20,000칸이고 입력 한 건의 실제 값은 10칸이다. 미확인 상계는 `null`이다. [추적](TRACE.md)은 풀이에 적은 관측점을 기록한다. 내부 저장소의 모든 갱신을 자동으로 기록하지 않는다.

[기준 전개 검사](../tests/test_dp_reference.py)는 부분수열 열거와 작은 표의 독립 기댓값을 사용한다. [전략 검사](../tests/test_dp_strategies.py)는 동률·선행 좌표, 선택이 보류되는 경우, 관측값과 실행 오류를 대조한다.
