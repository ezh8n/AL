# 문제 풀이용 표준 라이브러리

## 교체할 수 있는 세 모듈

| 가져오기 | 바꿀 수 있는 연산 | 적용 사례 |
|---|---|---|
| `import ez.traversal` | 상태 번호, 전이, 허용 판정, 목표 | [격자, 가중치, 다중 시작점](TRAVERSAL.md) |
| `import ez.aggregation` | 항등원, 노드 병합, 구간 작용, 갱신 합성 | [기본 트리와 지연 갱신](AGGREGATION.md) |
| `import ez.schedules` | 초기값, 후보 수, 선행 상태, 결합, 실행 순서 | [표와 메모이제이션](SCHEDULES.md) |

[기존 목록](TEAMNOTE_COVERAGE.md) 139행과 새로운 조합의 검증 통계를 분리한다.
19개 기존 번호와 별도 6개 번호의 [적용 범위](COMPOSITION_CASES.md)를 기존 라이브러리의
실전 검증 수에 일괄 합산하지 않는다.

## 적용과 증거

[139항목](TEAMNOTE_COVERAGE.md)의 기존 여섯 단계와 순수 구현만 세는 기준을 유지한다. TESTED 119개, VERIFIED 18개, NOT_STARTED 2개다. 실행 계획이 내부에서 트리를 생성해도 그 결과를 특정 순수 ez 모듈의 사용 실적으로 추가하지 않는다. API 검색과 코드 삽입은 [Studio](STUDIO.md)의 모듈 색인을 사용한다. [새 풀이](PS_STRATEGIES.md)는 고정 문제 집계와 분리한다.

[표준 모듈 원본](../stdlib/) 40개 파일에 순수 ez 공개 함수가 321개 있다. 이 문서의 기본 16개 모듈과 [M14 추가 모듈의 예제·전제·검증](M14_LIBRARY.md)을 함께 참고한다. `_`로 시작하는 내부 함수는 외부에 공개되지 않는다. [알고리즘별 공개 API](ALGORITHM_CATALOG.md)와 [팀 노트 139항목의 단계별 상태](TEAMNOTE_COVERAGE.md)에서 각 구현의 범위와 증거를 확인할 수 있다.

| 필요한 작업 | 모듈 |
|---|---|
| 값 선택, 문자 분류, 정렬, 좌표 압축 | [core](#ezcore) · [io](#ezio) · [algorithm](#ezalgorithm) · [util](#ezutil) |
| 큐·힙, 비트 집합, 구간 갱신 | [collections](#ezcollections) · [bit](#ezbit) · [ds](#ezds) |
| 최단 거리, 트리 조상, 최대 유량 | [graph](#ezgraph) · [tree](#eztree) · [flow](#ezflow) |
| 정수 계산, 합성곱, 동적 계획법 | [math](#ezmath) · [poly](#ezpoly) · [dp](#ezdp) |
| 문자열 검색, 정수 기하, 테스트 보조 | [string](#ezstring) · [geometry](#ezgeometry) · [testing](#eztesting) |
| 순열·단조성·그래프 계약 | [contracts](M14_LIBRARY.md#contracts) |
| 성분, 최단 거리, 매칭, 컷과 트리 분해 | [paths, components, matching, networks, rooted](M14_LIBRARY.md#graphs) |
| 연결성·구간 질의, 수열의 접미사, 오토마톤, 다각형 | [connect, ranges, textindex, automata, polygon](M14_LIBRARY.md#structures) |
| 조합·행렬·게임, 분할점과 직선 최적화 | [comb, matrix, games, optimization](M14_LIBRARY.md#tools) |
| 영속 트리, 동적 숲, 오프라인 질의, 구간 최댓값 제한·반전 | [data](M14_DATA.md) · [advanced](M14_ADVANCED.md) |
| 작은 집합 병합, 센트로이드 분해, 동형과 생성 트리 수 | [treemore](M14_TREES.md) |
| 누적 산술 함수, 나머지 연산, 합성곱 | [countmore](M14_COUNTMORE.md) · [residues](M14_RESIDUES.md) · [spectrum](M14_LIBRARY.md#spectrum) |
| 실수 기하, 반평면 교집합, 최소 원 | [plane](M14_LIBRARY.md#plane) |
| 타입 변환, 난수, 정수 토큰, 부분 문자열 비교, 대화 순서 | [toolbox](M14_LIBRARY.md#toolbox) · [dialog](M14_DIALOG.md) |

## 호출과 비용을 읽는 법

다음 예제는 입력 순서를 유지하면서 각각의 값이 몇 번째로 작은지 구한다. `8 3 8 5`를 입력하면 서로 다른 값의 개수 3을 출력한 뒤 각 줄에 순위 2, 0, 2, 1을 출력한다.

```ez
from ez.util import compress

read values: int[1..=4]
ranks: int[4] = 0
keys: int[4] = 0
print compress(values,ranks,keys)
for i in indices(ranks):
    print ranks[i]
```

- `import ez.graph`는 그 모듈이 정의한 공개 이름을 현재 파일로 가져온다. 의존 모듈의 이름은 자동으로 다시 공개되지 않는다. 이름이 겹치면 `from ez.algorithm import sort as sort_ints`처럼 별칭을 쓴다. 표준 소스는 [생성 도구](../tools/embed_stdlib.py)를 통해 컴파일러에 들어간다.
- `int`는 부호 있는 64비트 정수다. 일반 정수 연산과 배열 접근의 실행 검사는 Release에도 남는다. `assert`는 Debug에서 실행하며 Release에서는 생략한다. 이 문서의 사전 조건은 두 프로필 모두 호출자가 보장해야 한다.
- `int[]`는 읽기 전용, `mut int[]`는 변경 가능한 1차원 배열 참조다. 명목 도메인 축을 가진 배열은 넘길 수 없다. 같은 배열을 한 호출에서 여러 번 쓰려면 해당 인수가 모두 읽기 전용이어야 한다. 길이와 논리 좌표는 유지된다. `lo(a)`는 첫 좌표, `end(a)`는 끝 다음 좌표다.
- `void` 함수는 독립된 문장으로 호출한다. 반환값이 있는 호출은 대입·출력·식에 쓴다. 제네릭은 선언에 `<...>`, 호출에 `[...]`를 사용하며 타입과 함수 이름을 명시한다.
- n, m은 문맥에 따라 입력 길이나 정점·간선 수다. 시간은 최악의 경우, **보조 공간은 입력과 호출자가 준비한 버퍼를 제외한 값**이다. `*_size`는 저장에 필요한 정수 칸 수를 계산한다. 1칸은 데이터 8바이트다. 버퍼 초기화 비용은 따로 든다. 모든 크기와 인덱스 계산이 정수 범위에 들어야 한다.

## ez.core

[모듈 원본](../stdlib/core.ez)

```text
fn clamp(x: int, lower: int, upper: int) -> int:
fn swap_at(a: mut int[], i: int, j: int) -> void:
fn choose<T,Before>(a: T, b: T) -> T:
```

- `clamp`는 lower ≤ upper인 닫힌 구간에 x를 맞춘다. `swap_at`은 유효한 논리 좌표 i, j의 두 값을 바꾼다. 두 함수의 시간과 보조 공간은 O(1)이다.
- `choose[int,before]`에서 `before`의 형식은 `(int,int) -> bool`이다. `Before(b,a)`가 참이면 b, 아니면 a를 반환한다. 엄격한 비교에서 동률이면 a를 택한다. T는 함수의 값 매개변수로 쓸 수 있는 타입이어야 한다. 비교 함수를 한 번 호출하며 비교 자체를 제외한 시간과 보조 공간은 O(1)이다.

[선택 함수 호출 예와 검사](../tests/test_lazy_action.py)

## ez.io

[모듈 원본](../stdlib/io.ez)

```text
fn digit(c: int) -> int:
fn is_space(c: int) -> bool:
```

두 함수 모두 시간·보조 공간 O(1)이다. `digit`은 ASCII 숫자를 0~9, 영문 대소문자를 모두 10~35로 바꾼다. 다른 값은 −1이다. 진법에 맞는 값인지 호출자가 확인한다. `is_space`는 코드 9~13과 32에서만 참이다. 두 함수는 입력을 소비하지 않는다. 입력과 출력에는 언어의 `read`, `eof()`, `write`, `print`를 쓴다.

[바이트 검사 예](../tests/test_lazy_action.py) · [줄 입력과 EOF 테스트](../tests/test_practice.py)

## ez.algorithm

[모듈 원본](../stdlib/algorithm.ez)

```text
fn lower_bound(a: int[], x: int) -> int:
fn upper_bound(a: int[], x: int) -> int:
fn reverse(a: mut int[]) -> void:
fn sort(a: mut int[]) -> void:
```

| 연산 | 결과와 조건 | 시간 |
|---|---|---|
| `lower_bound` | 비감소 정렬에서 x 이상인 첫 좌표 | O(log(n+1)) |
| `upper_bound` | 비감소 정렬에서 x보다 큰 첫 좌표 | O(log(n+1)) |
| `reverse` | 배열을 제자리에서 뒤집는다. | O(n) |
| `sort` | 정수 힙 정렬로 비감소 순서로 바꾼다. 안정 정렬을 보장하지 않는다. | O(n log(n+1)) |

보조 공간은 모두 O(1)이다. 경계 검색은 조건을 만족하는 값이 없으면 `end(a)`를 돌려준다. 두 결과의 차이는 x의 등장 횟수다. 문자열 배열에 대한 동명의 내장 연산과 혼용할 때 정수 함수에 별칭을 붙이면 이름 충돌을 피할 수 있다.

[10816 카드 개수](../solutions/boj/10816/library.ez) · [정렬 및 음수 하한 검사](../tests/test_practice.py)

## ez.util

[모듈 원본](../stdlib/util.ez)

```text
fn compress(a: int[], ranks: mut int[], keys: mut int[]) -> int:
```

세 배열은 길이 n이 같아야 한다. `compress`는 a를 유지하며 서로 다른 값의 개수 k를 돌려준다. ranks에 원래 순서대로 0부터 k−1까지의 순위를, keys의 첫 k칸에는 서로 다른 원소를 오름차순으로 쓴다. 값 복원에는 `keys[lo(keys)+순위]`를 사용한다. 남는 칸은 마지막 키로 채워 배열 전체의 정렬 상태를 보존한다. 빈 입력은 0을 반환한다.

[ez.algorithm](#ezalgorithm)의 정렬과 이진 탐색을 사용한다. 시간 O(n log(n+1)), 두 출력 배열 외 보조 공간 O(1)이다.

[순위와 키를 직접 비교하는 테스트](../tests/test_dp_math.py) · [추가 예제](DP_MATH.md)

## ez.collections

[모듈 원본](../stdlib/collections.ez)

```text
fn heap_size(capacity: int) -> int:
fn heap_count(h: int[]) -> int:
fn heap_priority(h: int[]) -> int:
fn heap_top(h: int[]) -> int:
fn heap_push(h: mut int[], priority: int, value: int) -> void:
fn heap_pop(h: mut int[]) -> int:
fn queue_size(capacity: int) -> int:
fn queue_count(q: int[]) -> int:
fn queue_front(q: int[]) -> int:
fn queue_push(q: mut int[], value: int) -> void:
fn queue_pop(q: mut int[]) -> int:
```

용량 C ≥ 0을 정한 뒤 `h: int[heap_size(C)] = 0`, `q: int[queue_size(C)] = 0`처럼 0 기반 버퍼를 0으로 초기화한다. 삽입 전에 빈자리가 있어야 하고 첫 원소 조회·삭제 전에 원소가 하나 이상 있어야 한다. 자동 확장하지 않는다.

| 자료구조 | 크기·조회 | 변경 |
|---|---|---|
| 최소 힙 | `heap_size`는 2C+1칸, `heap_count`는 원소 수다. `heap_priority`는 최소 우선순위, `heap_top`은 그에 대응하는 값이다. | `heap_push`는 우선순위와 값을 삽입한다. `heap_pop`은 최소 우선순위의 원소를 제거하고 **값**을 반환한다. 동률 순서는 보장하지 않는다. |
| 원형 큐 | `queue_size`는 C+2칸, `queue_count`는 원소 수다. `queue_front`는 맨 앞 값을 읽는다. | `queue_push`는 뒤에 넣고 `queue_pop`은 앞 값을 제거해 반환한다. |

힙의 삽입·삭제는 O(log(C+1)), 그 외 시간과 모든 연산의 보조 공간은 O(1)이다.

[순수 ez 사용 예](../stdlib/graph.ez) · [원형 큐 재사용과 우선순위 경계 검사](../tests/test_graph_library.py)

## ez.bit

[모듈 원본](../stdlib/bit.ez)

```text
fn has_bit(mask: int, i: int) -> bool:
fn with_bit(mask: int, i: int) -> int:
fn without_bit(mask: int, i: int) -> int:
fn toggle_bit(mask: int, i: int) -> int:
fn low_mask(n: int) -> int:
fn next_submask(mask: int, sub: int) -> int:
fn bitset_test(words: int[], i: int) -> bool:
fn bitset_mark(words: mut int[], i: int) -> void:
fn bitset_clear(words: mut int[], i: int) -> void:
fn bitset_count(words: int[]) -> int:
fn bitset_union(a: mut int[], b: int[]) -> void:
fn bitset_intersect(a: mut int[], b: int[]) -> void:
fn bitset_xor(a: mut int[], b: int[]) -> void:
```

- `has_bit`, `with_bit`, `without_bit`, `toggle_bit`는 각각 조회·설정·해제·반전 결과를 반환한다. i는 최하위 비트 0부터 부호 비트 63까지다. `low_mask(n)`은 하위 n개를 켠다. 0 ≤ n ≤ 64이고 n=64의 결과는 −1이다.
- `next_submask`의 sub는 mask에 포함된 비트만 가진다. 부호 없는 내림차순에서 다음 부분 마스크를 반환한다. sub가 0이면 0을 반환하므로 순회 시 0에서 멈춘다. 전체 순회는 O(2ᵏ)이고 k는 mask의 켜진 비트 수다.
- 길이 n의 words는 0부터 64n−1까지를 저장한다. `bitset_test`는 조회하고 `bitset_mark`, `bitset_clear`는 그 비트를 변경한다. 마지막 칸도 64비트를 모두 쓰므로 사용하지 않는 비트는 0으로 관리한다.
- `bitset_count`는 켜진 비트 수를 센다. `bitset_union`, `bitset_intersect`, `bitset_xor`는 길이가 같은 배열을 위치별로 결합해 합집합·교집합·대칭차를 a에 쓴다. 이 네 연산은 O(n), 그 외 한 번의 호출은 O(1)이다. 보조 공간은 모두 O(1)이다.

[부분 마스크 순회](DP_MATH.md) · [부호 비트와 칸 경계 검사](../tests/test_dp_math.py)

## ez.ds

[모듈 원본](../stdlib/ds.ez)

```text
fn lazy_build_wrap(a: int[], t: mut int[], v: int, l: int, r: int) -> int:
fn lazy_add_wrap(t: mut int[], z: mut int[], v: int, l: int, r: int, ql: int, qr: int, delta: int) -> int:
fn lazy_sum_wrap(t: int[], z: int[], v: int, l: int, r: int, ql: int, qr: int) -> int:
fn lazy_init<Merge>(a: int[], t: mut int[], v: int, l: int, r: int) -> int:
fn lazy_update<Merge,Apply,Compose>(t: mut int[], z: mut int[], active: mut int[], v: int, l: int, r: int, ql: int, qr: int, tag: int) -> void:
fn lazy_query<Merge,Apply,Compose>(t: mut int[], z: mut int[], active: mut int[], v: int, l: int, r: int, ql: int, qr: int, identity: int) -> int:
```

초기 배열 a와 **반열린 구간** [l,r)을 정하고 루트 v=1에서 시작한다. n=r−l이다. 작업 배열 t, z, active는 필요한 것만 각각 별도의 0 기반 `int[4*n+4]`로 만들고 0으로 초기화한다. 다시 구축할 때 이전 갱신 상태를 지운다. [ql,qr)은 루트 구간과 겹치는 부분만 처리한다.

### 덧셈과 합

`lazy_build_wrap`은 구간 합을 t에 구축해 전체 합을 반환한다. l=r이면 0이다. `lazy_add_wrap`은 범위에 delta를 더한 뒤 **루트 전체 합**을 돌려준다. 빈 갱신은 합을 유지한다. `lazy_sum_wrap`은 질의 범위 합을 반환하고 빈 질의는 0이다. 질의는 t와 z를 변경하지 않는다.

내부 합과 태그는 2⁶⁴를 법으로 순환한다. 반환값은 그 결과의 부호 있는 64비트 표현이다. 정확한 정수 합이 필요하면 최종 결과가 표현 범위에 들어야 한다.

### 사용자 정의 갱신

`lazy_init[join]`은 l < r인 구간에서 집계값을 만들어 반환한다. `lazy_update[join,apply,compose]`는 태그를 적용하고 `lazy_query[join,apply,compose]`는 질의 범위의 집계값을 돌려준다. 빈 갱신은 무시하고 빈 질의는 identity를 돌려준다. **질의도 태그를 자식에게 전달할 수 있어** 세 작업 배열을 모두 변경 가능한 인수로 받는다.

| 함수 인수 | 호출 규약 |
|---|---|
| `Merge(left,right) -> int` | 왼쪽부터 두 집계값을 합친다. 결합법칙이 필요하고 identity가 양쪽 항등원이어야 한다. |
| `Apply(value,tag,width) -> int` | 원소 수 width인 구간의 집계값을 갱신한다. 같은 태그를 두 자식에 적용하고 합친 값과 일치해야 한다. |
| `Compose(old,new) -> int` | old를 먼저 적용하고 이어서 new를 적용하는 태그다. active가 유효 여부를 나타내므로 값 0도 유효한 태그로 쓸 수 있다. |

세 콜백의 모든 인수는 `int`다. 위 대수적 조건은 사용자가 보장한다. 각 콜백이 시간·공간 O(1)이면 두 계열 모두 구축 O(n), 범위 갱신과 질의 O(log(n+1)), 재귀 보조 공간 O(log(n+1))이다. 작업 배열은 O(n)이다.

[10999 구간 합](../solutions/boj/10999/library.ez) · [0 대입을 포함한 예제](../examples/library/ds/lazy_action.ez) · [순환 산술 검사](../tests/test_intervals.py) · [갱신 합성 순서 검사](../tests/test_lazy_action.py)

## ez.graph

[모듈 원본](../stdlib/graph.ez)

```text
fn graph_size(n: int, capacity: int) -> int:
fn graph_init(g: mut int[], n: int) -> void:
fn vertices(g: int[]) -> int:
fn edge_count(g: int[]) -> int:
fn first_edge(g: int[], u: int) -> int:
fn next_edge(g: int[], e: int) -> int:
fn edge_to(g: int[], e: int) -> int:
fn edge_weight(g: int[], e: int) -> int:
fn set_weight(g: mut int[], e: int, w: int) -> void:
fn add_edge(g: mut int[], u: int, v: int, w: int) -> void:
fn add_undirected(g: mut int[], u: int, v: int, w: int) -> void:
fn bfs(g: int[], start: int, dist: mut int[]) -> void:
fn dijkstra(g: int[], start: int, dist: mut int[]) -> void:
```

정점은 1..=n이고 n ≥ 1이다. 방향 간선 용량 C ≥ 0일 때 `graph_size(n,C)`는 2+n+3C칸을 반환한다. 0 기반 배열 g를 준비하고 `graph_init(g,n)`으로 O(n)에 초기화한다. 이전 간선 번호는 무효가 된다.

- `vertices`는 정점 수, `edge_count`는 현재 방향 간선 수 m을 반환한다. `add_edge`는 u에서 v로 가중치 w인 간선을 추가한다. `add_undirected`는 양방향을 추가하므로 용량 두 개가 필요하다.
- 간선 번호는 삽입 순서대로 1부터 부여한다. `first_edge(g,u)`로 시작해 `next_edge(g,e)`를 반복하면 u에 추가한 간선을 역순으로 방문한다. 0은 끝을 뜻하므로 다른 간선 함수에 전달하지 않는다.
- `edge_to`, `edge_weight`는 해당 간선의 목적지와 가중치를 읽는다. `set_weight`는 지정한 방향 간선 하나만 바꾼다. 지금까지 설명한 함수 중 초기화를 제외하면 시간 O(1), 보조 공간은 모두 O(1)이다.

두 탐색 모두 dist의 논리 좌표 1..=n을 덮어쓴다. 시작점의 거리는 0, 도달하지 못하면 −1이다.

| 함수 | 조건과 결과 | 시간 | 보조 공간 |
|---|---|---|---|
| `bfs` | 가중치를 무시하고 최소 간선 수를 계산한다. | O(n+m) | O(n) |
| `dijkstra` | 모든 가중치가 음이 아니어야 한다. 표현 범위를 넘는 우회 후보는 건너뛴다. 도달 가능한 정점의 최단 거리는 64비트에 들어야 한다. | O(n+m log(m+2)) | O(m+1) |

[1753 최단 경로](../solutions/boj/1753/library.ez) · [그래프 사용법](GRAPH_LIBRARY.md) · [거리와 재초기화 검사](../tests/test_graph_library.py)

## ez.tree

[모듈 원본](../stdlib/tree.ez)

```text
fn lca_size(n: int) -> int:
fn lca_build(g: int[], root: int, table: mut int[]) -> void:
fn kth_ancestor(table: int[], u: int, k: int) -> int:
fn lca(table: int[], a: int, b: int) -> int:
fn tree_distance(table: int[], a: int, b: int) -> int:
```

`ez.graph`로 만든 정점 1..=n의 연결된 무방향 트리를 사용한다. 각 간선을 `add_undirected`로 한 번씩 넣는다. 가중치는 무시한다. 루트와 트리를 바꾸면 다시 구축한다.

- `lca_size(n)`은 0 기반 table에 필요한 칸 수를 계산한다. L=max(1,⌈log₂ n⌉)일 때 2+(n+1)(1+L)칸이다. 시간 O(L), 보조 공간 O(1)이다.
- `lca_build`는 root부터 너비 우선 탐색을 하고 깊이와 2의 거듭제곱별 조상을 저장한다. 시간 O(nL), table 외 보조 공간 O(n)이다.
- `kth_ancestor`에서 k는 음이 아니어야 한다. k=0이면 u 자신, 루트보다 위면 0을 돌려준다. `lca`는 가장 가까운 공통 조상, `tree_distance`는 두 정점 사이의 간선 수를 반환한다. 세 함수 모두 최악 시간 O(L), 보조 공간 O(1)이다.

[11438 최소 공통 조상](../solutions/boj/11438/library.ez) · [작은 트리의 모든 정점 쌍 검사](../tests/test_graph_library.py)

## ez.flow

[모듈 원본](../stdlib/flow.ez)

```text
fn flow_size(n: int, capacity: int) -> int:
fn flow_init(g: mut int[], n: int) -> void:
fn flow_add(g: mut int[], u: int, v: int, capacity: int) -> void:
fn maxflow(g: mut int[], source: int, sink: int) -> int:
```

정점 1..=n, n ≥ 1이고 `flow_size(n,C)`의 C는 **추가할 원래 방향 간선 수의 상한**이다. 0 기반 배열 g에 2+n+6C칸을 준비하고 `flow_init`으로 초기화한다. `flow_add`의 capacity는 해당 간선이 보낼 수 있는 음이 아닌 유량이다. 정방향 간선과 용량 0의 역방향 간선을 연속으로 넣으므로 단독 `add_edge`와 섞지 않는다.

`maxflow`는 레벨 그래프와 반복형 경로 탐색을 사용하는 Dinic 구현이다. 현재 잔여망에서 **추가로** 보낸 유량을 반환하고 g를 잔여망으로 변경한다. source와 sink가 같으면 0이다. 같은 두 끝점으로 변경 없이 다시 실행해도 추가 유량은 0이다. 누적 유량은 부호 있는 64비트에 들어야 한다.

크기 계산과 간선 추가는 O(1), 초기화는 O(n)이고 각 보조 공간은 O(1)이다. 원래 방향 간선 m개에서 최대 유량은 일반 상계 O(n²m+n) 시간, 잔여망 외 O(n) 보조 공간을 사용한다.

[17412 단위 용량 네트워크](../solutions/boj/17412/library.ez) · [최소 컷과 잔여망 검사](../tests/test_graph_library.py)

## ez.math

[모듈 원본](../stdlib/math.ez)

```text
fn lcm(a: int, b: int) -> int:
fn floor_div(a: int, b: int) -> int:
fn ceil_div(a: int, b: int) -> int:
fn mod_normalize(a: int, m: int) -> int:
fn mod_pow(base: int, exponent: int, m: int) -> int:
fn factorial_mod(n: int, m: int) -> int:
fn binomial_prime(n: int, k: int, p: int) -> int:
fn prime_sieve(flag: mut int[]) -> int:
```

일반 정수 연산의 결과는 부호 있는 64비트에 들어야 한다. `mod_pow`, `factorial_mod`, `binomial_prime`의 법은 최대 3,037,000,500이다. 두 나머지의 곱을 정확히 계산할 수 있는 범위다. 이 절의 함수는 출력 배열 외에 모두 O(1) 보조 공간을 사용한다.

| 함수 | 결과와 조건 | 시간 |
|---|---|---|
| `lcm` | 0이 하나라도 있으면 0이다. 그 외에는 내장 `gcd`를 사용하며 −2⁶³을 인수로 받지 않는다. 음이 아닌 최소공배수를 반환한다. | 두 절댓값 중 작은 값 s에 대해 O(log(s+2)) |
| `floor_div`, `ceil_div` | 음수에서도 각각 내림·올림 몫을 구한다. b=0과 (−2⁶³,−1)은 허용하지 않는다. | O(1) |
| `mod_normalize` | m > 0에서 0 이상 m 미만의 나머지를 돌려준다. | O(1) |
| `mod_pow` | 지수 e ≥ 0과 m ≥ 1에서 거듭제곱 나머지를 구한다. e=0이면 1 mod m이다. | O(log(e+2)) |
| `factorial_mod` | n ≥ 0, m ≥ 1에서 n! mod m을 구한다. n ≥ m이면 즉시 0을 돌려준다. | O(n+1) |
| `binomial_prime` | 0 ≤ n < p이고 p가 소수여야 한다. k가 0..=n 밖이면 0, 아니면 이항계수를 p로 나눈 나머지를 돌려준다. 소수 조건은 호출자가 확인한다. | 유효한 k에서 O(min(k,n−k)+log p) |
| `prime_sieve` | 길이 n의 0 기반 flag를 모두 덮어쓴다. 소수 위치는 1, 나머지는 0이다. n 미만의 소수 개수를 반환한다. | O(n log log n), 작은 n은 상수 시간 |

[11401 이항계수](../solutions/boj/11401/library.ez) · [수학 함수 경계 검사](../tests/test_dp_math.py)

## ez.poly

[모듈 원본](../stdlib/poly.ez)

```text
fn ntt(a: mut int[], p: int, inverse: bool) -> void:
fn square_mod(a: mut int[], p: int) -> void:
fn convolve_mod(a: mut int[], b: mut int[], p: int) -> void:
```

배열은 0 기반이고 길이 n은 양의 2의 거듭제곱이어야 한다. p는 998244353 또는 1004535809이며 n이 p−1을 나누어야 한다. 허용 최대 길이는 각각 2²³, 2²¹이다. 입력 계수는 0 이상 p 미만으로 정규화한다.

- `ntt`는 a에 수론 변환 결과를 쓴다. inverse가 참이면 역변환 후 길이의 역원까지 곱한다.
- `square_mod`는 a를 자기 자신과 순환 합성곱해 a에 쓴다. 998244353에서 길이가 2 이상이면 반 길이만큼의 근을 저장한다. 시간 O(n log n), 이 경로의 추가 공간 O(n)이다. [직접 곱셈 대조](../tests/test_poly.py)를 함께 확인한다.
- `convolve_mod`는 길이가 같은 별도 배열 a와 b를 받아 결과를 a에 쓴다. **b는 정방향 변환된 상태로 남는다.** 원래 계수가 다시 필요하면 보존하거나 역변환한다.

결과는 법 p에 대한 길이 n의 순환 합성곱이다. 길이 u와 v인 두 수열의 일반 합성곱을 구하려면 n ≥ u+v−1로 잡고 두 배열의 나머지 칸을 0으로 채운다. 세 함수는 고정된 법에서 시간 O(n log(n+1))이 든다. 변환과 두 배열의 합성곱은 보조 공간 O(1)이며 제곱의 전용 경로는 보조 공간 O(n)이다.

[10531 자기 합성곱](../solutions/boj/10531/library.ez) · [11385 두 배열 사용](../solutions/boj/11385/library.ez) · [문제별 독립 기준 계산](../tests/boj/poly.py)

## ez.dp

[모듈 원본](../stdlib/dp.ez)

```text
fn lis_length(a: int[]) -> int:
fn lis_restore(a: int[], path: mut int[]) -> int:
fn knapsack01(weight: int[], value: int[], capacity: int) -> int:
fn lcs_length(a: int[], b: int[]) -> int:
fn kadane(a: int[]) -> int:
```

| 함수 | 결과와 조건 | 시간 | 보조 공간 |
|---|---|---|---|
| `lis_length` | 엄격 증가 부분 수열의 최대 길이를 반환한다. 같은 값은 길이를 늘리지 않는다. | O(n log(n+1)) | O(n) |
| `lis_restore` | 최대 길이 k를 반환하고 path의 처음 k칸에 원래 배열의 논리 좌표를 순서대로 쓴다. path의 길이는 n 이상이어야 한다. | O(n log(n+1)) | O(n) |
| `knapsack01` | 길이가 같은 두 배열에서 위치별로 무게와 가치를 짝지어 총 무게 W=capacity 이하의 최대 가치를 구한다. 무게와 W는 0 이상이다. 각 물건은 최대 한 번 선택하며 빈 선택도 허용한다. | O(n(W+1)+W) | O(W+1) |
| `lcs_length` | 길이 n, m인 두 정수 수열의 최장 공통 부분 수열 길이를 반환한다. 짧은 쪽을 행으로 사용한다. | O((n+1)(m+1)) | O(min(n,m)+1) |
| `kadane` | 비어 있지 않은 수열에서 원소를 하나 이상 포함하는 연속 구간의 최대 합을 구한다. | O(n) | O(1) |

LIS와 LCS는 입력 수열이 비어 있으면 길이 0을 반환한다. LIS 복원은 여러 정답 중 하나를 고른다. 배낭 최적값과 연속합은 부호 있는 64비트에 들어야 한다.

[12015 LIS](../solutions/boj/12015/library.ez) · [12865 배낭](../solutions/boj/12865/library.ez) · [9251 바이트 수열 LCS](../solutions/boj/9251/library.ez) · [부분 수열 전수 대조](../tests/test_dp_math.py) · [직접 구현 비교](DP_MATH.md)

## ez.string

[모듈 원본](../stdlib/string.ez)

```text
fn prefix_function(pattern: int[], pi: mut int[]) -> int:
fn kmp(text: int[], pattern: int[], starts: mut int[]) -> int:
fn manacher(text: int[], radius: mut int[]) -> int:
fn trie_size(capacity: int) -> int:
fn trie_node(t: int[], word: int[]) -> int:
fn trie_count(t: int[], word: int[]) -> int:
fn trie_insert(t: mut int[], word: int[]) -> int:
```

처음 세 함수는 정수 하나를 기호 하나로 비교한다. `byte(s,i)`로 문자열을 변환하면 UTF-8 바이트 단위가 된다. 본문 길이는 n, 패턴 길이는 m이다. 결과는 각 출력 배열의 하한부터 쓰고, 용량이 부족하면 첫 기록 전에 −1을 반환한다.

| 함수 | 필요한 출력 칸과 반환값 | 시간 | 보조 공간 |
|---|---|---|---|
| `prefix_function` | m칸에 각 접두사의 가장 긴 진접두사 겸 접미사 길이를 쓴다. m을 반환한다. | O(m) | O(1) |
| `kmp` | max(0,n−m+1)칸을 준비한다. 겹친 일치를 포함한 본문 시작 좌표를 쓰고 개수를 반환한다. 빈 패턴은 본문의 첫 좌표부터 끝 다음 좌표까지 n+1곳에서 일치한다. | O(n+m) | O(m) |
| `manacher` | 2n+1칸에 각 중심에서의 최장 회문 길이를 쓰고 그 최댓값을 반환한다. 상대 위치 2i는 i번째 기호 직전의 틈, 2i+1은 해당 기호다. 마지막 틈은 2n이다. | O(n) | O(1) |

트라이는 **ASCII 소문자 코드 97~122**만 받는다. 빈 단어는 루트에 대응한다. 루트를 포함한 노드 용량 C ≥ 1에 대해 `trie_size`는 1+27C칸을 돌려준다. C < 1이면 0이다. 배열 t는 처음에 0으로 채우며 하한은 자유롭다.

- `trie_node`는 경로가 있으면 마지막 노드 번호, 없으면 0을 반환한다. 루트 번호는 1이다. 경로가 존재해도 그 단어가 등록된 것은 아닐 수 있다.
- `trie_count`는 해당 단어의 등록 횟수를 반환한다. 미등록은 0이다.
- `trie_insert`는 중복을 허용하며 등록 횟수를 늘리고 마지막 노드 번호를 돌려준다. 용량이 부족하면 쓰기 전에 0을 반환한다.
- 세 단어 연산은 잘못된 기호가 있으면 −1을 반환한다. 길이 w인 단어에서 시간 O(w+1), 보조 공간 O(1)이다. 크기 계산은 O(1)이다.

[1786 검색](../solutions/boj/1786/library.ez) · [13275 회문](../solutions/boj/13275/library.ez) · [겹친 일치와 트라이 용량 검사](../tests/test_string_geometry.py)

## ez.geometry

[모듈 원본](../stdlib/geometry.ez)

```text
fn dot(ax: int, ay: int, bx: int, by: int) -> int:
fn cross(ax: int, ay: int, bx: int, by: int) -> int:
fn ccw(ax: int, ay: int, bx: int, by: int, cx: int, cy: int) -> int:
fn on_segment(ax: int, ay: int, bx: int, by: int, px: int, py: int) -> bool:
fn segments_intersect(ax: int, ay: int, bx: int, by: int, cx: int, cy: int, dx: int, dy: int) -> bool:
fn convex_hull(x: int[], y: int[], out: mut int[]) -> int:
```

- `dot`과 `cross`는 벡터 두 개의 내적과 부호 있는 2차원 외적을 돌려준다. 중간 곱과 합·차까지 모두 부호 있는 64비트에 들어야 한다.
- `ccw`는 A→B→C가 반시계 방향이면 1, 시계 방향이면 −1, 일직선이면 0이다. 좌표 차는 64비트에 들어야 한다. 곱 두 개를 `mul_le`로 비교하므로 행렬식 자체를 64비트로 저장하지 않는다.
- `on_segment`는 P가 닫힌 선분 AB 위에 있는지, `segments_intersect`는 닫힌 두 선분 AB와 CD가 만나는지 판정한다. 끝점 접촉·일직선 겹침·점으로 축소한 선분을 포함한다. 두 함수도 방향 판정에 필요한 좌표 차 조건을 따른다.

이 다섯 함수의 시간과 보조 공간은 O(1)이다. `convex_hull`은 길이 n과 하한이 같은 x, y를 받고, 길이 n 이상인 out의 앞부분에 **원래 점의 논리 좌표**를 쓴다. 입력 축이 다르거나 out이 짧으면 −1을 반환한다. 빈 입력은 0이다. 같은 점은 첫 번째만 남기고 (x,y)가 사전순으로 가장 작은 점부터 반시계 방향으로 나열한다. 시작점을 끝에 반복하지 않는다. 일직선 중간점은 제외하며 성공 시 꼭짓점 수를 반환한다. 시간 O(n log(n+1)), 보조 공간 O(n)이다.

[1708 볼록 껍질](../solutions/boj/1708/library.ez) · [퇴화 사례 검사](../tests/test_string_geometry.py) · [기호열·정수 기하 상세](STRING_GEOMETRY.md)

## ez.testing

[모듈 원본](../stdlib/testing.ez)

```text
fn next_seed(state: int) -> int:
fn equal_elements(a: int[], b: int[]) -> bool:
```

`next_seed`는 1 ≤ state ≤ 2,147,483,646에서 다음 상태 `state*48271%2147483647`을 계산한다. 반환값을 다음 호출에 직접 전달하면 같은 수열을 재현한다. 시간·보조 공간 O(1)이다. 입력 명세를 사용하는 CLI 생성기의 시드 규약과는 별개다.

`equal_elements`는 길이와 위치별 값이 모두 같을 때 참이다. 하한 차이는 무시하고 첫 불일치에서 멈춘다. 길이가 같으면 최악 시간 O(n), 다르면 O(1)이다. 보조 공간은 O(1)이다.

[시드와 배열 비교 호출 예](../tests/test_lazy_action.py) · [입력 명세와 생성 CLI](PROBLEM_SPEC.md)
