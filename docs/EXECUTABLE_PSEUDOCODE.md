# 수열 집계와 실행 전략

## 계산 방법을 바꿔도 유지되는 식

구간 합의 실행 가능한 의미를 [원소별 산술](STRATEGY.md)에 고정하면 같은 연산 기록을 여러 구현에 적용할 수 있다. [함수 인자](STATIC_FUNCTIONS.md)는 사용자가 정의한 계산을 정적 순회에 연결한다. [배낭 DP](DP_STRATEGIES.md)는 가치를 읽지 않는 분기와 관측 행까지 보존해야 한다. 익명 함수는 비캡처 부분집합으로 제한한다. 집합·슬라이스 표기에는 아래의 기존 순회와 명시적 수집 규칙을 사용한다.

순서가 있는 수열이 필요하면 `collect`, 같은 값을 한 번만 보관하면 `distinct`를 쓴다. [두 변수 순회](SEQUENCES.md)로 좌표와 값을 함께 받을 수 있다. 집계만 필요하면 아래의 직접 축약으로 컨테이너 생성을 피한다.

```ez
read n: int
read a: int[1..=n]
print sum(x*x for x in a where x > 0)
print product(a[i] for i in indices(a) where 0 < a[i] <= 5)
print any(x in a where x < 0), all(x in a where x >= 0)
print sum(y for y in slice(a,1,n+1))
```

`sum`, `product`, `min`, `max`는 식과 순회 변수를 `for`로 분리한다. `count`, `any`, `all`은 조건을 직접 받는다. `where` 생략은 참이다. 범위는 `l..<r`, `l..=r`, `indices(a)`, 이름을 가진 1차원 정수 배열 또는 바이트 문자열이다. 수열은 중복을 유지한다. 집합과 달리 같은 값도 매번 평가한다. 순회 변수를 중첩 집계에 사용할 수 있다. `slice(a,l,r)`를 집계의 순회 대상으로 쓸 때에는 새 배열을 만들지 않고 논리 좌표의 반열린 부분 구간을 검사하고 순회한다. 문자열의 원소 값은 0~255의 바이트다.

경계는 진입 시 왼쪽부터 한 번씩 계산한다. 조건을 통과한 원소만 계산하고 오름차순으로 왼쪽부터 축약한다. 빈 합·개수는 0, 빈 곱은 1, 빈 `any`는 거짓, 빈 `all`은 참이다. 빈 최솟값·최댓값은 실행 오류다. `any`와 `all`은 결과가 정해지면 중단한다. 연쇄 부등식은 중간 항을 한 번만 평가하고 거짓 이후 항을 건너뛴다. `when(test,a,b)`는 선택한 스칼라 분기만 평가한다. 원소 수 n에 대해 상수 시간 식을 합산하면 시간 O(n), 추가 공간 O(1)이다.

```ez
read s: string
for i in 0..<len(s) strategy prefix:
    seen = count(j in 0..<i where byte(s,j)==80)
    print seen
```

전략은 직접 순회 `reference`, 누적 실행 요청 `prefix`, 기본 `auto`다. `ezc explain file.ez`, `ezc analyze file.ez --json`에서 선택 이유와 범위를 볼 수 있다. [변환 근거](OPTIMIZATION.md) · [검증기](../tests/test_aggregates.py).

새 문법은 중간 결과를 물질화하지 않는 집계에 초점을 둔다. 일반적인 무한 집합, 패턴 분기나 임의 자료형의 리스트 컴프리헨션을 지원한다고 가정하지 않는다.
