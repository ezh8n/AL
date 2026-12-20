# 실행 가능한 의사코드

수열에서 양수만 골라 제곱의 합을 구한다. 수학식으로는 `Σ a[i]²`에서 `a[i] > 0`인 항만 더하는 식다. ez에서는 **어떤 순서로 읽고, 언제 계산하며, 어떤 값을 보관할지** 식으로 정한다. 아래 각 코드 블록을 별도 `.ez` 파일로 저장해 `ezc run FILE --release`로 실행할 수 있다.

## 조건을 통과한 값만 계산하기

```ez
read n: int
read a: int[1..=n]
print sum(x*x for x in a where x > 0)
print product(a[i] for i in indices(a) where 0 < a[i] <= 5)
print any(x in a where x < 0), all(x in a where x >= 0)
print sum(y for y in slice(a,1,n+1))
```

입력 `5 3 -2 3 0 6`에 대한 출력은 다음과 같다.

```text
54
9
1 0
10
```

첫 줄에서는 양수 3을 두 번 계산한다. 두 번째는 6을 조건에서 제외한다. `where`를 통과한 원소에 대해서만 값 식을 계산하므로, 탈락한 원소에 대해서는 곱셈 오류도 일어나지 않는다. 마지막 줄은 1부터 시작하는 배열의 전체 논리 구간 `[1,n+1)`을 순회한다. 이때 부분 배열을 새로 만들지 않는다.

- 경계는 진입할 때 왼쪽부터 한 번씩 계산한다. `l..<r`은 r을 빼고 `l..=r`은 r을 포함한다. `indices(a)`는 원래 배열의 좌표를 따른다. 문자열을 집계하면 0~255의 바이트를 읽는다.
- `sum`과 `product`는 원래 순서대로 왼쪽부터 계산한다. 빈 합과 `count`는 0, 빈 곱은 1이다. 빈 `min`과 `max`는 실행 오류다. 좁은 정수를 합칠 때는 [변환 시점](CONTAINERS.md)을 확인한다.
- `any`와 `all`은 결과가 정해지면 멈춘다. 빈 입력에서는 각각 거짓과 참이다. 연쇄 부등식은 중간 항을 한 번만 계산한다. `when(test,a,b)`는 선택한 스칼라 식만 평가한다.
- 순회할 때마다 상수 시간과 공간만 쓰면 전체 합은 O(n) 시간과 O(1) 추가 공간을 쓴다. 결과가 다시 필요할 때는 [`collect`와 `distinct`](SEQUENCES.md)로 각각 순서 있는 수열과 중복을 제거한 집합을 만든다. 이때 결과 저장 공간이 든다.

## 같은 계산을 함수로 나누기

```ez
fn multiply(a: int, b: int) -> int:
    return a*b

bias = 3
shift: fn(int) -> int = lambda[bias: int](x: int) -> int: x+bias
double: fn(int) -> int = partial(multiply,2)
square: fn(int) -> int = x => x*x
score: fn(int) -> int = shift >> double >> square
bias = 100
print score(2), 2 |> shift |> double |> square
```

결과는 `100 100`이다. `shift`를 만들 때 3을 저장했으므로 2에 3을 더하고 두 배로 만든 뒤 제곱한다. `f >> g`는 두 함수를 연결하고 `x |> f`는 x에 f를 적용한다. `partial`은 왼쪽 인자를 선언할 때 고정한다. [함수 연결](FUNCTIONS.md)은 단계를 이을 때 중간 타입을 확인한다. 단계마다 벡터를 만드는 함수를 연결하면 그 벡터를 저장할 비용도 고려해야 한다.

## 생성한 값을 바로 소비하기

```ez
fn divisors(n: int) -> Generator<int>:
    for i in 1..=n:
        if n%i == 0:
            yield i

total = 0
for d in divisors(12):
    total += d
print total
```

1, 2, 3, 4, 6, 12를 차례로 더해 28을 출력한다. 이 예제는 양의 정수 n을 가정하며 후보 n개를 검사한다. 모든 약수를 담는 벡터를 만들지 않는다. [반복 전개](../compiler/streams.hpp)는 인자를 한 번 평가하고 `yield` 위치에 소비자 본문을 놓는다. 소비자가 `break`하면 이후 후보도 검사하지 않는다.

현재는 구체적인 스칼라 매개변수와 결과 타입, 범위 반복 하나, 선택적인 `if` 필터와 `yield` 지점 하나를 지원한다. 경계·조건·생성식은 매개변수와 반복 변수를 쓰는 산술·논리식이다. `for`에서 직접 호출해야 하며 실행을 멈춘 객체를 보관해 나중에 재개할 수 없다. [`each(xs)` 예제](../examples/functions/streams.ez)는 이름이 있는 0 기반 벡터의 값을 차례로 읽는다. [검사](../tests/test_streams.py)는 조기 종료와 입력값의 고정도 확인한다.

## 식의 의미를 유지하며 반복 줄이기

```ez
read s: string
for i in 0..<len(s) strategy prefix:
    seen = count(j in 0..<i where byte(s,j)==80)
    print seen
```

입력 `PAP`에서는 현재 문자의 **앞에** 있는 P의 개수인 0, 1, 1을 한 줄씩 출력한다. `reference`는 매번 앞부분을 다시 센다. `prefix`는 누적 실행을 요청하며 `auto`는 적용 조건에 따라 선택한다. 매회 읽을 수 있는 범위와 조건이 같다는 근거가 필요하다. [변환 규칙](OPTIMIZATION.md)과 [경계 검사](../tests/test_aggregates.py)를 참조한다. `ezc explain FILE`과 `ezc analyze FILE --json`에서 실제 선택 근거와 분석 범위를 확인한다.
