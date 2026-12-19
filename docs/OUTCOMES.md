# Optional과 Result

값이 없을 수 있으면 `Optional<T>`, 실패의 이유도 돌려줘야 하면 `Result<T,E>`를 쓴다. [조회와 나눗셈 예제](../examples/functions/outcomes.ez)는 없는 인덱스를 기본값으로 처리하고, 0으로 나누기 전에 오류 문자열을 반환한다. 예상 출력은 다음과 같다.

```text
21 -1
zero divisor
42
21
```

`Some(value)`는 값이 있고 `None[T]()`는 값이 없다. 성공은 `Ok[T,E](value)`, 실패는 `Err[T,E](error)`로 만든다. 성공과 실패의 타입이 같아도 두 경우는 구별된다.

## 만들기와 꺼내기

| 용도 | `Optional<T>` | `Result<T,E>` |
|---|---|---|
| 값 저장 | `Some(x)`, `Some[T](x)`, `Optional[T](x)` | `Ok[T,E](x)` |
| 부재 또는 오류 | `None[T]()`, `Optional[T]()` | `Err[T,E](e)` |
| 경우 확인 | `is_some(v)`, `is_none(v)` | `is_ok(v)`, `is_err(v)` |
| 성공 값 | `unwrap(v)` | `unwrap(v)` |
| 오류 값 | 해당 없음 | `unwrap_err(v)` |
| 성공 값 또는 기본값 | `unwrap_or(v, fallback)` | `unwrap_or(v, fallback)` |

`x: Optional<int>`는 비어 있는 상태로 시작한다. `None`에는 원소 타입을 적어야 한다. `Result`는 성공과 오류 타입을 모두 적고 어느 경우인지 선택해 초기화한다.

`unwrap`에 `None`이나 `Err`를 넘기거나 `unwrap_err`에 `Ok`를 넘기면 Debug와 Release 모두 해당 행에서 실행 오류로 종료한다. 종료 코드는 2다. 기본값은 정확히 `T`여야 한다. `unwrap_or`도 일반 함수처럼 두 인자를 왼쪽부터 평가하므로 `unwrap_or(Some(7),1/0)`은 실패한다. 비용이 크거나 실패할 수 있는 식은 필요한 분기에서만 계산한다.

```ez
v = Some(7)
if is_some(v):
    print unwrap(v)
else:
    print -1
```

## 중첩과 소유권

`Some(None[bool]())`는 바깥 값만 존재한다. `Map<int,Result<Optional<int>,int>>`처럼 여러 단계로 중첩하면 각 단계에서 경우를 확인해야 한다. 현재는 이 두 타입과 명시적 분기를 지원한다. 사용자 정의 합 타입, 패턴 매칭, 자동 오류 전파는 지원 범위 밖이다.

`Vector` 등 저장소를 소유하는 값에는 [컨테이너의 복제 규칙](CONTAINERS.md)이 그대로 적용된다. 기존 벡터를 담을 때는 `Some(clone(rows))`를 쓴다. `unwrap`으로 꺼낸 벡터는 읽을 수 있으며 수정용 복사본이 필요하면 명시적으로 복제한다. 소유 값에 대한 `unwrap_or`와 빌린 `Slice`를 내부 값으로 저장하는 코드는 컴파일 단계에서 거부한다.

```ez
cell = Some(Vector[int](2,7))
other = clone(unwrap(cell))
other[0] = 10
print unwrap(cell)[0], other[0]  # 7 10
```

생성되는 C++20은 사용한 타입에 따라 `std::optional`과 `std::variant`를 포함한다. 경우 확인과 접근 검사는 O(1)이다. 저장 공간은 가장 큰 내부 값과 경우 표시, 정렬에 필요한 공간을 포함한다. 내부 값의 생성, 소유 저장소 할당, 명시적 복제에는 해당 타입의 비용이 따로 든다.

## 재현

[회귀 검사](../tests/test_outcomes.py)는 [정적 함수와 람다](STATIC_FUNCTIONS.md) 조합, 중첩 값, 소유권과 인자 평가 순서를 확인한다. 잘못된 코드 21개와 생성 입력 256개, 프로필별 실행 오류 5개를 검사한다. 실행 결과는 Python에서 계산해 GCC와 Clang으로 빌드한 Debug·Release 제출본에 대조한다. 복합 타입은 현재 IR 참조 해석기의 검증 범위 밖이다.

```sh
python3 -B tests/test_outcomes.py --ezc build/ezc --cxx g++
python3 -B tests/test_outcomes.py --ezc build/ezc --cxx clang++
```
