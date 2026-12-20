# ez 언어 코어

ez는 정적 타입을 검사한 뒤 독립된 C++20 소스로 변환하는 알고리즘 문제 풀이용 언어다. 이 문서는 풀이에서 새 동작을 추가할 때 **함수와 타입으로 표현할 부분, 모듈로 공유할 부분, 컴파일러의 분석이 필요한 부분**을 구분한다. 문법의 세부 규칙은 [문법](GRAMMAR.md)과 [타입](TYPE_SYSTEM.md)을 참조한다.

## 하나의 순회에 서로 다른 누산기 연결하기

```ez
fn fold<T>(v: Vector<int>, init: T, step: fn(T,int) -> T) -> T:
    acc = init
    for i in indices(v):
        acc = step(acc,v[i])
    return acc

fn add(a: int, x: int) -> int:
    return a+x

fn found(old: bool, x: int) -> bool:
    return old or x < 0

xs: Vector<int>
xs.push_back(4)
xs.push_back(-1)
print xs.fold(0,add), xs.fold(false,found)
```

출력은 `3 1`이다. 첫 호출의 누산기는 `int`, 둘째는 `bool`이다. `v`는 읽기 전용이고 `acc`는 호출마다 생기는 지역 값이다. `xs.fold(0,add)`는 `fold(xs,0,add)`와 같은 정적 호출이다. `found`가 참이 되어도 이 함수는 끝까지 돈다. 조기 종료가 필요할 때는 [`any` 집계](EXECUTABLE_PSEUDOCODE.md)나 명시적인 `break`를 쓴다.

`fold`와 `step`은 사용자가 붙인 이름이다. 타입 인자와 호출할 함수가 정해지면 컴파일러가 필요한 조합별로 본문을 검사하고 특수화한다. 새 누산기를 연결하는 데 컴파일러 수정이 필요 없다. 위 두 조합은 원소 n개를 각각 한 번 순회하며 추가 저장 공간은 O(1)이다. 누산기를 긴 문자열로 바꾸면 문자열 복사 비용까지 다시 계산해야 한다.

## 어느 층이 무엇을 맡는가

| 구분 | 공통 규칙 또는 구현 | 사용자가 바꿀 수 있는 부분 |
|---|---|---|
| 값과 제어 흐름 | 명시적 수치 변환, 조건·반복, 좌표 범위, 대입과 대여 | 구조체, 열거형, 지역 상태와 전이 |
| [정적 조합](GENERICS.md) | 타입·정수 상수 인자, 함수 서명, 트레이트 요구사항, 호출 대상 결정 | 타입에 맞는 연산 구현, 람다와 값 캡처, 부분 적용과 함수 합성 |
| [컨테이너](CONTAINERS.md) | 원소 타입, 인덱스·키 검사, 소유권, 기본 저장소의 C++20 표현 | 원소·키·노드 타입과 저장소 조합 |
| [모듈](MODULE_SYSTEM.md) | 가져오기, 별칭, 이름 충돌과 순환 검사 | 지역 파일의 함수, [탐색](TRAVERSAL.md), [구간 연산](AGGREGATION.md), [계산 순서](SCHEDULES.md) |
| 분석과 변환 | [계약](CONTRACTS.md), [효과와 비용](COST_INFERENCE.md), [전략 선택](EXECUTION_PLAN.md) | 전제, 관측할 결과, 참조 계산과 허용할 실행 방식 |

일반 함수는 인자에 대한 연산을 묶는다. `mut` 매개변수는 호출 동안 원본을 바꿀 권한을 요구한다. `with rollback`은 블록을 벗어나는 모든 정상 경로에서 복원 함수를 호출한다. 예를 들어 [탐색 경로](../examples/functions/rollback.ez)의 길이만 저장하고 끝에 추가한 값만 지우면 된다. 앞쪽 원소를 덮어쓰는 연산을 더한다면 길이 복원만으로는 원래 값을 되찾을 수 없다.

## 남겨 둔 전용 기능

- `int[D]`는 좌표의 선언과 하한을 유지한다. `Array<T>`는 0부터 시작하는 한 축을 갖는다. `Fixed<T,N>`은 작은 저장소의 크기까지 타입에 담는다. 용도에 맞게 선택한다.
- `dsu`·`fenwick`·`segtree`에는 [전용 검사와 코드 생성](STDLIB.md)이 남아 있다. 사용자가 결합 연산이나 갱신 법칙을 직접 정의할 때는 [ez.aggregation](../stdlib/aggregation.ez)을 쓸 수 있다.
- `algorithm`과 `dp`는 연산의 의미와 의존성을 분석기에 전달한다. [실행 계획](EXECUTION_PLAN.md)은 인식하는 식과 후보 안에서만 전략을 선택한다. 사용자 함수나 모듈을 임의의 최적화 후보로 등록하는 일반 규칙은 없다.
- [생성기](../examples/functions/streams.ez)는 지원하는 범위 반복과 소비자를 한 번의 순회로 전개한다. 일반 함수의 결과가 벡터이면 `|>`로 연결해도 반환 벡터의 생성 비용이 남을 수 있다.

## 검증 순서

먼저 `ezc check FILE`로 연결한 타입을 검사한다. `ezc emit FILE --release`로 실제 제출 코드의 반복·호출·저장을 보고 `ezc run FILE --debug`로 경계 입력과 계약을 확인한다. 서로 다른 전략은 같은 입력에서 비교한다. [성능 자료](COMPOSITION_BENCHMARKS.md)는 생성 코드의 형태, 출력 일치, 시간과 최대 RSS를 구분해 기록한다.
