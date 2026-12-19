# M14 순수 ez 라이브러리

[기본 API](PS_LIBRARY.md) · [팀 노트 전수 대조](TEAMNOTE_COVERAGE.md) · [카탈로그와 계산 비용](ALGORITHM_CATALOG.md)

표준 모듈을 `import ez.paths`처럼 가져온다. 공개 함수의 매개변수 순서와 타입은 아래의 모듈 원본에서 확인할 수 있다. [예제](../examples/m14/)는 각 입력의 첫 정수로 사례 수를 받는다. 예제 하나가 여러 함수를 호출하며 각 사례의 결과를 한 줄에 쓴다. 알고리즘마다 다른 유효 입력과 비용은 카탈로그에 기록했다.

모든 정수 인수와 인덱스, 배열 크기, 중간 산술 결과가 표현 범위에 들어야 한다. 일반 배열과 버퍼는 별도 설명이 없으면 0부터 시작한다. 같은 배열을 변경 가능한 출력과 다른 인수에 동시에 전달할 수 없다. `assert`로 표현한 사전 조건은 Release에서도 호출자가 지킨다.

<a id="contracts"></a>

## 계약 보조 함수

[ez.contracts](../stdlib/contracts.ez) · [검사 예제](../examples/m14/predicates.ez) · [독립 검사](../tests/m14/predicates.py)

```ez
import ez.contracts
read a: int[-1..=1]
print is_permutation(a), is_sorted(a), valid_range(a,0,2)
```

입력 `1 -1 0`에서 출력은 `1 0 1`이다. 호출 결과는 그 시점의 실행 사실이다. 배열을 바꾸면 다시 검사한다. [계약 설명](CONTRACTS.md)의 정적 증명과 증거 유형을 참고한다.

| 함수 | 판정 범위 | 시간 · 추가 공간 |
|---|---|---|
| `is_permutation(a)` | 원소가 정확히 a의 논리 좌표를 한 번씩 포함한다. 빈 배열도 참이다. | n · n |
| `is_sorted(a)`, `is_monotone(a)` | 각각 비내림차순과 0이 먼저 나오고 1이 뒤따르는 이진 판정열을 검사한다. | n · 1 |
| `valid_range(a,l,r)` | 양 끝이 배열 경계 안에 있는 반열린 구간이다. 끝 경계의 빈 구간도 허용한다. | 1 · 1 |
| `is_initialized(mask,l,r)` | 유효한 구간의 모든 준비 표식이 1이다. 코드가 실제로 값을 썼는지는 호출자가 표식과 동기화한다. | 구간 길이 · 1 |
| `is_invertible(x,m)` | m이 1보다 크고 x와 서로소다. 음수 최솟값은 나머지를 먼저 구한다. | 1+log m · 1 |
| `graph_ready(g)`, `has_nonnegative_weights(g)` | ez.graph의 헤더와 연결 목록, 모든 간선의 유일한 소속과 끝점을 확인한다. 후자는 도달할 수 없는 간선의 가중치도 검사한다. | n+m · m |
| `is_dag(g)`, `is_tree(g)` | 전자는 위상 순서를 확인한다. 후자는 연결된 단순 무방향 트리에서 각 변을 두 방향으로 한 번씩 표현했는지 확인한다. 가중치는 무시한다. | n+m · n+m |

<a id="graphs"></a>

## 그래프와 트리

[그래프](../examples/m14/graph.ez) · [이분 매칭](../examples/m14/matching.ez) · [네트워크](../examples/m14/networks.ez) · [트리](../examples/m14/trees.ez)

기본 표현은 [ez.graph](GRAPH_LIBRARY.md)다. 정점은 1부터 n까지이며 미사용 번호 0을 위해 정점별 출력은 보통 n+1칸을 둔다.

- [ez.paths](../stdlib/paths.ez)의 `csr_build`는 n+2칸 offset과 m칸 ids를 받는다. 각 행은 원래 간선 번호의 삽입 순서다. `topological_sort`는 n칸 order에 쓴 길이를 반환한다. `bfs01`은 가중치가 0·1인 간선만 허용하고 미도달은 −1이다. `bellman_ford`와 `floyd_warshall`은 거리와 도달 표식을 따로 둔다. 음수 순환이 각각 시작점에서 도달 가능하거나 그래프 어디에든 있으면 거짓이고 거리표를 사용하지 않는다. 모든 쌍의 표는 (n+1)²칸이다. `prim_forest`와 `kruskal_forest`는 양방향 간선의 가중치가 같은 그래프에서 숲의 총비용을 반환한다. n칸 chosen의 첫 칸은 채택 수, 이후는 간선 번호다.
- [ez.components](../stdlib/components.ez)는 재귀 없이 타잔 탐색을 수행한다. `strong_components`는 역위상 순서로 1부터 번호를 붙인다. `two_sat`은 부호 있는 리터럴 두 열을 받고 가능한 경우 변수별 0·1 값을 기록한다. `biconnected`는 `add_undirected`가 만든 연속한 한 쌍을 무방향 간선 하나로 센다. 절단점은 정점별, 다리와 블록은 무방향 간선별로 1부터 기록한다. 자기 루프와 다리는 각각 단독 블록이고 고립 정점은 간선 블록이 없다.
- [ez.matching](../stdlib/matching.ez)은 왼쪽 1..L, 오른쪽 L+1..n 사이의 왼쪽에서 오른쪽으로 가는 간선을 받는다. `bipartite_match`의 대칭 mate에서 0은 미매칭이다. 최대 매칭으로 `minimum_cover`와 `minimum_edge_cover`를 복원한다. 고립점이 있으면 간선 덮개는 −1이다. `hall_test`가 실패하면 왼쪽의 이웃 부족 부분집합을 표시한다. `dag_path_cover`는 입력의 직접 간선을 사용한다. 도달 관계의 사슬 덮개가 필요하면 추이 폐쇄를 먼저 구한다.
- [ez.networks](../stdlib/networks.ez)는 [ez.flow](../stdlib/flow.ez)의 잔여 그래프를 사용한다. `edmonds_karp`, `mincost_maxflow`는 서로 다른 원천·싱크를 받으며 잔여 용량을 변경한다. 비용은 입력 순서의 m칸 배열이고 음수 비용 순환이 없어야 한다. 결과 두 칸은 최대 유량과 그 최소 비용이다. `minimum_cut`은 최대 유량 계산 후 원천 편 표식과 컷을 가로지르는 원래 방향의 간선 번호를 준다. `bounded_flow`는 음이 아닌 가능 유량의 최솟값·최댓값을 반환 배열에 쓴다. 불가능하면 거짓이다. `binary_cut`은 단항 비용 두 열과 (u,v,E00,E01,E10,E11) 묶음을 받아 부분모듈러 비용을 최소화한다. `maximum_closure`는 선택하면 함께 선택할 방향 조건을 처리한다. 양의 이익 합에 1을 더할 수 있어야 한다.
- [ez.rooted](../stdlib/rooted.ez)는 연결된 무방향 트리가 필요하다. `tree_bfs`는 부모·깊이·부분 크기와 순서, `tree_dfs`는 진입·종료 직전까지의 구간과 전위 순서를 쓴다. `heavy_light`의 위치와 크기로 부분 트리도 나타낸다. `chain_lca`는 사슬을 건너뛴다. 거리 합과 중심은 간선 수로 계산한다. 프뤼퍼 수열은 n≥2에서 n−2칸이다.

<a id="structures"></a>

## 구간·문자열·정수 기하

[구간](../examples/m14/ranges.ez) · [문자열](../examples/m14/strings.ez) · [다각형](../examples/m14/polygon.ez)

- [ez.connect](../stdlib/connect.ez)의 정점은 0부터 n−1이다. 보통 DSU는 `dsu_reset` 뒤 압축 탐색을 쓴다. 롤백 방식은 별도의 parent와 0으로 채운 1+2n칸 history를 쓰며 경로 압축과 섞지 않는다. 성공한 병합만 history[0]을 늘린다. 이전 깊이를 `rollback_to`에 전달한다. `offline_connected`는 간선별 활성 구간 [begin,stop)과 시점별 정점 쌍 x,y를 받아 결과 0·1을 기록한다.
- [ez.ranges](../stdlib/ranges.ez)의 질의는 모두 0부터 센 반열린 구간이다. 정적 최솟값은 비지 않은 구간만 받는다. `merge_count_less`는 임계값 미만 개수를 센다. Fenwick은 0으로 초기화한 n+1칸에 `frequency_add`를 적용한다. `frequency_select`는 현재 빈도들이 음이 아닐 때 1부터 센 순위의 원소 위치를 반환하며 벗어나면 −1이다. 블록 합은 양의 블록 폭과 올림 블록 수만큼 저장한다. 합 세그먼트 트리는 2n칸이다.
- [ez.textindex](../stdlib/textindex.ez)의 Z·접미사 배열·LCP는 0 기준이다. Z의 첫 값은 n이고 LCP 첫 값은 0이다. `shifted_kmp`는 인접 차가 같은 위치를 원래 좌표로 준다. `lcs_restore`는 공통 수열을 복원하고 출력이 짧으면 −1이다.
- [ez.automata](../stdlib/automata.ez)는 ASCII 소문자 정수열을 받는다. `aho_init` 후 비지 않은 패턴을 넣고 `aho_build`로 확정한 뒤에만 검색한다. 중복 패턴과 겹치는 위치를 모두 센다. `sam_build`로 만든 접미 오토마톤에서 빈 패턴은 n+1번 출현한다.
- [ez.polygon](../stdlib/polygon.ez)은 같은 크기의 x,y 배열을 받는다. 직선 교점은 A+t(B−A)의 t를 기약 분자와 양의 분모로 준다. 극각 순서는 영벡터가 먼저다. 포함 판정은 바깥 −1, 경계 0, 안쪽 1이다. 픽의 정리는 구멍 없는 단순 격자 다각형에 쓴다. 이진 검색과 캘리퍼스는 마지막 점을 반복하지 않은 반시계 엄격 볼록 껍질에 적용한다. 일반 외적·누적합·거리 제곱은 int 범위여야 한다.

<a id="tools"></a>

## 수열·게임·최적화

[조합](../examples/m14/counting.ez) · [게임](../examples/m14/games.ez) · [최적화](../examples/m14/optimal.ez)

- [ez.comb](../stdlib/comb.ez)는 2,000,000,000 이하의 법을 쓴다. `choose_build`는 n보다 큰 소수 p와 `choose_size(n)`칸을 요구한다. 소수 여부는 호출자가 보장한다. 뤼카에는 p−1까지 준비한다. 반사법 경로와 이항합은 필요한 최대 위 첨자까지 표를 만든다. 스털링 수는 출력 길이만큼 0열부터 채운다. 순열 수열·벨 수·피보나치는 양의 합성수 법도 허용한다.
- [ez.matrix](../stdlib/matrix.ez)는 행 우선 배열을 곱한다. 법은 1 이상 2,000,000,000 이하이다. 정방행렬 지수 0은 단위행렬을 법으로 축소한 값이다.
- [ez.games](../stdlib/games.ez)의 `grundy_values`는 정상 종료 유한 게임에서 순환이면 거짓이다. 님의 더미는 음이 아닌 정수다. 한 더미 제거 상한과 여러 더미 동시 선택을 구분한다. 계단 첫 원소는 1번 계단이다. `subset_sums`는 길이 2ⁿ의 배열에서 부분집합 합과 그 역변환을 수행한다. `tour_cost`는 0번 정점에서 시작하는 완전 방향 그래프의 순회 비용을 계산한다. n·2ⁿ칸을 실제로 할당할 수 있어야 한다.
- [ez.optimization](../stdlib/optimization.ez)의 `first_true`는 단조 판정이 참이 되는 첫 위치 또는 끝을 준다. 직선 껍질은 기울기 내림차순, 리차오 트리는 정수 좌표 [0,U)에서 임의 순서다. 각 직선 표는 0으로 초기화하고 한 개 이상 넣은 후 질의한다. 인접 병합 비용과 제곱합 구간 분할은 음이 아닌 가중치를 전제로 한다.

<a id="measurements"></a>

## 측정과 재현

[입력 생성과 독립 정답기](../tests/m14/) · [실행기](../tests/test_m14.py) · [GCC 원자료](../benchmarks/results/m14-gcc.json) · [Clang 원자료](../benchmarks/results/m14-clang.json) · [기존 풀이 내보내기](../benchmarks/results/m14-exports.json)

WSL Linux GCC 13.3과 Clang 18.1에서 각각 6,877사례를 Debug와 Release로 실행했다. 경계 58개, 명시한 작은 집합의 전수 대조 4,154개, 시드 14035159의 난수 2,665개다. 각 묶음은 여러 API를 호출하는 하나의 프로세스다. 아래 두 숫자는 Release 프로세스 1회 벽시계 시간(ms)과 최대 RSS(MiB)다. 시작·입출력·공유 런타임이 포함되며 Python 정답기와 빌드 시간은 제외한다. 한 API만의 지연, 최대 입력 한도, 수기 C++ 대비 비율은 이 표로 추정할 수 없다.

| 예제 | 경계 | 전수 | 난수 | GCC ms / MiB | Clang ms / MiB |
|---|---:|---:|---:|---:|---:|
| counting | 3 | 102 | 220 | 14.63 / 3.63 | 8.41 / 3.59 |
| games | 2 | 192 | 120 | 9.38 / 3.67 | 3.47 / 3.58 |
| graph | 5 | 512 | 350 | 25.21 / 3.75 | 14.56 / 3.61 |
| matching | 3 | 512 | 160 | 5.79 / 3.53 | 5.11 / 3.72 |
| networks | 3 | 64 | 210 | 5.52 / 3.78 | 8.53 / 3.63 |
| optimal | 5 | 324 | 160 | 13.57 / 3.58 | 10.80 / 3.67 |
| polygon | 5 | 72 | 260 | 4.47 / 3.75 | 5.25 / 3.61 |
| predicates | 17 | 1365 | 500 | 6.99 / 3.61 | 5.73 / 3.60 |
| ranges | 2 | 363 | 180 | 40.52 / 3.69 | 28.30 / 3.73 |
| sequence | 2 | 243 | 150 | 4.86 / 3.56 | 3.60 / 3.70 |
| strings | 5 | 252 | 230 | 9.59 / 3.83 | 11.85 / 3.59 |
| trees | 6 | 153 | 125 | 12.02 / 3.75 | 20.43 / 3.65 |

정답이 여러 개인 경우에는 해를 다시 대입하거나 독립적으로 최적 비용과 구조를 확인한다. 예를 들어 작은 그래프에서 모든 간선 부분집합의 최소 비용과 선택한 숲의 연결성을 검사한다. 작은 유량은 간선별 정수 유량을 열거하고, 연결성은 매 시점의 활성 간선에서 다시 탐색한다. 대규모 시간 한도와 공식 온라인 판정은 이 시험의 범위 밖이다.

```sh
python3 -B tools/embed_stdlib.py --check
python3 -B tests/test_m14.py --ezc build/ezc --cxx g++ --out build/m14-gcc.json
python3 -B tests/test_m14.py --ezc build/ezc --cxx clang++ --out build/m14-clang.json
python3 -B tools/algorithm_coverage.py --check
python3 -B tools/boj_progress.py --check
python3 -B tools/boj_exports.py --ezc build/ezc
```

간이 검사는 `--out` 대신 `--group graph`처럼 묶음을 고른다. 계측에는 Linux의 [자식 측정기](../benchmarks/measure.cpp)를 사용한다. 보고서는 예제, 가져온 모듈, Python 정답기, 실행기, 입력과 생성 C++의 해시를 남긴다. 문서와 연결된 보고서는 benchmarks/results 아래의 파일이다.
