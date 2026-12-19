# 순수 ez 그래프 라이브러리

모든 함수는 `.ez`로 작성했다. 별도의 헤더와 런타임 패키지 없이 `ezc`에 내장된 표준 모듈을 가져온다. 아직 가변 컨테이너를 요구하지 않도록 호출자가 정수 배열을 한 번 할당하고, 함수가 이 배열을 빌려 쓴다. `*_size`의 반환값은 필요한 **정수 칸 수**다. 항목 수를 확인할 때는 `*_count`를 쓴다. 정점 번호는 1부터 n까지다.

## 방향 그래프와 최단 거리

```ez
import ez.graph

read n, m, start: int
g: int[graph_size(n,m)] = 0
graph_init(g,n)
repeat m:
    read u, v, w: int
    add_edge(g,u,v,w)
d: int[1..=n] = -1
dijkstra(g,start,d)
for v in indices(d):
    print d[v]
```

[ez.graph](../stdlib/graph.ez)는 정점별 첫 간선과 다음 간선 번호를 연결한다. 정점 수 `n`과 방향 간선 용량 `m`에 대해 `graph_size(n,m)`은 `2+n+3m`이다. `graph_init(g,n)`이 O(n)에 초기화하며 기존 간선은 모두 무효가 된다. `add_edge(g,u,v,w)`는 한 칸의 간선 용량, `add_undirected(g,u,v,w)`는 두 칸의 간선 용량을 쓴다. 두 연산 모두 O(1)이다. 간선 번호는 삽입 순서대로 1부터 매긴다. 같은 정점의 이웃은 삽입 역순으로 방문한다.

- `vertices(g)`와 `edge_count(g)`는 정점·방향 간선 수를 돌려준다.
- `first_edge(g,u)`와 `next_edge(g,e)`는 간선 번호를 돌려준다. 0이면 순회가 끝났다. `edge_to(g,e)`, `edge_weight(g,e)`로 끝점과 가중치를 읽고 `set_weight(g,e,w)`로 가중치를 바꾼다.
- `bfs(g,start,d)`는 간선당 비용을 1로 보아 최단 간선 수를 계산한다. O(n+m) 시간과 O(n) 추가 공간을 쓴다.
- `dijkstra(g,start,d)`는 음이 아닌 가중치가 필요하다. 최소 힙에서 거리가 이미 갱신된 항목을 건너뛴다. O(n+m log(m+2)) 시간, O(m+1) 추가 공간이다. 정점과 거리를 별도 슬롯에 저장한다. 최단 거리가 부호 있는 64비트 범위 안에 있어야 한다. 이 범위를 넘어가는 우회 경로 후보는 건너뛴다.
- 두 함수는 `d`의 1..n을 덮어쓴다. 시작점은 0, 도달할 수 없는 정점은 −1이다. [1753 직접 구현](../solutions/boj/1753/manual.ez)과 [표준 모듈 풀이](../solutions/boj/1753/library.ez)는 출력 시 −1을 `INF`로 바꾼다.

## 큐와 우선순위 큐

[ez.collections](../stdlib/collections.ez)는 용량이 정해진 정수 컨테이너를 제공한다. 배열은 0부터 시작하고 처음에 모든 원소를 0으로 채운다. 용량을 초과해 넣거나 비어 있을 때 조회·삭제하면 계약을 위반한다. Debug는 관련 전제조건을 단언으로 검사한다. Release에서는 호출자가 조건을 보장한다.

|연산|동작|비용|
|---|---|---|
|`q: int[queue_size(k)] = 0`|정수 k개를 담는 원형 큐|k+2칸|
|`queue_push(q,x)`, `queue_front(q)`, `queue_pop(q)`|뒤에 삽입, 앞 값 조회, 앞 값 제거 후 반환|O(1)|
|`heap: int[heap_size(k)] = 0`|우선순위와 값이 한 쌍인 최소 힙|2k+1칸|
|`heap_push(heap,key,x)`, `heap_pop(heap)`|쌍 삽입, 최소 키의 값 제거 후 반환|O(log(k+1))|
|`heap_priority(heap)`, `heap_top(heap)`|최소 키와 그 값 조회. 동률 순서는 보장하지 않는다.|O(1)|
|`queue_count(q)`, `heap_count(heap)`|보관 중인 항목 수|O(1)|

## 트리와 유량

[ez.tree](../stdlib/tree.ez)는 연결된 무방향 트리를 받는다. `import ez.graph`와 `import ez.tree`를 함께 사용하고, 각 트리 간선을 `add_undirected`로 한 번씩 넣는다. `table: int[lca_size(n)] = 0`을 준비하고 `lca_build(g,root,table)`로 두 배씩 먼 조상을 기록한다. 구성 시간과 저장 공간은 O(n log(n+1))이다. 트리나 루트가 바뀌면 다시 만든다.

- `lca(table,u,v)`는 최소 공통 조상, `tree_distance(table,u,v)`는 두 정점 사이의 **간선 수**를 반환한다.
- `kth_ancestor(table,u,k)`는 k단계 위의 조상을 구한다. k는 0 이상이며 0이면 자기 자신, 루트를 넘으면 0을 반환한다. 세 질의 모두 O(log(n+1)) 시간이다.
- [11438 직접 구현](../solutions/boj/11438/manual.ez) · [표준 모듈 풀이](../solutions/boj/11438/library.ez)

[ez.flow](../stdlib/flow.ez)는 Dinic 알고리즘을 사용한다. `g: int[flow_size(n,m)] = 0`을 선언해 `flow_init(g,n)`으로 초기화하고, 방향 간선마다 `flow_add(g,u,v,capacity)`를 호출한다. 이때 m은 사용자가 넣을 간선 수다. 역간선은 내부에 함께 만든다. `add_edge`를 섞어 쓰지 않는다.

`maxflow(g,s,t)`는 레벨 그래프에서 더 보낼 수 있는 유량을 구하고 잔여 용량을 **g에 반영한다**. 간선을 추가하지 않고 같은 출발점과 도착점으로 다시 호출하면 0이다. s와 t가 같은 경우도 0이다. 용량은 음이 아닌 정수이며 총량은 부호 있는 64비트 범위 안이어야 한다. 경로를 명시적 스택에 보관한다. 일반적인 최악 시간은 O(n²m), 저장 공간은 O(n+m)이다. [17412 직접 구현](../solutions/boj/17412/manual.ez) · [표준 모듈 풀이](../solutions/boj/17412/library.ez)

## 검증

저장소 루트에서 다음과 같이 확인한다.

```sh
python3 tools/embed_stdlib.py --check
python3 tests/test_graph_library.py --ezc build/ezc --cxx g++
python3 tests/test_graph_library.py --ezc build/ezc --cxx clang++
```

[회귀 검사](../tests/test_graph_library.py)는 시드 20261219로 만든 방향 그래프 51개와 트리 10개를 사용한다. 전 정점 쌍 거리, 가능한 모든 작은 컷의 최소 용량, 조상 경로의 공통 부분을 독립적으로 구한다. 큐의 순환, 우선순위 양 끝값, 잔여 그래프 재호출, Debug 음수 가중치 오류도 검사한다. WSL에서 이 버전의 네 모듈을 별도로 내장한 컴파일러로 GCC와 Clang의 두 프로필을 모두 확인했다. 고정 크기 버퍼, 정수 키, 단일 출발점과 정적 트리가 현재 지원 범위다.
