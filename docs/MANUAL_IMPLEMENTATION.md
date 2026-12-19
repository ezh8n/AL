# 순수 ez로 직접 구현하기

[목록 데이터](../stdlib/catalog.json)를 고친 뒤 `python tools/algorithm_coverage.py --write`로 세 문서를 갱신한다. `--check`는 문서와 데이터의 차이, 등록한 문제 번호와 로컬 보고서의 소스 해시를 검사한다.

우선 목표 30개 중 30개에서 핵심 절차를 직접 작성했다. 목표는 FFT와 NTT 중 하나를 허용한다. 이번 예제는 유한체 NTT를 사용한다. 전체 목록의 구현률은 [팀 노트 대조표](TEAMNOTE_COVERAGE.md)에서 별도로 계산한다.

행마다 첫 링크는 원리·비용·선행 기능, 두 번째 링크는 실행 가능한 소스다. 저장소의 파일명은 풀이 전체에 적용된다. 1197의 `library.ez`는 정렬만 빌리고 서로소 집합과 크루스칼을 직접 구현한다. 10999의 `fenwick.ez`는 두 트리의 결합 공식을 작성한 예제다. 단일 Fenwick의 내부 연산은 16975에서 확인할 수 있다.

## 목표별 예제와 검사

입출력은 각 문제 형식을 따른다. 문제 번호를 누르면 원문으로 이동한다. 검사는 해당 구현의 로컬 실행 결과다. 온라인 제출과 공식 판정은 수행하지 않았다.

| 기법 | 직접 구현 | 문제 | 입출력과 적용 조건 | 검사 근거 |
|---|---|---|---|---|
| [스택](ALGORITHM_CATALOG.md#stack) | [manual.ez](../solutions/boj/10828/manual.ez) | [10828](https://www.acmicpc.net/problem/10828) | 스택 명령을 받아 배열 끝의 원소를 읽거나 뺀다. 명령 수만큼 칸을 확보한다. | 10828/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) |
| [큐](ALGORITHM_CATALOG.md#queue) | [manual.ez](../solutions/boj/10845/manual.ez) | [10845](https://www.acmicpc.net/problem/10845) | 명령 수만큼 칸을 잡고 읽기·쓰기 위치를 앞으로만 옮긴다. 빈 큐는 −1을 출력한다. | 10845/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) |
| [이진 힙](ALGORITHM_CATALOG.md#binary_heap) | [manual.ez](../solutions/boj/1927/manual.ez) | [1927](https://www.acmicpc.net/problem/1927) | 양수를 삽입하고 0이 들어오면 최솟값을 꺼낸다. 마지막 원소로 빈 루트를 채워 아래로 내린다. | 1927/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) |
| [우선순위 큐](ALGORITHM_CATALOG.md#priority_queue) | [manual.ez](../solutions/boj/11279/manual.ez) | [11279](https://www.acmicpc.net/problem/11279) | 가장 큰 수를 먼저 반환한다. 비교 함수로 우선순위를 정하고 빈 큐에서 꺼내면 0을 출력한다. | 11279/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) |
| [DSU](ALGORITHM_CATALOG.md#dsu) | [manual.ez](../solutions/boj/1717/manual.ez) | [1717](https://www.acmicpc.net/problem/1717) | 집합을 합치거나 같은 집합인지 판정한다. 음수 크기를 루트에 저장하고 경로를 절반씩 줄인다. | 1717/manual.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json) |
| [Fenwick Tree](ALGORITHM_CATALOG.md#fenwick) | [manual.ez](../solutions/boj/16975/manual.ez) | [16975](https://www.acmicpc.net/problem/16975) | 차분에 두 번 점 갱신해 닫힌 구간에 더한다. 한 점의 값은 원래 값과 차분 접두 합의 합이다. | 16975/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) |
| [반복형 세그먼트 트리](ALGORITHM_CATALOG.md#segment_tree) | [manual.ez](../solutions/boj/2042/manual.ez) | [2042](https://www.acmicpc.net/problem/2042) | 점 대입과 닫힌 구간 합을 처리한다. 잎은 n부터 놓고 합은 64비트 모듈러 연산으로 유지한다. | 2042/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) |
| [지연 전파 세그먼트 트리](ALGORITHM_CATALOG.md#lazy_segment_tree) | [manual.ez](../solutions/boj/10999/manual.ez) | [10999](https://www.acmicpc.net/problem/10999) | 닫힌 구간 덧셈·합을 처리한다. 합과 대기 중인 증분은 64비트 순환 연산을 사용한다. | 10999/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) |
| [영속 세그먼트 트리](ALGORITHM_CATALOG.md#persistent_segment_tree) | [manual.ez](../solutions/boj/13517/manual.ez) | [13517](https://www.acmicpc.net/problem/13517) | 정점마다 빈도 트리의 루트를 보관한다. 양 끝점과 LCA, 그 부모의 네 버전으로 경로의 k번째 값을 찾는다. | 13517/manual.ez [GCC](../benchmarks/results/ps-diamond_a-gcc.json) · [Clang](../benchmarks/results/ps-diamond_a-clang.json) |
| [깊이 우선 탐색](ALGORITHM_CATALOG.md#dfs) | [manual.ez](../solutions/boj/1260/manual.ez) | [1260](https://www.acmicpc.net/problem/1260) | 인접 행렬에서 방문 순서를 출력한다. 다음 이웃 위치를 보관하고 작은 번호부터 살핀다. 행렬 비용은 O(n²)다. | 1260/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) |
| [너비 우선 탐색](ALGORITHM_CATALOG.md#bfs) | [manual.ez](../solutions/boj/2178/manual.ez) | [2178](https://www.acmicpc.net/problem/2178) | 격자에서 한 칸씩 이동한 최단 경로의 칸 수를 출력한다. 시작 칸의 거리는 1이다. | 2178/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) |
| [다익스트라](ALGORITHM_CATALOG.md#dijkstra) | [manual.ez](../solutions/boj/1753/manual.ez) | [1753](https://www.acmicpc.net/problem/1753) | 음수 가중치가 없는 유향 그래프에서 인접 리스트와 최소 힙을 직접 관리한다. 미도달 정점은 INF로 출력한다. | 1753/manual.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json) |
| [벨만–포드](ALGORITHM_CATALOG.md#bellman_ford) | [manual.ez](../solutions/boj/11657/manual.ez) | [11657](https://www.acmicpc.net/problem/11657) | 1번 정점에서 출발해 도달 가능한 간선만 완화한다. 마지막 회차의 변화로 도달 가능한 음수 순환을 판정한다. | 11657/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json) |
| [플로이드–워셜](ALGORITHM_CATALOG.md#floyd_warshall) | [manual.ez](../solutions/boj/11404/manual.ez) | [11404](https://www.acmicpc.net/problem/11404) | 양수 요금의 평행 간선을 최솟값으로 합쳐 도시 쌍별 최저 비용을 구한다. 결측 거리의 표식 두 개도 더할 수 있다. | 11404/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json) |
| [크루스칼](ALGORITHM_CATALOG.md#kruskal) | [library.ez](../solutions/boj/1197/library.ez) | [1197](https://www.acmicpc.net/problem/1197) | 가중치와 간선 번호를 정수로 묶어 정렬한다. 경로 단축과 크기 병합으로 신장 트리 비용을 구한다. | 1197/library.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json) |
| [타잔 강연결 성분](ALGORITHM_CATALOG.md#scc) | [tarjan.ez](../examples/manual/tarjan.ez) | [2150](https://www.acmicpc.net/problem/2150) | 발견 시각과 열린 정점으로의 최소 번호를 관리한다. 각 성분의 정점과 성분 목록을 오름차순으로 출력한다. | [2150 형식 · GCC 및 Clang 각 67건](../tests/boj/platinum_a.py) |
| [디닉 최대 유량](ALGORITHM_CATALOG.md#dinic) | [manual.ez](../solutions/boj/17412/manual.ez) | [17412](https://www.acmicpc.net/problem/17412) | 정점 1에서 2까지 간선을 공유하지 않는 경로의 최대 개수를 구한다. 단위 용량의 잔여 행렬은 O(n²) 공간을 쓴다. | 17412/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json) |
| [이진 리프팅·최소 공통 조상](ALGORITHM_CATALOG.md#lca) | [manual.ez](../solutions/boj/11438/manual.ez) | [11438](https://www.acmicpc.net/problem/11438) | 1번 루트의 깊이·조상 표를 구성하고 질의마다 두 정점의 가장 가까운 공통 조상을 출력한다. | 11438/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json) |
| [무거운 경로 분할 HLD](ALGORITHM_CATALOG.md#hld) | [manual.ez](../solutions/boj/13510/manual.ez) | [13510](https://www.acmicpc.net/problem/13510) | 간선 값을 더 깊은 정점에 붙여 갱신한다. 경로 최댓값을 찾을 때 공통 조상의 자리는 뺀다. | 13510/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json) |
| [트리 DP](ALGORITHM_CATALOG.md#tree_dp) | [manual.ez](../solutions/boj/1949/manual.ez) | [1949](https://www.acmicpc.net/problem/1949) | 양수 가중치 트리의 독립 집합 최대 합을 구한다. 부모의 선택 여부에 따라 자식의 두 상태를 병합한다. | 1949/manual.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json) |
| [엄격 증가 LIS 길이](ALGORITHM_CATALOG.md#lis) | [manual.ez](../solutions/boj/14003/manual.ez) | [14003](https://www.acmicpc.net/problem/14003) | 같은 값에서 길이를 늘리지 않는 이진 탐색을 작성한다. 길이와 실제 증가 부분 수열 한 개를 출력한다. | 14003/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json) |
| [0/1 배낭](ALGORITHM_CATALOG.md#knapsack) | [manual.ez](../solutions/boj/12865/manual.ez) | [12865](https://www.acmicpc.net/problem/12865) | 각 물건의 무게와 가치를 읽고 용량을 역순으로 순회해 하나씩만 사용한 최대 가치를 구한다. | 12865/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json) |
| [볼록 껍질 트릭](ALGORITHM_CATALOG.md#cht) | [manual.ez](../solutions/boj/13263/manual.ez) | [13263](https://www.acmicpc.net/problem/13263) | 기울기가 엄격하게 감소하고 질의 좌표가 증가한다. 정수 교체 지점과 앞쪽 포인터로 최종 비용을 구한다. | 13263/manual.ez [GCC](../benchmarks/results/ps-platinum_c-gcc.json) · [Clang](../benchmarks/results/ps-platinum_c-clang.json) |
| [KMP](ALGORITHM_CATALOG.md#kmp) | [manual.ez](../solutions/boj/1786/manual.ez) | [1786](https://www.acmicpc.net/problem/1786) | 공백이 있는 두 줄에서 패턴의 일치 횟수와 위치를 출력한다. 1부터 시작하며 겹치는 일치도 센다. | 1786/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json) |
| [문자 트라이](ALGORITHM_CATALOG.md#trie) | [manual.ez](../solutions/boj/5052/manual.ez) | [5052](https://www.acmicpc.net/problem/5052) | 숫자 열을 삽입하며 기존 번호의 접두사인지 양방향으로 검사한다. 앞자리 0을 보존한다. | 5052/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json) |
| [아호–코라식](ALGORITHM_CATALOG.md#aho_corasick) | [manual.ez](../solutions/boj/9250/manual.ez) | [9250](https://www.acmicpc.net/problem/9250) | 소문자 패턴 사전의 실패 전이를 BFS로 완성한다. 각 문자열에 사전 패턴이 하나라도 등장하는지만 판정한다. | 9250/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json) |
| [접미사 배열](ALGORITHM_CATALOG.md#suffix_array) | [manual.ez](../solutions/boj/9248/manual.ez) | [9248](https://www.acmicpc.net/problem/9248) | 바이트 접미사의 순위를 두 배씩 늘리며 두 번의 안정 계수 정렬을 한다. O(n log n)에 접미사 배열과 LCP를 출력한다. | 9248/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json) |
| [정수론적 변환](ALGORITHM_CATALOG.md#ntt) | [manual.ez](../solutions/boj/1067/manual.ez) | [1067](https://www.acmicpc.net/problem/1067) | 길이를 두 배 이상으로 채워 998244353 법에서 변환한다. 역순 수열과의 합성곱으로 원형 상관의 최댓값을 구한다. | 1067/manual.ez [GCC](../benchmarks/results/ps-poly-gcc.json) · [Clang](../benchmarks/results/ps-poly-clang.json) |
| [행렬과 행렬 곱](ALGORITHM_CATALOG.md#matrix) | [manual.ez](../solutions/boj/10830/manual.ez) | [10830](https://www.acmicpc.net/problem/10830) | 정사각 행렬 곱을 세 겹 반복문으로 구현한다. 1000으로 나눈 나머지를 유지하며 거듭제곱 결과를 출력한다. | 10830/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json) |
| [정수 볼록 껍질](ALGORITHM_CATALOG.md#hull_int) | [manual.ez](../solutions/boj/1708/manual.ez) | [1708](https://www.acmicpc.net/problem/1708) | 문제 좌표 범위에서 정렬 키를 만들고 양쪽 껍질을 직접 쌓는다. 공선인 중간 점은 빼고 꼭짓점 수를 출력한다. | 1708/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json) |

## 같은 문제에서 표준 API와 비교하기

각 행의 두 풀이에는 같은 입력을 넣을 수 있다. 관련 API의 자료 배치와 오류 조건은 [그래프 문서](GRAPH_LIBRARY.md)와 [카탈로그](ALGORITHM_CATALOG.md)에 정리했다.

| 문제 | 직접 구현 | 표준 기능을 쓴 풀이 |
|---|---|---|
| 1708 | [정수 볼록 껍질](../solutions/boj/1708/manual.ez) | [convex_hull(x, y, out)](../solutions/boj/1708/library.ez) |
| 16975 | [Fenwick Tree](../solutions/boj/16975/manual.ez) | [fenwick[D] · add, prefix, query](../solutions/boj/16975/library.ez) |
| 2042 | [반복형 세그먼트 트리](../solutions/boj/2042/manual.ez) | [segtree[D] · set, query, using merge](../solutions/boj/2042/library.ez) |
| 10999 | [지연 전파 세그먼트 트리](../solutions/boj/10999/manual.ez) | [lazy_init, lazy_update, lazy_query · 덧셈과 합 mod 2⁶⁴에 lazy_build_wrap, lazy_add_wrap, lazy_sum_wrap](../solutions/boj/10999/library.ez) |
| 1753 | [다익스트라](../solutions/boj/1753/manual.ez) | [dijkstra(g, start, dist)](../solutions/boj/1753/library.ez) |
| 17412 | [디닉 최대 유량](../solutions/boj/17412/manual.ez) | [flow_init, flow_add, maxflow · 반복형 디닉](../solutions/boj/17412/library.ez) |
| 11438 | [이진 리프팅·최소 공통 조상](../solutions/boj/11438/manual.ez) | [lca_build, kth_ancestor, lca, tree_distance](../solutions/boj/11438/library.ez) |
| 1786 | [KMP](../solutions/boj/1786/manual.ez) | [kmp(text, pattern, starts)](../solutions/boj/1786/library.ez) |
| 13275 | [매내처](../solutions/boj/13275/manual.ez) | [manacher(text, radius)](../solutions/boj/13275/library.ez) |
| 12865 | [0/1 배낭](../solutions/boj/12865/manual.ez) | [knapsack01(weight, value, capacity)](../solutions/boj/12865/library.ez) |

다익스트라 예제에서 1→2의 비용은 8이지만 3을 경유하면 3이 된다. 4번 정점으로 가는 길은 없다. 두 실행 모두 `0`, `3`, `2`, `INF`를 한 줄씩 출력한다.

```sh
ezc build solutions/boj/1753/manual.ez --release -o manual
ezc build solutions/boj/1753/library.ez --release -o library
for exe in ./manual ./library; do
    "$exe" <<'INPUT'
4 3
1
1 2 8
1 3 2
3 2 1
INPUT
done
```

## 타잔 SCC 재현

2150의 [일반 풀이](../solutions/boj/2150/manual.ez)는 코사라주다. 팀 노트의 타잔 항목은 별도 예제로 검사했다. 두 스택 중 하나는 DFS 경로를, 다른 하나는 성분이 확정되지 않은 정점을 보관한다. 닫힌 성분에 닿은 간선은 무시한다.

Linux에서 GCC와 Clang으로 각각 공식 예제 1건, 경계 1건, 최대 1건, 무작위 64건을 대조했다. 아래 명령은 저장소의 독립 생성기에서 예제를 제외한 66건을 재현한다. 다른 컴파일러로 바꿀 때는 `--cxx` 인수를 변경한다.

```sh
ezc build examples/manual/tarjan.ez --release --cxx g++ -o tarjan
PYTHONPATH=tests/boj python3 -B - <<'PY'
import random, subprocess
from platinum_a import cases
for seed in range(64):
    for kind, raw, answer in cases(2150, random.Random(seed)):
        if seed and kind != 'random':
            continue
        out = subprocess.check_output(['./tarjan'], input=raw, text=True)
        assert out.split() == answer.split(), (seed, kind)
PY
```
