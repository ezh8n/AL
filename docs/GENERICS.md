# 타입·상수·함수를 매개변수로 쓰기

## 타입에 포함되는 길이

[행렬](../examples/m9/matrix.ez)의 `Matrix<T, const R: int, const C: int>`는 `Fixed<Fixed<T,C>,R>` 필드를 둔다. 생성 인자에서 원소 타입과 차원을 함께 추론한다. 구조체 상수는 음이 아닌 정규 십진 정수이고 서로 다른 차원은 별개의 타입이다. 상수 인자의 값은 메서드 안의 산술식과 다른 제네릭의 인자로 사용할 수 있다.

`Fixed[T,N]()`은 기본값으로 채운 고정 저장소다. 원소는 수치, bool 또는 Fixed이며 중첩된 한 저장소의 전체 스칼라 수를 1~4096으로 제한한다. 크기가 상수인 작은 행렬을 대상으로 한다. C++20의 std::array에 대응하며 원소 저장을 위한 별도 힙 할당은 없다. 기존 소유값 복제는 clone으로 명시한다. 접근 검사와 쓰기 가능한 대여 규칙은 그대로다.

`grid.store(1,2,x)`는 `store(grid,1,2,x)`와 같은 정적 호출이다. 수신자는 첫 인자의 타입과 변경 권한을 따라야 한다. 호출 대상은 정적으로 결정한다. 타입과 상수를 직접 적으려면 `grid.lookup[i32,2,3](1,2)`처럼 쓴다. [검사](../tests/test_fixed.py)는 두 호출 형태가 생성한 C++20이 같은지 확인한다.

## 타입 추론과 구조체

함수와 구조체에 여러 타입 매개변수를 선언할 수 있다. 호출 시 타입을 결정할 수 있으면 대괄호와 인자를 모두 생략한다.

```ez
struct Cell<T>:
    value: T

struct Entry<K: Ordered,V>:
    key: K
    item: Cell<V>

fn first<K,V>(x: Entry<K,V>) -> K:
    return x.key

entry = Entry("answer",Cell(42))
print first(entry), entry.item.value
```

이 코드는 `answer 42`를 출력한다. [실행 예제](../examples/m9/generics.ez)는 명시적 타입 인자와 재귀 호출까지 다룬다. 결과는 `answer 43 1`과 `9`다.

## 타입 인자와 제약

`T: Copy + Integer + Add`는 구조적 소유권 검사와 사용자 연산을 결합한다. [제약 목록](BOUNDS.md)은 구조체와 열거형에도 적용된다.

- 선언은 `Entry<string,int>`, 명시적 호출은 `Entry[string,int]("answer",Cell(42))`로 쓴다. 호출 안에 타입을 중첩할 때도 `id[Cell[int]](cell)`처럼 대괄호를 쓴다. 비교 연산의 꺾쇠괄호와 구분하기 위한 규칙이다.
- 생성자의 각 필드나 함수의 각 매개변수를 실제 인자의 정적 타입과 맞춘다. `Entry<K,V>`와 `Entry<string,int>`를 맞추면 `K=string`, `V=int`가 된다. 같은 매개변수가 서로 다른 타입으로 추론되면 컴파일 오류다. 반환 타입만으로 추론하거나, 인자의 일부만 명시하거나, 자동으로 타입을 변환하지 않는다.
- `T: Integer`는 int와 폭이 명시된 정수 타입을 받는다. `T: Ordered`는 여기에 string, char, f32, f64를 더하고 `T: Scalar`는 bool도 받는다. 제약을 생략해도 특수화한 본문의 연산은 모두 검사한다. 예를 들어 `x+x`를 쓰는 함수에 bool을 넣으면 거부한다.
- 기존 `choose[int,less]`처럼 함수 이름을 인자로 넘기는 방식은 명시적으로 사용한다. 기존 배열은 `int[]` 또는 `mut int[]` 매개변수로 빌린다. [새 컨테이너](CONTAINERS.md)는 `Vector<T>` 안의 `T`도 추론한다.

## 함수를 바꾸는 두 방법

한 번 호출할 때마다 연산을 바꾸려면 `step: fn(T,T) -> T` 같은 [정적 함수 인자](STATIC_FUNCTIONS.md)를 받는다. 같은 타입의 두 호출도 다른 함수를 넘길 수 있다. 함수 서명을 맞추고 [값 캡처](CAPTURES.md), [부분 적용과 연결](FUNCTIONS.md)을 사용할 수 있다. 호출 시점에 입력값으로 함수 대상을 선택하지는 않는다.

여러 연산을 하나의 조건으로 요구할 때는 `trait`를 쓴다. 아래 코드에서 `join`은 두 원소를 합치는 데 필요한 연산만 요구한다.

```ez
trait Combine<T>:
    fn combine(a: T, b: T) -> T

fn plus(a: int, b: int) -> int:
    return a+b

impl Combine<int>:
    combine = plus

fn join<T: Combine>(a: T, b: T) -> T:
    return T::combine(a,b)

print join(5,8)
```

출력은 `13`이다. [벡터 축약 예제](../examples/functions/traits.ez)는 같은 방식으로 `identity`까지 요구한다. `trait`의 타입 매개변수는 하나다. `impl`은 각 항목을 프로그램에 선언된 구체적인 ez 함수에 한 번씩 연결한다. 구현이 사용되지 않아도 선언한 서명과 대조한다. 특수화한 함수에서 호출 대상을 결정하므로 런타임에 구현을 찾는 테이블이 필요 없다.

[트레이트와 열거형](TRAITS.md)의 검사 범위에는 누락·중복·타입 불일치가 들어간다. 포괄 구현, 겹치는 구현 사이의 우선순위, 동적 트레이트 객체는 지원하지 않는다. `Combine`이 덧셈과 같은 대수 법칙을 따른다고 추론하지도 않는다. 노드 병합과 갱신을 조합하려면 [법칙과 순서](AGGREGATION.md)를 별도로 확인한다.

## 저장과 실행

각 구조체 선언과 타입 인자 조합은 고유한 타입이다. 필드 구성이 같아도 서로 다른 선언의 값을 대입할 수 없다. 필드는 이름으로 조회하고 선언 순서대로 초기화한다. 보통의 정수 필드 구조체는 기존 고정 크기 표현을 유지한다. 여러 타입이 섞인 구조체는 정적 필드 배치를 사용한다.

자기 자신을 값으로 무한히 포함하는 선언은 거부한다. `Node` 안에 `Vector<Node>`만 거쳐 같은 타입을 넣는 경우도 포함한다. [단일 소유 연결](../examples/functions/nodes.ez)은 `Box<Node<T>>`를 통해 크기가 고정된 간접 참조를 둔다. 그래프에서는 벡터의 정점 번호를 연결에 사용할 수 있다. 현재 모듈은 함수만 공개하므로 사용자 정의 구조체는 주 소스에 선언한다.

컴파일러는 타입·상수·정적 함수 대상이 같은 특수화를 재사용한다. 명시적 호출과 추론 호출은 같은 캐시를 사용한다. 재귀 호출도 같은 인스턴스로 연결할 수 있다. 사용하지 않은 제네릭 본문의 모든 타입 조합을 검사하지는 않는다. 함수 인스턴스 512개, 합성 타입 1,024개, 타입 전개 노드 4,096개를 상한으로 둔다. C++20 출력은 도달 가능한 함수와 사용한 컨테이너의 헤더를 선택한다.

## 확인 방법

```sh
ezc run examples/m9/generics.ez --release
python -B tests/test_generics.py --ezc build/ezc --cxx g++
python -B tests/test_fixed.py --ezc build/ezc --cxx g++
python -B tests/test_traits_choices.py --ezc build/ezc --cxx g++
```

[회귀 검사](../tests/test_generics.py)는 특수화·인자 추론·제약 오류와 컨테이너 연산을 함께 검사한다. 명시적 타입과 추론 타입의 결과를 확인하며, 함수가 반환한 중첩 구조체의 필드와 서로 다른 타입의 순서를 바꾼 결과도 검사한다.
