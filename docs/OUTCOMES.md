# Optional과 Result

값이 없을 수 있으면 `Optional<T>`, 실패의 이유도 돌려줘야 하면 `Result<T,E>`를 쓴다. [조회와 나눗셈 예제](../examples/functions/outcomes.ez)는 없는 인덱스를 기본값으로 처리하고, 0으로 나누기 전에 오류 문자열을 반환한다. 예상 출력은 다음과 같다.

```text
21 -1
zero divisor
42
21
```

`Some(value)`는 값이 있고 `None[T]()`는 값이 없다. 성공은 `Ok[T,E](value)`, 실패는 `Err[T,E](error)`로 만든다. 성공과 실패의 타입이 같아도 두 경우는 구별된다.
