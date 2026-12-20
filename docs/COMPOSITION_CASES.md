# 대표 25문제에서 실제로 바꾼 알고리즘 구성 요소

[개편 단계](COMPOSITION.md)의 M13~M16 사례와 M20에서 재사용할 검증 근거를 문제별로 정리했다. [기존 320문제 목록](../solutions/manifest.json)에 속한 번호는 19개다. 14442·16933·1194·10868·16993·35159는 별도 사례다. 같은 번호의 여러 풀이가 있어도 한 문제로 센다. 이 문서의 결과는 로컬 대조이며 온라인 채점 결과는 확인하지 않았다.

| 분야 | 확인한 범위 | 아직 확인하지 못한 범위 |
|---|---|---|
| 탐색 9개 | 동일한 `search` 구현을 사용한 제출본 9개와 사용자 정의 정책 | 모든 정책 조합의 정당성, 전 문제 수기 C++ 대비 성능 |
| 구간 집계 8개 | 공통 일반 트리 4개와 지연 트리 4개에 서로 다른 연산 적용 | 임의 연산의 대수 법칙, 모든 길이와 값에서의 안전성 |
| DP 7개 | 기존 선언 3개 및 공통 스케줄 4개, 그중 2개는 실행 순서도 교체 | 모든 점화식의 자동 순서 결정과 저장 공간 축소, 11049의 시간 목표 |
| 문자열 1개 | 35159의 여섯 구현, 다른 문제에서 같은 접두 집계 규칙 재확인 | 임의 위치 집합 질의의 자동 변환, 이차 기준식의 최대 길이 직접 실행 |

표의 **건수**는 각 문제에 사용한 생성 입력 수다. 확대 입력을 포함하며 동일한 입력을 다른 컴파일러·프로필로 실행한 횟수는 더하지 않았다. 기존 풀이 링크는 구현 차이를 확인하기 위한 것이다. 해당 파일도 새 검사와 똑같은 입력으로 재실행한 경우만 별도 대조로 표시한다. 바탕이 되는 개발판과 이전 회귀 결과는 [인계 기록](HANDOFF.md)에서 구분할 수 있다.

## 16.1 · 상태와 탐색 정책

[탐색 모듈](../stdlib/traversal.ez)의 `search`는 상태 타입, 읽기 전용 문맥, 후보를 저장할 컨테이너를 받는다. 이웃 수와 순번별 전이, 허용 여부, 방문 키, 거리 갱신, 다음 후보 선택, 진입·종료 관측과 목표 판정을 교체한다. [검사](../tests/test_traversal.py)에서 GCC와 Clang 각각 Release 소형 791건과 대형 9건을 독립 정답과 대조했다.

| 새 풀이 | 기존 풀이 | 교체한 부분과 확인한 성질 | 대조 방법 | 건수 |
|---|---|---|---|---:|
| [1260](../solutions/extra/1260/traversal.ez) | [직접](../solutions/boj/1260/manual.ez) | 정렬한 동일 이웃·기록기에서 LIFO와 FIFO, 방문 확정 시점을 교체 | 재귀 DFS와 큐 BFS의 방문열을 줄별로 비교 | 90 |
| [2178](../solutions/extra/2178/traversal.ez) | [직접](../solutions/boj/2178/manual.ez) | 격자에서 통과할 칸과 도착점만 지정 | 좌표 집합을 거리별로 확장 | 53 |
| [2206](../solutions/extra/2206/traversal.ez) | [직접](../solutions/boj/2206/manual.ez) | 위치에 파괴 여부를 더해 같은 칸의 두 방문을 구별 | 남은 파괴 횟수로 상태를 구성 | 53 |
| [14442](../solutions/extra/14442/traversal.ez) | 추가 사례 | 불리언을 0~K 정수로 바꾸고 방문 키 폭을 K+1로 확장 | 예산별 층 탐색, K=10 대형 격자 | 93 |
| [16933](../solutions/extra/16933/traversal.ez) | 추가 사례 | 시간 비트를 추가하고 이동과 제자리 대기에 모두 반영 | 거리 홀짝별 방문 집합과 낮의 파괴 조건 | 93 |
| [1194](../solutions/extra/1194/traversal.ez) | 추가 사례 | 열쇠 6비트, 문 통과 조건, 여러 출구 | 비트 연산 대신 문자 집합으로 열쇠를 기록 | 110 |
| [7576](../solutions/extra/7576/traversal.ez) | [직접](../solutions/boj/7576/manual.ez) | 시작점 벡터 전체를 거리 0으로 초기화하고 끝까지 탐색 | 하루 단위 동시 갱신과 남은 칸 비교 | 106 |
| [13549](../solutions/extra/13549/traversal.ez) | [역방향 점화식](../solutions/boj/13549/manual.ez) | 0은 덱 앞, 1은 뒤에 넣고 더 짧은 재방문 허용 | 목표에서 마지막 두 배 이동을 거슬러 계산 | 112 |
| [1753](../solutions/extra/1753/traversal.ez) | [직접](../solutions/boj/1753/manual.ez) · [ez.graph](../solutions/boj/1753/library.ez) | 최소 거리 후보를 고르고 오래된 후보를 제외 | 소형 Floyd–Warshall, 대형 Python 힙과 거리표 비교 | 90 |

[재사용량과 측정 방법](TRAVERSAL.md)에 따르면 각 풀이에서 도달하는 공통 함수는 합계 636행, 입출력을 포함한 풀이 코드는 252행이다. **공통률은 71.6%**다. 모듈은 실제로 107행을 저장하며 그중 44행이 모든 풀이에 쓰인다. 수기 C++20과 같은 방향의 알고리즘으로 최대 크기를 측정한 탐색 사례는 1753이다. 시간비는 GCC 1.168배, Clang 1.199배로 측정됐고 후자는 목표 경계에 가깝다.

**M13에서 남은 확인 사항**

- 1260의 출력은 진입 순서만 요구한다. 종료 순서는 별도 Debug 사례에서 벡터 스택, 깊이 제한, 중복 시작점과 함께 확인했다. 모든 그래프에서 재귀 DFS와 종료열까지 대조한 결과는 없다.
- `step`·`improve`·`peek`·`visit`의 잘못된 서명 네 건은 컴파일 단계에서 거부됐다. 같은 서명끼리 섞었을 때 최단 거리나 종료를 보장하는지는 검사하지 않는다. 단위 비용의 첫 방문, 0·1 비용의 재완화, 비음수 간선의 최소 거리 선택은 서로 다른 전제다.
- 현재 모듈은 배열 칸 번호로 구분 가능한 상태와 인덱스로 열거하는 이웃을 쓴다. 희소한 사용자 키의 자동 압축이나 임의의 생성기 중단·재개 비용은 측정하지 않았다. 목표에서 멈춘 뒤 다른 모든 거리까지 확정됐다고 가정해서는 안 된다.
- 검사에는 유효한 대형 입력과 작은 방어 입력이 함께 들어간다. 예를 들어 2178의 도달 불가 처리를 따로 확인한다. 전체 9개 풀이에 Debug·Windows·공식 예제 검사까지 적용했다는 근거로 사용할 수 없다.

## 16.2 · 병합과 갱신

[집계 모듈](../stdlib/aggregation.ez)의 일반 트리는 `merge`와 항등원을, 지연 트리는 `apply`와 `compose`까지 받는다. 내부 구간은 0부터 시작하는 반열린 구간이다. 입력의 끝점 변환은 각 풀이가 맡는다.

| 새 풀이 | 기존 풀이 | 교체한 연산과 주요 경계 | 건수 |
|---|---|---|---:|
| [2042](../solutions/extra/2042/aggregation.ez) | [내장 트리](../solutions/boj/2042/library.ez) | 점 대입, 64비트 잔여 합, 항등원 0 | 73 |
| [10868](../solutions/extra/10868/aggregation.ez) | 추가 사례 | 최솟값, 항등원은 부호 있는 64비트 최댓값 | 67 |
| [11505](../solutions/extra/11505/aggregation.ez) | [내장 트리](../solutions/boj/11505/library.ez) | 법 1,000,000,007의 곱, 항등원 1 | 67 |
| [10999](../solutions/extra/10999/aggregation.ez) | [직접](../solutions/boj/10999/manual.ez) · [ez.ds](../solutions/boj/10999/library.ez) | 길이×증분을 합에 반영하고 태그는 덧셈으로 합성 | 73 |
| [1395](../solutions/extra/1395/aggregation.ez) | [직접](../solutions/boj/1395/manual.ez) | 켜진 수를 길이에서 빼고 반전 태그는 XOR로 결합 | 67 |
| [12844](../solutions/extra/12844/aggregation.ez) | [직접](../solutions/boj/12844/manual.ez) | 홀수 길이에서만 구간 XOR이 바뀌고 짝수 길이에서도 태그 유지 | 72 |
| [13925](../solutions/extra/13925/aggregation.ez) | [직접](../solutions/boj/13925/manual.ez) | 곱과 덧셈을 두 계수로 표현하고 이전 연산 다음에 새 연산 적용 | 73 |
| [16993](../solutions/extra/16993/aggregation.ez) | 추가 사례 | 길이·합·접두·접미·최대 연속합을 순서대로 병합, 음수만 있는 구간 포함 | 67 |

[검사](../tests/test_aggregation.py)의 [GCC](../benchmarks/results/aggregation-tests-gcc.json)·[Clang](../benchmarks/results/aggregation-tests-clang.json) 기록은 도구별 Debug와 Release 각각 559건과 추가 속성 검사 8건을 포함한다. 소형 연속합은 비어 있지 않은 부분 배열을 열거했다. 각 문제에 무작위 64건과 최대 규모 1건이 포함된다. 잘못된 타입 6건과 Debug 범위 오류도 검사했다. 유한한 표본으로 결합법칙·항등원·갱신 합성 순서의 반례를 찾을 수 있지만 모든 입력의 법칙을 증명하지는 않는다.

[집계 측정](AGGREGATION.md)의 공통률은 **390/(390+151) = 72.09%**다. 2042에서 11505로 옮길 때 병합 본문과 항등원만 바뀐다. 10999의 합성형과 [자동 전략](../solutions/extra/10999/auto.ez)은 서로 다른 구현이다. 자동 선택은 두 Fenwick 트리를 사용한다. 수기·템플릿 C++과 네 ez 구현의 저장 구조도 달라 시간 차이를 콜백 한 개의 비용으로 환산할 수 없다.

## 16.3 · 상태와 실행 순서

[스케줄 검사](../tests/test_schedules.py)는 처음 세 문제의 기존 선언을 다시 사용한다. 뒤의 네 문제는 [ez.schedules](../stdlib/schedules.ez)에 초기값·후보 수·두 선행 번호·결합 함수를 전달한다. 각 행의 건수는 기본 풀이 한 개 기준이다.

| 풀이 | 이전 직접 구현 | 상태와 순서에서 바꾼 부분 | 독립 정답 | 건수 |
|---|---|---|---|---:|
| [1149](../solutions/extra/1149/rolling.ez) | [직접](../solutions/boj/1149/manual.ez) | 집과 색을 좌표로 두고 직전 행 유지 | 색 배치 열거 | 33 |
| [11726](../solutions/extra/11726/auto.ez) | [직접](../solutions/boj/11726/manual.ez) | 두 초깃값과 점화식, 모듈러 행렬 전개 후보 | 이항계수 합 | 37 |
| [12865](../solutions/extra/12865/auto.ez) | [직접](../solutions/boj/12865/manual.ez) | 이전 행 참조를 보존하는 용량 내림차순 후보 | 물건 부분집합 열거 | 33 |
| [11049](../solutions/extra/11049/schedule.ez) | [직접](../solutions/boj/11049/manual.ez) | 짧은 구간을 먼저 계산하고 좌우 값을 결합 | 인접 행렬을 먼저 곱하는 모든 순서 | 65 |
| [2098](../solutions/extra/2098/schedule.ez) | [직접](../solutions/boj/2098/manual.ez) | 현재 정점과 남은 집합에서 비트를 하나씩 제거 | 방문 순열 열거 | 33 |
| [2533](../solutions/extra/2533/schedule.ez) | [직접](../solutions/boj/2533/manual.ez) | 역 BFS 번호와 선택 여부로 자식부터 계산 | 정점 덮개 열거 | 33 |
| [1520](../solutions/extra/1520/schedule.ez) | [직접](../solutions/boj/1520/manual.ez) | 엄격히 낮은 인접 칸만 의존하고 도달한 상태를 기억 | 높이 순서로 경로 수 전파 | 114 |

GCC와 Clang 각각 348건을 대조했다. 11049와 2098에서는 콜백을 유지한 채 `tabulate`와 `memoize` 호출만 맞바꿔 98건을 추가 대조했다. 후자는 명시적 스택으로 순환을 검사하며 요청한 상태에서 닿지 않는 영역은 검사하지 않는다. `tabulate`는 선행 번호가 현재 번호보다 작은지 확인한다. 두 방식 모두 전체 표를 확보한다. [스케줄 비교](SCHEDULES.md)에서 최종 11049 상향식 시간은 수기 C++20의 GCC 8.99배·Clang 7.78배였다. 순서 교체는 동작하지만 1.20배 시간 목표는 넘었다.

[기존 전략 검사](../tests/test_dp_plans.py)는 11726과 12865의 기준·명시·자동 전략을 함께 대조한다. [별도 12865 합성형](../solutions/extra/12865/composed.ez)은 무게·가치 추출 함수를 받고 갱신할 용량 상한과 물건 순서를 조정한다. [측정](KNAPSACK_COMPOSED.md)에서 최대 용량 시간비는 GCC 1.120배·Clang 1.067배였고, 용량 1,000의 GCC 결과는 1.279배였다. 이 풀이의 일반 함수 토큰 비중은 여러 문제에서 측정한 공통률과 구분한다.

## 16.4 · 35159의 반복 집계

[전수 정답기](../solutions/extra/35159/oracle.py)는 짧은 문자열의 인접 교환 그래프를 거꾸로 탐색한다. [수기 C++20](../solutions/extra/35159/reference.cpp), [명령형 ez](../solutions/extra/35159/imperative.ez), [선언형 기준](../solutions/extra/35159/declarative.ez), [명시적 접두 전략](../solutions/extra/35159/prefix.ez), [자동 선택](../solutions/extra/35159/auto.ez)을 비교했다.

- 기준식은 매 위치 i에서 그 앞의 C와 P를 다시 세므로 두 조건을 합쳐 n(n−1)번 평가한다. 불변 문자열과 0부터 한 칸씩 커지는 접두 구간에서 현재 문자를 반영하기 전에 카운터를 읽으면 같은 값을 얻는다. 두 카운터로 바꾼 순회는 O(n) 시간, 입력 문자열 외 O(1) 공간이다.
- [대조 검사](../tests/test_35159.py)에서 길이 4~8의 유효한 경우 6,612개, 무작위 160건, 원문 예제 4건과 최대 길이 1,000,000자 4건을 확인했다. 이차 기준식과 직접 비교한 길이는 4,096까지다. 큰 입력에서는 가능한 분할점 전체를 평가한 독립 계산과 선형 구현을 비교했다.
- [10799](../solutions/extra/35159/10799/auto.ez)에서도 같은 규칙이 여는 괄호의 접두 개수를 계산한다. 임의의 집합 표현까지 변환한다는 보장은 없다. [기존 측정](BOJ_35159.md)에서 35159 자동 선택은 시간·RSS 목표를 충족했지만 GCC 명령형은 1.423배였다. 카운터 상한을 확인한 [추가 구현](35159_BOUNDED.md)의 별도 측정도 보존했다.

## M20에서 연결할 수 있는 근거

[카탈로그](../stdlib/catalog.json)의 절 번호와 아래 구현의 연결은 알고리즘 원리를 기준으로 한다. 카탈로그에 이미 등록된 다른 함수의 실행 근거를 새 풀이로 대신하지 않는다.

| 관련 항목 | 직접 연결할 사례 | 증거의 한계 |
|---|---|---|
| [4.2 BFS](ALGORITHM_CATALOG.md#bfs), [4.2.1 0-1 BFS](ALGORITHM_CATALOG.md#bfs01), [4.3 다익스트라](ALGORITHM_CATALOG.md#dijkstra) | 1260·2178·2206·14442·16933·1194·7576, 13549, 1753 | 같은 원리의 새 정책 조합이다. 기존 그래프 API를 직접 실행한 기록은 별도로 유지한다. |
| [3.4 세그먼트 트리](ALGORITHM_CATALOG.md#segment_tree), [3.4.1 지연 전파](ALGORITHM_CATALOG.md#lazy_segment_tree) | 2042·10868·11505·16993, 10999·1395·12844·13925 | `ez.aggregation`의 검증이다. 기존 `ez.ranges`와 `ez.ds`의 모든 조합을 다루지는 않는다. |
| [5.1 트리 BFS](ALGORITHM_CATALOG.md#tree_bfs), [5.1.2 트리 DP](ALGORITHM_CATALOG.md#tree_dp) | 2533은 기존 `tree_bfs`를 직접 호출한다. | 정점 덮개의 전이와 기존 거리 합의 전이는 다르다. |
| [6.2 비트마스크 DP](ALGORITHM_CATALOG.md#bitmask_dp), [1.6 행렬 거듭제곱](ALGORITHM_CATALOG.md#matrix_power) | 2098의 남은 집합, 11726의 행렬 전략 | 2098은 없는 간선을 건너뛴다. 11726의 전략 선택은 행렬 모듈 자체의 검증과 구분한다. |

[DFS](ALGORITHM_CATALOG.md#dfs), [0/1 배낭](ALGORITHM_CATALOG.md#knapsack), [접두 합](ALGORITHM_CATALOG.md#prefix_sum)처럼 카탈로그에서 `teamnote`가 비어 있는 항목에 새 절 번호를 붙이지 않았다. 11049의 구간 분할과 1520의 의존 그래프 검사도 이름이 비슷한 다른 최적화·정렬 구현을 검증한 건수에 더하지 않는다.

## 재현

저장소 루트에서 Linux용 Python 3, Make, GCC와 Clang을 사용한다. Python 단언은 켜 둔다. 첫 블록은 임베드한 표준 모듈과 소스가 일치하는지 확인하고 두 C++ 도구로 각 입력을 검사한다. `--limits`는 탐색과 DP에서 확대 입력을 추가한다. 집계 검사는 기본으로 최대 규모를 포함한다. 결과 파일에는 매 실행 새 경로를 사용한다.

```sh
set -eu
python3 -B tools/embed_stdlib.py --check
make build/ezc
out=$(mktemp -d)
for cxx in g++ clang++; do
    python3 -B tests/test_traversal.py --ezc build/ezc --cxx "$cxx" --limits
    python3 -B tests/test_aggregation.py --ezc build/ezc --cxx "$cxx" --out "$out/aggregation-$cxx.json"
    python3 -B tests/test_schedules.py --ezc build/ezc --cxx "$cxx" --limits
    python3 -B tests/test_dp_plans.py --ezc build/ezc --cxx "$cxx"
    python3 -B tests/test_35159.py --ezc build/ezc --cxx "$cxx" --out "$out/strings-$cxx.json"
done
build/ezc explain solutions/extra/35159/auto.ez --json
```

성능은 다음 명령으로 별도 측정한다. `--bench`는 위의 소형 검사도 함께 실행하고 측정값을 표준 출력에 기록한다. 나머지 측정기는 JSON 파일을 쓴다. 입력 크기와 자료구조, 시간 통계의 정의가 다르므로 다른 문제의 배율을 평균 내지 않는다.

```sh
set -eu
out=$(mktemp -d)
for cxx in g++ clang++; do
    python3 -B tests/test_traversal.py --ezc build/ezc --cxx "$cxx" --bench
    python3 -B tests/test_schedules.py --ezc build/ezc --cxx "$cxx" --bench
    python3 -B benchmarks/aggregation.py --ezc build/ezc --cxx "$cxx" --out "$out/range-$cxx.json"
    python3 -B benchmarks/knapsack_composed.py --ezc build/ezc --cxx "$cxx" --out "$out/pack-$cxx.json"
    python3 -B benchmarks/kcpc.py --ezc build/ezc --cxx "$cxx" --out "$out/kcpc-$cxx.json"
    python3 -B benchmarks/kcpc_bounded.py --ezc build/ezc --cxx "$cxx" --out "$out/bounded-$cxx.json"
done
```
