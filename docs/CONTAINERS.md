# M9 소유 컨테이너

## 실패와 소유권

중첩된 [선택값과 결과값](OUTCOMES.md)은 활성 값만 저장한다. 변경 가능한 [알고리즘 상태](STRATEGY.md)는 생성 이후 일반 값으로 복사할 수 없다. 한 번의 상태 구성 비용과 버전별 경로 저장 비용을 별도로 센다. 전체 배열을 복사하는 암묵적 슬라이스는 만들지 않는다.

다음 코드는 키 7에 빈 정수 벡터를 붙이고 값 42를 추가한다. 출력은 `1 42`다.

```ez
by: Map<int,Vector<int>>
put(by,7,Vector[int]())
push_back(by[7],42)
print len(by), by[7][0]
```

[전체 예제](../examples/m9/containers.ez)는 `Vector<Vector<Edge>>` 인접 리스트와 `Set<Pair<int,int>>`의 중복 제거를 함께 보여 준다. 출력은 `2 10`, `1 42`, `1 1`이다. 함수, 구조체, 타입 인자 표기는 [제네릭](GENERICS.md)을 참조한다.

## 선택과 비용

빈 컨테이너는 `v: Vector<int>` 또는 `v = Vector[int]()`로 만든다. `Vector[int](n,0)`은 0인 칸 n개를 만든다. 생성 시 채우기는 원소 수와 각 원소의 복사 비용에 비례한다. 아래 표는 원소 하나의 비교·복사·이동·해시 비용을 상수로 가정한다. 중첩 컨테이너나 긴 문자열에서는 실제 원소 비용을 곱한다.

| 타입 | 대표 연산 | 시간 |
|---|---|---|
| `Array<T>` | `Array[int](n,0)`, `a[i]`, `front`, `back` | 지정 크기 생성 O(n), 접근 O(1) |
| `Vector<T>` | `push_back`, `pop_back`, `reserve`, `v[i]` | 뒤에 추가 상각 O(1), 접근 O(1), 재할당 O(n) |
| `Slice<T>` | `slice(v,l,r)`, `s[i]` | 읽기 전용 연속 구간 대여 O(1) |
| `Pair<A,B>`, `Tuple<A,B,C>` | `Pair(x,y).first`와 `.second`, `Tuple(x,y,z)._0`부터 순서대로 | 필드 접근 O(1) |
| `Deque<T>` | `push_front`, `pop_front`, `push_back`, `pop_back`, `d[i]` | 양 끝과 임의 접근 O(1) |
| `Stack<T>`, `Queue<T>` | `push`, `pop`, 스택의 `top`, 큐의 `front`와 `back` | 양 끝 O(1) |
| `PriorityQueue<T>` | `push`, `pop`, 최대 원소 `top` | 변경 O(log n), 조회 O(1) |
| `Map<K,V>`, `Set<K>`, `Multiset<K>` | `put(m,k,v)`, `m[k]`, `insert(s,k)`, `contains`, `count`, `erase` | O(log n), 중복 일괄 처리 시 일치 수 추가 |
| `HashMap<K,V>`, `HashSet<K>` | 위의 단일 키 연산 | 평균 O(1), 최악 O(n) |
| `Bitset` | `Bitset(n)`, `b[i]`, `flip(b)`, `count(b)` | 비트 접근 O(1), 전체 뒤집기·개수 O(n) 상계 |
| `string` | `len(s)`, `byte(s,i)`, `slice(s,l,r)` | 바이트 접근 O(1), 부분 문자열 복사 O(r−l) |

- `len`과 `empty`는 컨테이너의 현재 크기와 비어 있는지 알려 준다. 새 순차 컨테이너의 인덱스는 0부터 시작한다. `indices`는 진입 시 끝 경계를 한 번 정한다. `sort`는 정렬 가능한 원소의 `Array`와 `Vector`를 O(n log n)에 정렬한다.
- `pop` 계열은 삭제만 한다. 꺼낼 값을 보관하려면 먼저 `top`, `front` 또는 `back`을 읽는다. 빈 컨테이너에서 잘못된 조회·삭제, 범위 위반, 없는 키의 `m[k]`는 Debug와 Release 모두 실행 오류다. 삽입과 교체에는 `put`을 사용한다.
- `keys`는 정렬된 새 벡터를 반환한다. 순서 컨테이너는 O(n), 해시 컨테이너는 정렬 포함 O(n log n)이다. `Multiset`은 같은 키를 여러 번 저장하며 `erase`가 해당 키를 모두 지운다. 해시 키는 `int`, `bool`, `string`으로 한정한다. 정렬 키는 이들 값과 순서가 정해진 필드로 이루어진 구조체·쌍·튜플도 지원한다.

## 소유권과 무효화

컨테이너는 값을 소유한다. 별도 사본이 필요하면 `b = clone(a)`로 원소를 재귀 복사한다. 원본을 그대로 다른 변수에 대입하거나 중첩 컨테이너에 넣으면 컴파일 오류다. 필드에 컨테이너가 들어 있는 구조체도 같은 규칙을 적용한다. 스칼라와 작은 값 구조체는 대입 시 복사한다. 함수 인자는 기본적으로 읽기 전용으로 빌리며 `mut Vector<T>`처럼 변경을 허용한 매개변수에는 쓸 수 있는 변수 하나를 넘긴다. 이 함수는 `void`를 반환한다. 같은 저장소를 한 호출에서 읽기·변경에 동시에 빌릴 수 없다.

`slice(v,l,r)`는 소유한 `Array` 또는 `Vector`의 반열린 구간을 빌린다. 시작 위치는 0으로 재설정한다. 슬라이스를 변수에 저장하거나 반환하지 못하며 호출 중에만 사용할 수 있다. 압축된 불리언 저장소는 슬라이스를 만들 수 없다. 재할당이나 삭제로 무효화될 수 있는 반복자·원소 참조를 호출 밖에 저장하는 문법은 제공하지 않는다. 반복 중 크기를 줄이면 이후 접근에서 범위를 다시 확인한다.

기존 `int[D]` 배열은 명목 도메인, 임의 하한, 다차원을 유지한다. 새 `Array<T>`는 0 기반 단일 축을 제공한다. 기존 `vector()`와 `int[]` 대여 규칙은 그대로 유지한다. 합성 타입의 `T[n]`은 0 기반 한 축과 초기값을 요구한다.

## 검증

```sh
ezc run examples/m9/containers.ez --release
python -B tests/test_generics.py --ezc build/ezc --cxx g++
python -B tests/test_generics.py --ezc build/ezc --cxx clang++
```

[회귀 검사](../tests/test_generics.py)는 시드 345910으로 생성한 1,024쌍을 Python 사전·집합·리스트와 대조한다. 두 프로필에서 빈 큐, 없는 키, 잘못된 크기와 인덱스를 확인한다. 비교는 동작 검증이며 수기 C++ 대비 성능 측정은 포함하지 않는다.
