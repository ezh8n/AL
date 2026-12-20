# 컨테이너 선택과 소유권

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
| `Fixed<T,N>` | `Fixed[i32,3]()`, `a[i]`, `len`, `sort` | 기본값 초기화 O(N), 접근 O(1), 크기 고정 |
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

- `len`과 `empty`는 컨테이너의 현재 크기와 비어 있는지 알려 준다. 새 순차 컨테이너의 인덱스는 0부터 시작한다. `indices`는 진입 시 끝 경계를 한 번 정한다. `sort`는 정렬 가능한 원소의 `Fixed`, `Array`, `Vector`를 O(n log n)에 정렬한다.
- `pop` 계열은 삭제만 한다. 꺼낼 값을 보관하려면 먼저 `top`, `front` 또는 `back`을 읽는다. 빈 컨테이너에서 잘못된 조회·삭제, 범위 위반, 없는 키의 `m[k]`는 Debug와 Release 모두 실행 오류다. 삽입과 교체에는 `put`을 사용한다.
- `keys`는 정렬된 새 벡터를 반환한다. 순서 컨테이너는 O(n), 해시 컨테이너는 정렬 포함 O(n log n)이다. `Multiset`은 같은 키를 여러 번 저장하며 `erase`가 해당 키를 모두 지운다. 정렬·해시 키는 `int`, `bool`, `string`, `char`, 폭 지정 정수, `f32`, `f64`와 이들로 구성된 구조체·쌍·튜플을 지원한다. 벡터나 Box를 필드로 가지면 정적 순서가 없어 키로 사용할 수 없다.

## 크기를 타입에 담을 때

```ez
rows = Fixed[Fixed[i32,3],2]()
rows[1][2] = i32(41)
print rows.len(), rows[0].len(), rows[1][2], rows[0][0]
```

출력은 `2 3 41 0`이다. 안쪽 크기 3은 열, 바깥 크기 2는 행이다. [행렬 예제](../examples/m9/matrix.ez)는 같은 저장소를 구조체에 담고 `grid.store(1,2,i32(41))`처럼 갱신한다. `store(grid,1,2,i32(41))`와 같은 함수를 호출하므로 수신자도 첫 매개변수의 대여 규칙을 따른다. [동등성 검사](../tests/test_fixed.py)는 두 표기의 C++ 출력까지 대조한다.

`Fixed`의 원소는 수치 타입, `bool` 또는 다른 `Fixed`다. 중첩된 전체 스칼라 수는 1~4,096개다. `std::array`에 대응하며 원소를 위한 별도 힙 할당은 없다. 지역 배열을 재귀 호출마다 만들면 동시에 살아 있는 프레임 수만큼 저장 공간이 든다. 길이는 타입의 일부이므로 `Fixed<int,2>`에 `Fixed<int,3>`을 복제해 넣을 수 없다. 길이 변경과 `clear`도 허용하지 않는다.

크기를 입력으로 받으면 `Array<T>`, 끝에서 자주 늘리면 `Vector<T>`를 쓴다. 이 둘은 소유한 연속 구간을 `Slice<T>`로 빌려 줄 수 있다. `Fixed`를 같은 방법으로 빌리지는 못한다. 1부터 시작하는 축이나 음수 하한을 보존해야 하는 정수 표에는 [`int[D]`](TYPE_SYSTEM.md)를 쓴다.

## 키와 집계의 폭

[폭 지정 예제](../examples/m9/widths.ez)는 `Vector<Edge<i64>>`에서 가중치 합 42를 구한다. 이어서 `HashMap<Pair<u128,i8>,Vector<u16>>`에 하위 64비트가 같은 두 키를 넣는다. `keys`로 꺼낸 순서대로 출력하면 `1 7`과 `18446744073709551617 50`이다.

- i8·i16·i32·i64·i128, u8·u16·u32·u64·u128의 폭과 부호는 원소를 넣고 꺼낼 때 유지한다. [수치 타입 규칙](TYPE_SYSTEM.md)에 따라 기본 `int`에서 다른 폭으로 바꾸려면 명시적 변환이 필요하다. 인덱스와 크기는 `int`다.
- 128비트 키는 두 64비트 부분을 모두 사용한다. 구조체는 선언한 필드 순서로, 쌍과 튜플은 위치 순서로 각 값을 처리한다. 비교에는 원래 키 전체를 사용한다. 문자열 길이와 필드 수가 커지면 키 처리 비용도 커진다. `Fixed`, `Optional`, 사용자 열거형은 정렬·해시 키가 될 수 없다. 일반 정수와 문자열 키는 기존 표준 컨테이너를 유지한다. 보조 코드는 넓은 키 또는 복합 키를 쓰는 제출본에만 들어간다.
- [원소 집계](SEQUENCES.md)에서 `sum`과 `product`는 각 단계마다 결과 식의 타입으로 계산한다. `Vector<u8>`의 값이 255와 1일 때 `sum(x for x in v)`는 두 프로필 모두 오버플로 오류다. `sum(u64(x) for x in v)`는 u64 값 256을 반환한다. 좁은 합을 계산한 후 변환하면 이미 발생한 오류를 복구할 수 없다.
- `min`, `max`도 계산한 값의 수치 타입을 유지한다. 빈 입력에서 합은 0, 곱은 1이고 최솟값·최댓값은 실행 오류다. `f32`와 `f64`는 원래 순서대로 계산한다. 부동소수점 결과가 연산 순서를 바꿔도 같다고 가정하지 않는다. `count`는 `int`, `any`와 `all`은 `bool`이다.

## 소유권과 무효화

`Slice`는 대여다. 저장소를 소유하는 컨테이너에는 다음 규칙을 적용한다. 별도 사본이 필요하면 `b = clone(a)`로 원소를 재귀 복사한다. 원본을 그대로 다른 변수에 대입하거나 중첩 컨테이너에 넣으면 컴파일 오류다. 필드에 컨테이너가 들어 있는 구조체도 같은 규칙을 적용한다. 스칼라와 작은 값 구조체는 대입 시 복사한다. 함수 인자는 기본적으로 읽기 전용으로 빌리며 `mut Vector<T>`처럼 변경을 허용한 매개변수에는 쓸 수 있는 변수 하나를 넘긴다. 이 함수는 `void`를 반환한다. 같은 저장소를 한 호출에서 읽기·변경에 동시에 빌릴 수 없다.

`slice(v,l,r)`는 소유한 `Array` 또는 `Vector`의 반열린 구간을 빌린다. 시작 위치는 0으로 재설정한다. 슬라이스를 변수에 저장하거나 반환하지 못하며 호출 중에만 사용할 수 있다. 압축된 불리언 저장소는 슬라이스를 만들 수 없다. 재할당이나 삭제로 무효화될 수 있는 반복자·원소 참조를 호출 밖에 저장하는 문법은 제공하지 않는다. 반복 중 크기를 줄이면 이후 접근에서 범위를 다시 확인한다.

새 컨테이너를 만드는 식의 결과는 호출이나 대입 위치에서 소유할 수 있다. 기존 변수의 값을 암묵적으로 옮겨서 비우는 문법은 없다. 예를 들어 `push_back(by[7],42)`는 저장된 벡터를 직접 갱신하며, `clone(by[7])`은 독립된 사본을 만든다. 크기를 바꾸는 연산은 문장에서만 허용한다. 집계식의 읽기 전용 원소를 바꾸거나 슬라이스를 소유 필드에 보관할 수 없다.

합성 타입의 `T[n]`은 0 기반 한 축과 초기값을 요구한다. `Vector<T>`와 기존 `vector()`, `int[]` 대여는 구분한다. 예를 들어 [탐색](../stdlib/traversal.ez)은 시작점 여러 개를 `Vector<S>`로 받고 방문 거리는 호출자가 준비한 `mut int[]`에 쓴다. 함수의 `mut int[]`는 정수 배열 대여로, `mut Vector<T>`와 반환 타입에 대한 제한이 다르다.

## 검증

```sh
ezc run examples/m9/containers.ez --release
python -B tests/test_generics.py --ezc build/ezc --cxx g++
python -B tests/test_generics.py --ezc build/ezc --cxx clang++
```

[회귀 검사](../tests/test_generics.py)는 시드 345910으로 생성한 1,024쌍을 Python 사전·집합·리스트와 대조한다. 두 프로필에서 빈 큐, 없는 키, 잘못된 크기와 인덱스를 확인한다. [폭별 회귀 검사](../tests/test_container_widths.py)는 시드 186013을 사용해 10종 정수의 경계, 합과 곱의 오버플로, 서로 다른 상위 비트, 중복 키, 제네릭 구조체, 정렬 순서와 복합 키를 Python 정수·사전·집합에 대조한다. GCC·Clang의 Debug와 Release에서 각각 101개 실행 사례가 통과했으며 잘못된 프로그램 8개는 컴파일 단계에서 거부됐다.

```sh
python3 -B tests/test_container_widths.py --ezc build/ezc --cxx g++
python3 -B tests/test_container_widths.py --ezc build/ezc --cxx clang++
python3 -B benchmarks/container_widths.py --ezc build/ezc --cxx g++ --out benchmarks/results/container-widths-gcc.json
python3 -B benchmarks/container_widths.py --ezc build/ezc --cxx clang++ --out benchmarks/results/container-widths-clang.json
```

## 저장 폭과 실제 비용

[측정 코드](../benchmarks/container_widths.py)는 길이 131,072와 4,194,304의 벡터에 i를 65,521로 나눈 나머지를 저장하고 u64로 확장해 더한다. 동일한 연산과 합산 오버플로 검사를 수행하는 수기 C++20과 출력을 각각 독립적인 등차수열 공식에 대조했다. 아래는 큰 입력의 결과다.

|도구|저장 타입|ez 시간(ms)|수기 C++ 시간(ms)|ez 최대 RSS(MiB)|수기 C++ 최대 RSS(MiB)|
|---|---|---:|---:|---:|---:|
|[GCC 13.3](../benchmarks/results/container-widths-gcc.json)|u16|23.56|33.81|11.04|11.05|
|GCC 13.3|u64|32.65|27.04|35.06|34.99|
|[Clang 18.1.3](../benchmarks/results/container-widths-clang.json)|u16|23.83|25.62|11.11|11.08|
|Clang 18.1.3|u64|27.83|30.00|35.07|35.03|

Linux WSL에서 `-std=c++20 -O2`로 빌드했다. 크기와 실행 파일별 예열 1회 후 시드 360614로 순서를 섞어 5회씩 측정한 중앙값이다. 벽시계 시간은 프로세스 시작과 입출력을 포함한다. 빌드 시간은 별도 기록했다. 각 벡터의 논리 원소 크기는 u16에서 8 MiB, u64에서 32 MiB다. 최대 RSS에는 프로세스의 다른 저장 공간도 포함된다. 시간은 동시 부하의 영향을 받으며 이번 측정으로 모든 컨테이너에서의 속도 향상을 보장하지 않는다.
