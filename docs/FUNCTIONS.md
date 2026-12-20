# 함수 반환과 합성

[예제](../examples/functions/composition.ez)는 원래 값 3을 기억하는 함수와 두 배, 제곱을 연결해 100을 얻는다. 입력 1에 더하기와 두 배를 두 번 적용하면 22다.

~~~ez
fn offset<T: Integer>(by: T) -> fn(T) -> T:
    return lambda[by: T](x: T) -> T: x+by

fn multiply(a: int, b: int) -> int:
    return a*b

bias = 3
add: fn(int) -> int = offset(bias)
double: fn(int) -> int = partial(multiply,2)
square: fn(int) -> int = x => x*x
score: fn(int) -> int = add >> double >> square
bias = 100
print score(2), 2 |> add |> double |> square
~~~

- 함수 결과가 한 람다인 팩토리는 인자 전부를 선언 순서대로 한 번씩 값으로 캡처한다. 변수의 타입에서 제네릭을 결정한다. 같은 바인딩을 반복 실행할 때마다 새 지역 값을 만든다. 빌린 슬라이스나 가변 참조는 저장하지 않는다. 복제가 필요한 소유값은 명시적으로 clone을 쓴다.
- partial은 왼쪽 인자를 선언할 때 고정한다. 호출되지 않아도 초기식의 오류가 발생한다. 미리 바인딩한 함수에 적용할 수 있다. 화살표 식은 함수 타입이 주어진 인자 하나의 선언에서 타입을 가져온다.
- f >> g는 g(f(x)) 순서다. 왼쪽의 반환 타입과 오른쪽의 유일한 매개변수가 같아야 한다. 첫 단계가 실패하면 다음 단계에 진입하지 않는다. 익명 함수는 먼저 바인딩한다. 같은 캡처가 여러 연결을 통해 전달되면 동일한 지역 값을 참조한다.
- x |> f(a)는 f(x,a)와 동일하다. 각 단계의 인자, 중간 결과와 진단은 일반 호출 의미를 따른다. 배열을 반환하는 함수를 연결하면 실제 배열이 생성된다. 임의의 함수를 자동으로 융합하지 않는다.
- `fn` 특수화 중에 호출 대상이 결정되어야 한다. 런타임 선택과 컨테이너에는 [Closure](ESCAPING.md)를 쓴다. [지역 이동 캡처](LIFETIMES.md)도 지원한다. 모듈은 함수만 내보낸다.

[검사](../tests/test_composition.py)는 300개 입력의 독립 계산·IR·네이티브 결과, 초기식 오류와 거부 사례를 대조한다. C++20에 std::function이나 std::bind를 남기지 않는다.
