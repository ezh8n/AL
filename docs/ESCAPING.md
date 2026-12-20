# 호출자의 범위를 벗어나는 클로저

[예제](../examples/functions/escaping.ez)는 입력에 따라 다른 함수를 반환하고, 지역 벡터를 넘겨 받은 함수도 같은 목록에서 호출한다. `Closure<A,B,R>`의 마지막 타입 R은 결과이고 앞쪽 타입은 순서대로 인자다. `Closure<R>`은 인자가 없다. 기존 `fn(A) -> R`은 계속 정적으로 특수화한다.

```ez
fn offset(n: int) -> Closure<int,int>:
    return closure(lambda[n: int](x: int) -> int: x+n)

fs: Vector<Closure<int,int>>
fs.push_back(offset(4))
add = offset(5)
print invoke(fs[0],10), add(10)
```

두 결과는 14, 15다. `closure`는 타입을 명시한 람다 또는 이름 있는 ez 함수에서 값을 만든다. 이름 있는 지역 함수 값은 바로 호출할 수 있다. `invoke`는 원소, 필드 또는 함수가 방금 반환한 결과도 받는다. 매개변수, 반환값, 중첩 환경, 구조체와 벡터에서 같은 시그니처를 검사한다. 함수 인자가 서로 다른 클로저는 한 벡터에 넣을 수 없다. 기존 코드의 `closure` 함수·생성자·열거형 태그가 내장 형식보다 우선한다. 전역 함수와 지역 함수 값의 이름이 같으면 `invoke(f,x)`로 지역 값을 호출한다.

## 소유와 평가

- 호출 시 배열 원소 등 스칼라는 뒤 인자를 계산하기 전에 값으로 고정한다. 임시 레코드의 함수 필드도 호출까지 소유한다. 각 초기식은 생성 시점에 왼쪽부터 한 번 실행한다. 읽기 참조와 Slice는 탈출할 수 없다. 기존 소유값의 스냅샷은 `clone`이 필요하다. 클로저도 소유값으로 취급한다.
- `return closure(lambda[move v: Vector<int>](i: int) -> int: v[i])`는 현재 블록 소유값을 넘긴다. 같은 블록에서 새로 만드는 바인딩이나 직접 반환하는 위치만 허용한다. 빌린 매개변수, 참조 캡처가 남은 값, 이동 후의 사용은 거부한다. 이동 후 접근 불가 규칙은 [지역 함수](LIFETIMES.md)와 공유한다.
- 호출 대상과 인자를 한 번씩 순서대로 평가한다. 비어 있는 `Closure[int,int]()`를 호출하면 호출 줄에서 실행 오류가 난다. 환경을 쓰기 가능한 참조로 노출하지 않는다. 런타임 호출 대상의 비용 상계는 UNKNOWN으로 남긴다.
- [특수화](../compiler/closure_lift.hpp)에서 람다 본문을 일반 함수로 만든다. [타입 검사](../compiler/closure_sema.hpp)가 구성과 호출의 시그니처, 이동을 확인한다. 중간 표현에서 구성 연산에 대상 함수 ID를 남겨 미사용 함수 제거 시 보존한다.
- [네이티브 표현](../compiler/closure_cpp.hpp)은 프로그램의 도달 가능한 생성 위치를 시그니처별로 조사한다. 전부 캡처가 없거나 int·bool 한 개이고 외부 코드가 없으면 함수 포인터와 정수 한 칸에 저장한다. 다른 환경은 소유하는 C++20 표준 함수 객체를 쓴다. 힙 할당이 필요할 수 있고 `clone`은 환경을 복제한다. 이 간접 호출 비용은 저장 가능한 값에만 생긴다.

## 대조 및 실측

[검사](../tests/test_escaping.py)는 독립 계산 384개씩, 두 프로필, 이동·복사 및 벡터 재할당, 제네릭 팩토리, 중첩 반환, void, 진단 16개와 실행 오류 3개를 확인한다. 기존 스칼라 IR 해석기는 소유 복합값을 실행하지 않으므로 독립 정답과 네이티브 실행을 비교한다.

[측정기](../benchmarks/escaping.py)는 같은 연산을 하는 C++20 표준 함수 객체와 [저장형 ez](../benchmarks/escaping.ez)를 비교한다. 256개 함수를 만들고 4,096,000회 호출했다. WSL2 CPU 4에서 -O2, 예열 2회와 순서를 번갈아 바꾼 12회의 시간 및 실행별 최대 RSS 중앙값이다.

| 구현 | 시간비 | RSS비 |
|---|---:|---:|
| [GCC 일반 저장](../benchmarks/results/escaping-initial-gcc.json) | 1.008 | 1.019 |
| [Clang 일반 저장](../benchmarks/results/escaping-initial-clang.json) | 1.321 | 1.038 |
| [GCC 작은 환경](../benchmarks/results/escaping-gcc.json) | 1.065 | 1.032 |
| [Clang 작은 환경](../benchmarks/results/escaping-clang.json) | 0.991 | 1.014 |

Clang의 수기 기준 중앙값도 23.59ms에서 18.96ms로 바뀌었다. 회차 사이의 부하 차이가 있어 시간비 변화 전체를 최적화 효과로 볼 수 없다. 이 측정은 큰 소유 환경을 복제하는 비용을 포함하지 않는다.
