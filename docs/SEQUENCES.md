# 수열과 집합 만들기

[같은 입력에서 양수와 서로 다른 양수를 구하는 예제](../examples/m10/sequences.ez)는 정수열을 한 번 입력받아 두 컬렉션을 만든다.

```ez
read n: int
read a: int[1..=n]
positives = collect(x for x in a where x > 0)
unique = distinct(x for x in positives)
print len(positives), len(unique)
print sum(i*x for (i,x) in a where x > 0)
ordered = keys(unique)
for i in indices(ordered):
    print ordered[i]
```

입력 `6 3 -1 3 0 4 3`에서 양수는 4개이며 서로 다른 양수는 3과 4다. 양수에 원래 위치를 곱한 합은 1×3 + 3×3 + 5×4 + 6×3 = 50이다. 출력은 다음과 같다.

```text
4 2
50
3
4
```

## 식과 저장 방식

| 표현 | 값 | 동작 |
|---|---|---|
| `collect(x*x for x in a where x > 0)` | `Vector<int>` | 순회 순서와 중복을 보존한 새 벡터 |
| `distinct(x*x for x in a where x > 0)` | `Set<int>` | 계산 결과가 같은 원소를 하나만 남기는 새 집합 |
| `sum(x*x for x in a where x > 0)` | `int` | 채택한 값을 순서대로 합산하며 결과 컨테이너를 만들지 않음 |
| `count((i,x) in a where i == x)` | `int` | 위치와 값이 같은 원소 수 |
| `collect(i for i in 1..=n where i%2 == 0)` | `Vector<int>` | 범위에서 짝수만 선택 |

`where`를 생략하면 모든 원소를 선택한다. 조건은 `bool`이다. 결과 식에 `int`, [폭 지정 정수·실수](CONTAINERS.md)를 쓰면 `sum`, `product`, `min`, `max`의 결과도 그 타입을 유지한다. `collect`와 `distinct`는 결과 식의 타입 T를 보존해 각각 `Vector<T>`와 `Set<T>`를 만든다. 여기에는 문자열, char, 정렬 가능한 쌍·튜플·값 구조체도 허용한다. `bool` 자체를 수집하는 식은 지원하지 않는다. 한 위치에서 값을 읽고 조건을 먼저 평가한 다음 참인 경우에만 결과 식을 한 번 계산한다. `distinct`는 이 계산을 마친 값을 집합에 삽입한다. 같은 값이 이미 들어 있어도 조건 평가와 계산은 건너뛰지 않는다. 결과가 비면 각각 길이가 0인 벡터와 빈 집합을 돌려준다.

두 결과는 입력과 독립된 소유 값이다. `collect` 결과는 `push_back` 및 0부터 시작하는 인덱스를 지원한다. `distinct` 결과에는 `contains`, `insert`, `erase` 등을 적용한다. `keys(s)`로 오름차순 키를 꺼내면 별도의 벡터가 만들어진다. 정렬과 중복 제거가 필요할 때만 이 비용을 지불한다.

## 순회 범위와 이름

- `for x in a`의 `a`는 이름이 있는 일차원 정수 배열, 문자열 또는 인덱스로 접근하는 시퀀스다. `Array<T>`, `Vector<T>`, `Deque<T>`, `Slice<T>`의 원소를 읽을 때 T의 폭과 부호를 유지한다. 정적 순서가 있는 값 구조체의 필드도 읽을 수 있다. 예를 들어 `sum(e.weight for e in edges)`는 각 간선의 가중치 타입으로 더한다. 문자열 원소는 UTF-8 바이트의 정수값 0~255다. 직접 식을 순회하려면 먼저 변수에 바인딩한다.
- `for (i,x) in a`는 논리 인덱스 i와 해당 원소의 값 x를 함께 바인딩한다. 음수 하한과 명목 도메인도 i에서 유지된다. 이 문법은 집계·수집 식의 원소 순회에 적용한다. 일반 문장 `for`와 구분한다.
- `for (i,x) in slice(a,l,r)`는 원래 인덱스 [l,r)를 순서대로 방문한다. 이 식은 구간을 복사하지 않는다. 앞서 함수에 전달한 `Slice<int>` 매개변수 자체의 인덱스는 0부터 시작한다. 구간이 뒤집히거나 원래 범위를 벗어나면 실행 오류다.
- `for i in indices(a)`, `for i in l..<r`, `for i in l..=r`는 i 하나를 바인딩한다. 범위와 `indices`에 인덱스·원소 두 이름을 함께 쓸 수 없다.
- 이름은 조건과 결과 식에서만 유효하며 입력 범위는 바깥 범위의 이름으로 먼저 해석한다. 바깥 변수를 같은 이름으로 가릴 수 있다. 같은 쌍 안에서 중복된 이름은 허용하지 않는다.

## 비용과 한계

n개를 순회하고 m개가 조건에 맞으며 서로 다른 결과가 u개라고 하자. 조건과 결과 식의 한 번 평가 비용이 상수일 때 `collect`는 분할 상환 O(n) 시간과 O(m) 결과 공간, `distinct`는 O(n + m log(u+1)) 시간과 O(u) 결과 공간을 쓴다. 중첩 집계나 사용자 함수 호출 비용은 별도로 더한다. 스칼라 집계는 결과 컬렉션을 만들지 않는다. 예를 들어 합만 필요하면 `sum(x for x in a where p)`로 한 번에 계산할 수 있다.

`ezc analyze`의 현재 전체 비용 분석 범위를 벗어난 프로그램은 `UNKNOWN`을 유지한다. `ezc profile`의 논리적 반복·접근 횟수에는 순회가 반영된다. C++ 컨테이너 내부의 할당 횟수나 트리 비교 횟수는 이 지표의 대상이 아니다. [회귀 검사](../tests/test_sequences.py)에서 독립 기준 계산과 빈 수열, 중복, 필터 평가 순서, 범위·타입 오류, Debug와 Release를 대조한다.

```sh
printf '6 3 -1 3 0 4 3\n' | ezc run examples/m10/sequences.ez
python3 -B tests/test_sequences.py --ezc build/ezc --cxx g++
python3 -B tests/test_sequences.py --ezc build/ezc --cxx clang++
```
