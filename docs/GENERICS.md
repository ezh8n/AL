# 명시적 함수 특수화

```ez
struct Point:
    x: int
    y: int

fn earlier(a: Point, b: Point) -> bool:
    return a.x < b.x

from_here = Point(3,1)
```

구조체는 선언 순서의 정수 필드를 값으로 가진다. 같은 필드가 있어도 다른 이름으로 선언한 두 타입은 구분한다. `Point[n]`은 연속 배치한다. 형식 인자와 비교 함수를 동시에 넘기는 [실행 예제](../examples/manual/geometry/records.ez)와 [구간 연산 예제](../examples/library/ds/lazy_action.ez)를 참고한다.

```ez
fn pick<T,Before>(x: T, y: T) -> T:
    if Before(y,x):
        return y
    return x

fn less(x: int, y: int) -> bool:
    return x < y

print pick[int,less](7,3)
```

호출의 대괄호에는 타입 또는 함수 이름을 쓴다. 인자 추론은 하지 않는다. [특수화 단계](../compiler/specialize.hpp)는 함수와 실인자 이름 튜플을 키로 사용한다. 본문 전개 전에 키를 등록해 같은 인스턴스의 재귀 호출을 해석한다. 한 번역의 인스턴스 수는 512개까지다. 호출한 인스턴스마다 일반 함수와 같은 HIR 타입 검사와 반환 경로 검사를 한다. 사용하지 않은 제네릭 본문의 타입 오류는 인스턴스를 만들 때 드러난다. 정적 호출이며 함수 포인터 저장, 클로저, 사용자 정의 연산자, 제네릭 구조체 및 중첩 제네릭 타입은 지원하지 않는다.

[`ez.ds`](../stdlib/ds.ez)의 `lazy_init[Merge]`, `lazy_update[Merge,Apply,Compose]`, `lazy_query[Merge,Apply,Compose]`는 값과 태그를 정수로 받는다. `Compose(old,new)`는 이전 갱신 다음에 새 갱신을 한 결과를 반환해야 한다. `Apply(value,tag,width)`는 구간 길이를 반영한다. 결합법칙, 항등원, 작용의 분배 조건은 사용자가 만족시켜야 한다. 타입 검사만으로 이 대수적 성질을 보장하지 않는다.
