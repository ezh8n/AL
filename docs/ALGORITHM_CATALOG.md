# ez 알고리즘 카탈로그

[목록 데이터](../stdlib/catalog.json)를 고친 뒤 `python tools/algorithm_coverage.py --write`로 세 문서를 갱신한다. `--check`는 문서와 데이터의 차이, 등록한 문제 번호와 로컬 보고서의 소스 해시를 검사한다.

[팀 노트 15쪽 대조표](TEAMNOTE_COVERAGE.md) · [실제 언어 명세](SPEC.md) · [직접 구현](MANUAL_IMPLEMENTATION.md) · [자료구조](STDLIB.md) · [그래프](GRAPH_LIBRARY.md) · [점화식과 전략](DP.md) · [검사 기록](TEST_REPORT.md)

## 지원 범위를 읽는 법

모듈은 책임을 나눈 설계 단위다. ‘ez 모듈’로 표시된 API에만 해당 import를 사용한다. ‘내장’은 컴파일러가 제공한다. ‘전략’은 명세에 맞는 점화식에서만 선택한다. 순수 API는 공개 ez 모듈에서 구현한 기능을 센다. [6단계 판정](TEAMNOTE_COVERAGE.md#6단계-판정)을 참고한다. ez.ds의 [사용자 정의 지연 전파](../examples/library/ds/lazy_action.ez)는 병합·적용·합성을 함수로 받는다. 특정 태그의 법칙을 각 호출자가 검증해야 한다.

직접은 알고리즘 본체를 작성한 순수 ez 파일이다. 미등록은 작성 불가를 뜻하지 않는다. 검사는 해당 행의 근거가 있는 경우만, 측정은 기록된 특정 부하만 센다. 같은 항목에 직접·라이브러리·검사·측정이 겹칠 수 있다. 개별 검사나 측정 기록은 모든 변형의 검증, 성능 목표 달성, 온라인 AC를 보장하지 않는다. BOJ는 [문제 메타데이터](https://github.com/Hiyabye/solvedac/tree/4c67dbc6dcec323dd3af0c03d639077aabb66389/data)와 대조한 응용 후보이며 해법은 여러 가지일 수 있다.

| 범위 | 항목 | 직접 | 순수 API | 일부 | 전략 | 대조 | 실전 검증 | 측정 |
|---|---|---|---|---|---|---|---|---|
| 전체 | 161 | 79 | 145 | 3 | 1 | 144 | 19 | 146 |
| 팀 노트 | 139 | 61 | 137 | 0 | 0 | 137 | 18 | 137 |
| ez.traversal | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.aggregation | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.schedules | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.core | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.io | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.collections | 5 | 5 | 1 | 2 | 0 | 0 | 0 | 0 |
| ez.algorithm | 5 | 4 | 4 | 0 | 0 | 4 | 0 | 4 |
| ez.math | 6 | 2 | 2 | 1 | 0 | 2 | 1 | 2 |
| ez.poly | 2 | 2 | 2 | 0 | 0 | 2 | 1 | 2 |
| ez.geometry | 3 | 3 | 3 | 0 | 0 | 3 | 1 | 3 |
| ez.ds | 5 | 5 | 1 | 0 | 0 | 1 | 0 | 2 |
| ez.graph | 3 | 3 | 2 | 0 | 0 | 2 | 1 | 2 |
| ez.flow | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 1 |
| ez.tree | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 1 |
| ez.dp | 5 | 4 | 4 | 0 | 1 | 4 | 2 | 5 |
| ez.string | 4 | 4 | 4 | 0 | 0 | 4 | 2 | 4 |
| ez.bit | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.util | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 1 |
| ez.testing | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.automata | 2 | 1 | 2 | 0 | 0 | 2 | 0 | 2 |
| ez.comb | 10 | 2 | 10 | 0 | 0 | 10 | 0 | 10 |
| ez.components | 5 | 4 | 5 | 0 | 0 | 5 | 0 | 5 |
| ez.connect | 3 | 3 | 3 | 0 | 0 | 3 | 0 | 3 |
| ez.contracts | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ez.games | 5 | 1 | 5 | 0 | 0 | 5 | 0 | 5 |
| ez.matching | 5 | 1 | 5 | 0 | 0 | 5 | 0 | 5 |
| ez.matrix | 2 | 2 | 2 | 0 | 0 | 2 | 0 | 2 |
| ez.networks | 6 | 1 | 6 | 0 | 0 | 6 | 0 | 6 |
| ez.optimization | 5 | 3 | 5 | 0 | 0 | 5 | 0 | 5 |
| ez.paths | 7 | 5 | 7 | 0 | 0 | 7 | 0 | 7 |
| ez.polygon | 7 | 3 | 7 | 0 | 0 | 7 | 0 | 7 |
| ez.ranges | 6 | 2 | 6 | 0 | 0 | 6 | 0 | 6 |
| ez.rooted | 7 | 5 | 7 | 0 | 0 | 7 | 0 | 7 |
| ez.textindex | 6 | 4 | 6 | 0 | 0 | 6 | 0 | 6 |
| ez.countmore | 11 | 2 | 11 | 0 | 0 | 11 | 2 | 11 |
| ez.data | 7 | 3 | 7 | 0 | 0 | 7 | 4 | 7 |
| ez.dialog | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 1 |
| ez.plane | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 9 |
| ez.residues | 2 | 0 | 2 | 0 | 0 | 2 | 1 | 2 |
| ez.spectrum | 2 | 0 | 2 | 0 | 0 | 2 | 0 | 2 |
| ez.toolbox | 4 | 0 | 4 | 0 | 0 | 4 | 0 | 4 |
| ez.treemore | 5 | 1 | 5 | 0 | 0 | 5 | 0 | 5 |
| ez.advanced | 2 | 1 | 2 | 0 | 0 | 2 | 1 | 2 |

## 모듈별 경계와 보완 과제

목록은 개별 계약을 정리한 항목을 센다. 아래 추가 API 과제는 계약과 사례를 등록할 때 개별 분모에 넣는다.

| 모듈 | 책임 | 기존 기능과 후속 점검 |
|---|---|---|
| ez.traversal | 상태·인접 전이·도착 판정으로 구성하는 탐색 | [탐색 9개 사례](TRAVERSAL.md)와 방문 정책 분리 |
| ez.aggregation | 구간 병합과 지연 갱신 합성 | [구간 8개 사례](AGGREGATION.md)와 사용자 정의 연산 법칙 검사 |
| ez.schedules | 상향식·메모이제이션이 공유하는 의존 관계와 점화식 | [DP 전략](SCHEDULES.md)과 분할 순회 비용 절감 |
| ez.core | 스칼라 타입, 범위, 도메인·좌표와 변환 | 정수·불리언·범위와 명목 좌표를 지원한다. clamp, swap_at과 비교 함수를 받는 choose를 제공한다. Pair, Tuple, Optional과 일반 형 변환을 보완한다. |
| ez.io | 입력·출력·버퍼와 대화 효과 | 정수·문자열 토큰, 줄 단위 입력과 EOF, 출력과 프로토콜별 flush 규칙을 구분한다. 정밀도가 필요한 실수와 그래프 입력 도우미를 보완한다. |
| [ez.collections](#ez-collections) | 컨테이너의 저장 순서, 용량과 변경 연산 | 고정 용량 정수 순환 큐와 최소 힙을 제공한다. Vector, Set/Multiset, Map/Multimap, HashSet/HashMap의 소유·복사 비용을 정한다. |
| [ez.algorithm](#ez-algorithm) | 검색·정렬·순열과 구간 순회 | 정수 힙 정렬과 뒤집기 및 두 경계 검색은 ez.algorithm에 있다. stable_sort, unique, binary_search, next/prev_permutation, 극값·위치, sum/product/count/find, 차분·부분합, enumerate, zip, partition, 투 포인터와 슬라이딩 윈도를 대조한다. sum·min·max는 배열 내장이다. |
| [ez.math](#ez-math) | 정수·조합·행렬 연산 | 최대공약수·최소공배수, 체와 모듈러 연산, 음수 올림·내림 나눗셈을 제공한다. 약수 처리·행렬·가우스 소거를 보완한다. |
| [ez.poly](#ez-poly) | 변환과 다항식 계수 연산 | 두 소수 법의 NTT와 합성곱을 제공한다. 임의 법, 복소 FFT, 역원·평가·보간의 차수와 오차 모델을 정한다. |
| [ez.geometry](#ez-geometry) | 정수·실수 도형과 퇴화 판정 | 선·선분·원의 값 타입, 점과 직선 거리, 최근접 점 쌍, 원과 직선 및 두 원의 교점을 보완한다. |
| [ez.ds](#ez-ds) | 동적 구간 집계·분할·연결 | 일반 지연 전파로 합성 규약을 지정할 수 있다. 가중 DSU, 동적 트리, 정렬 집합을 보완한다. 문자 트라이는 ez.string이 담당한다. |
| [ez.graph](#ez-graph) | 그래프 표현, 탐색과 경로 | 가중 인접 리스트와 단일 시작점 BFS·다익스트라를 제공한다. 다중 시작점과 오일러 경로·회로를 보완한다. |
| [ez.flow](#ez-flow) | 매칭·잔여 네트워크와 컷 | 호프크로프트–카프와 유량 변형을 작은 모든 매칭·컷 열거와 대조한다. |
| [ez.tree](#ez-tree) | 루트·경로·부분 트리와 동형 | 가중 LCA, 지름, 루트 재지정, 가상 트리를 확장한다. 트리 DP는 여기서 한 번 센다. |
| [ez.dp](#ez-dp) | 상태 전개·후보 선택과 메모리 최적화 | 메모이제이션, 표 계산, 구간·자릿수 DP와 단조 큐 최적화를 보완한다. 일반 자동 최적화는 전제 증명이 필요하다. |
| [ez.string](#ez-string) | 문자열 표현·검색·색인과 패턴 | 토큰 입력과 바이트 접근을 바탕으로 생성·비교·분할·부분 문자열·연결의 인코딩과 복사 비용을 고정한다. |
| [ez.bit](#ez-bit) | 비트 폭과 집합 연산 | 정수 연산과 배열 기반 비트 집합, 마스크·부분집합 도우미를 제공한다. 크기 변경과 다른 저장 형식을 보완한다. |
| [ez.util](#ez-util) | 재현 가능한 보조 함수와 진단 | 좌표 압축을 제공한다. 범위 도우미와 출력·로깅, 시간 측정을 제출 경로에서 분리한다. |
| ez.testing | 명세·시드·독립 판정·축소·재생·추적 | next_seed와 equal_elements를 제공한다. 문제 명세, 경계·난수 생성, 차등·속성 검사, 사용자 판정, 축소와 재생은 기존 CLI를 사용한다. |
| [ez.automata](#ez-automata) | 소문자 패턴 사전과 접미 오토마톤 | 빈 패턴과 중복 패턴의 규칙을 구분한다. |
| [ez.comb](#ez-comb) | 조합 수열과 소수 법 이항표 | 소수 법과 표 크기는 호출자가 보장한다. |
| [ez.components](#ez-components) | 강연결·이중연결 성분과 2-SAT | 명시적 스택과 정·역 간선 번호를 사용한다. |
| [ez.connect](#ez-connect) | 서로소 집합과 시점별 연결성 | 기록을 남길 때는 경로 압축을 쓰지 않는다. |
| ez.contracts | 배열·정수·그래프의 실행 전제 검사 | 검사한 호출의 결과만 판정한다. |
| [ez.games](#ez-games) | 부분집합 변환과 유한 게임 | 님 규칙과 유한 비순환 게임을 나눠 계산한다. |
| [ez.matching](#ez-matching) | 이분 매칭과 덮개 복원 | DAG의 직접 간선과 도달 관계를 구분한다. |
| [ez.matrix](#ez-matrix) | 나머지 행렬 연산 | 평면 배열과 명시한 차원을 사용한다. |
| [ez.networks](#ez-networks) | 증강 경로와 컷 응용 | 잔여 그래프의 소유자와 용량·비용의 상계를 확인한다. |
| [ez.optimization](#ez-optimization) | 최적 분할·직선·단조 탐색 | 음이 아닌 가중치와 기울기 순서 등 개별 전제를 확인한다. |
| [ez.paths](#ez-paths) | 그래프 저장·거리·신장 숲·순서 | 부호 있는 거리와 미도달 여부를 분리한다. |
| [ez.polygon](#ez-polygon) | 정수 다각형과 직선 | 정수 차, 내적·외적과 누계가 표현 가능한 범위를 구분한다. |
| [ez.ranges](#ez-ranges) | 한 구간의 최솟값·개수·합 | 정적 질의와 갱신 가능한 표를 구분한다. |
| [ez.rooted](#ez-rooted) | 루트 트리 탐색·분해·부호화 | 연결된 무방향 트리와 번호 규칙을 전제로 한다. |
| [ez.textindex](#ez-textindex) | 수열의 접미사와 일치 구간 | 입력의 논리 좌표와 0부터 세는 위치를 구분한다. |
| [ez.countmore](#ez-countmore) | 정수 계수·주기·구간 합 | 입력 한도와 합동 조건의 실패 규칙을 구분한다. |
| [ez.data](#ez-data) | 오프라인 질의·동적 트리와 트라이 | 노드 풀과 좌표 및 연산 전제를 확인한다. |
| [ez.dialog](#ez-dialog) | 대화의 순서와 질의 예산 | 질의와 응답 입출력은 최상위 문장이 담당한다. |
| [ez.plane](#ez-plane) | 실수 평면 기하 | 오차 단위와 유효 좌표 범위를 명시한다. |
| [ez.residues](#ez-residues) | 소수 법 연산·일반 법 합성곱 | 법과 길이는 각 API의 범위를 지킨다. |
| [ez.spectrum](#ez-spectrum) | 실수 FFT와 정수 다항식 근사 곱 | 반올림한 정수의 정확성을 일반적으로 보장하지 않는다. |
| [ez.toolbox](#ez-toolbox) | 인덱스·선택값, 정수 입력, 난수·수열 보조 | 고정폭 변환과 수열 일치 후보의 전제를 구분한다. |
| [ez.treemore](#ez-treemore) | 트리 동형과 분해·집합 병합·숲 계수 | 라벨과 지정 루트 및 다중 간선의 의미를 정한다. |
| [ez.advanced](#ez-advanced) | 순서 통계와 상하한·덧셈이 섞인 구간 질의 | 재사용 노드 풀과 센티널, 합·곱의 표현 범위를 확인한다. |

## 직접 구현 우선 항목

순수 ez 예제가 등록된 목표는 30/30개다. FFT와 NTT 중 하나를 선택하는 목표는 한 번만 센다. 개별 항목 표에는 둘을 별개로 둔다. [구현별 범위와 재현법](MANUAL_IMPLEMENTATION.md)도 참조한다.

- [x] [스택](#stack)
- [x] [큐](#queue)
- [x] [이진 힙](#binary_heap)
- [x] [우선순위 큐](#priority_queue)
- [x] [DSU](#dsu)
- [x] [Fenwick Tree](#fenwick)
- [x] [반복형 세그먼트 트리](#segment_tree)
- [x] [지연 전파 세그먼트 트리](#lazy_segment_tree)
- [x] [영속 세그먼트 트리](#persistent_segment_tree)
- [x] [깊이 우선 탐색](#dfs)
- [x] [너비 우선 탐색](#bfs)
- [x] [다익스트라](#dijkstra)
- [x] [벨만–포드](#bellman_ford)
- [x] [플로이드–워셜](#floyd_warshall)
- [x] [크루스칼](#kruskal)
- [x] [타잔 강연결 성분](#scc)
- [x] [디닉 최대 유량](#dinic)
- [x] [이진 리프팅·최소 공통 조상](#lca)
- [x] [무거운 경로 분할 HLD](#hld)
- [x] [트리 DP](#tree_dp)
- [x] [엄격 증가 LIS 길이](#lis)
- [x] [0/1 배낭](#knapsack)
- [x] [볼록 껍질 트릭](#cht)
- [x] [KMP](#kmp)
- [x] [문자 트라이](#trie)
- [x] [아호–코라식](#aho_corasick)
- [x] [접미사 배열](#suffix_array)
- [x] [복소 FFT](#fft) 또는 [정수론적 변환](#ntt)
- [x] [행렬과 행렬 곱](#matrix)
- [x] [정수 볼록 껍질](#hull_int)

## 의존 관계와 비용

항목 이름 아래의 선행 링크는 설계에서 재사용할 기법을 가리킨다. 실제 모듈 import나 다른 구현을 강제하지 않는다. 예를 들어 M8 LIS는 lower_bound와 같은 검색 원리를 쓰지만 해당 ez 모듈을 호출하지 않는다. 순환과 미등록 ID는 생성 전에 거부한다.

`python tools/algorithm_coverage.py --dot`은 선행 항목에서 응용으로 향하는 그래프를 표준 출력에 쓴다. `python tools/algorithm_coverage.py`는 개발용 JSON 통계만 출력하며 빌드나 채점을 실행하지 않는다.

시간과 공간은 별도 표시가 없으면 단위 연산 모델의 O 상계다. n,m은 입력 크기 또는 정점·간선 수, q는 질의·갱신 수, U는 값 범위의 크기, B는 블록 크기, w는 비트 폭, σ는 문자 수, N은 노드·상태 수다. 로그는 최소 한 단위로 읽는다. 큰 정수의 비트 비용, 입력 저장과 출력 자체는 별도다. ‘필요 기능’은 설계 요구다. 예제 없는 문법의 지원을 의미하지 않는다.

## 구현과 근거

실행 시간 배율은 [측정 조건](BENCHMARKS.md)의 특정 부하에만 해당한다. M4는 같은 부하에서의 수기 C++과 비교했다. M8은 각각 참조 전개와 선택 전략을 비교했다. 10999는 직접 지연 전파, 라이브러리, 두 Fenwick 응용과 수기 C++을 비교했다.

GCC와 Clang 링크는 파일 이름·문제 번호·원본 SHA-256을 대조한 로컬 검사다. 대조는 두 도구의 경계·무작위 검사가 모두 확인된 행을 센다. 예제의 적용 범위와 표준 모듈의 지원 범위는 다를 수 있다. 등록한 보고서의 컴파일러와 입력에만 적용된다.

| 항목 | 직접 | 구현·사용 예제 | 제공 API | 검사 근거 | 측정 근거 |
|---|---|---|---|---|---|
| [정수·실수·인덱스](#types) | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | index_option, signed_option, unsigned_option, value_or | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) |
| [균등 정수·셔플](#random) | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | draw_below, shuffle_values | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) |
| [좌표 압축](#compression) | [직접](../solutions/boj/18870/library.ez) | [ez 모듈](../stdlib/util.ez) [예제](../examples/m14/sequence.ez) | compress(a, ranks, keys) | 18870/library.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/sequence.py)<br>[13547](../solutions/extra/13547/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [파라메트릭 서치](#parametric_search) | [직접](../solutions/boj/1654/manual.ez) | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | first_true | 1654/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) |
| [SWAR 정수 입력](#fast_input) | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | next_decimal | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) |
| [대화형 입출력](#interactive) | — | [ez 모듈](../stdlib/dialog.ez) [예제](../examples/m14/sphinx.ez) | dialog_begin, dialog_state, dialog_remaining, dialog_request, dialog_reply, dialog_finish | [두 프로토콜 1,104건 재생](../benchmarks/m7_interact.py)<br>[독립 대조](../tests/m14/dialog.py) | [전달 시간 측정, 수기 비교 없음](../benchmarks/results/m7-gcc.json) |
| [나머지 정규화](#mod_normalize) | — | [ez 모듈](../stdlib/math.ez) [예제](../examples/m14/counting.ez) | mod_normalize(a, m) | [모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/counting.py)<br>[2086](../solutions/extra/2086/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [모듈러 거듭제곱](#mod_pow) | [직접](../solutions/boj/1629/manual.ez) | [ez 모듈](../stdlib/math.ez) [예제](../examples/m14/counting.ez) | mod_pow(base, exponent, m) · 1 ≤ m ≤ 3037000500 | 1629/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [소수 법 원소와 사칙연산](#mod_field) | — | [ez 모듈](../stdlib/residues.ez) [예제](../examples/m14/residues.ez) | field_add, field_sub, field_mul, field_div | [독립 대조](../tests/m14/residues.py)<br>[13172](../solutions/extra/13172/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [팩토리얼·이항계수](#binomial) | [직접](../solutions/boj/13977/manual.ez) | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | choose_size, choose_build, choose | 13977/manual.ez [GCC](../benchmarks/results/ps-platinum_c-gcc.json) · [Clang](../benchmarks/results/ps-platinum_c-clang.json)<br>11401/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [뤼카 정리](#lucas) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | lucas | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [카탈랑 수](#catalan) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | catalan | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [투표 경로](#ballot) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | ballot | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [완전 순열](#derangement) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | derangements | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [대합 순열](#involution) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | involutions | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [제2종 스털링 수와 벨 수](#stirling2) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | stirling_sets, bell_number | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [제1종 스털링 수](#stirling1) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | stirling_cycles | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [방데르몽드·하키 스틱·이항 제곱합](#binomial_sums) | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | vandermonde, hockey_stick, binomial_square_sum | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [피보나치 빠른 배가](#fibonacci) | [직접](../solutions/boj/11444/manual.ez) | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | fibonacci | 11444/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) |
| [피보나치 합·제곱합·최대공약수·피사노 주기](#fibonacci_identities) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | fibonacci_sum, fibonacci_square_sum, fibonacci_gcd, pisano_power | [독립 대조](../tests/m14/countmore.py)<br>[2086](../solutions/extra/2086/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [확장 유클리드](#extended_gcd) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | extended_gcd | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [일반 법 역원](#mod_inverse) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | mod_inverse | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [일반화 중국인의 나머지 정리](#crt) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | crt_merge | [독립 대조](../tests/m14/countmore.py)<br>[6064](../solutions/extra/6064/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [일차식 내림 합](#floor_sum) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | floor_sum | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [선형 체와 최소 소인수·φ·μ 표](#linear_sieve) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | linear_sieve | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [뫼비우스 반전과 디리클레 합성곱](#mobius) | [직접](../solutions/boj/8464/manual.ez) | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | dirichlet_convolution, mobius_invert | 8464/manual.ez [GCC](../benchmarks/results/ps-diamond_c-gcc.json) · [Clang](../benchmarks/results/ps-diamond_c-clang.json)<br>[독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [서로소 쌍의 수](#coprime_pairs) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | coprime_pairs | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [몫 구간 분할](#quotient_blocks) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | quotient_end, quotient_sum | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [두자오 체](#dujiao) | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | dujiao | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [오일러 φ 단일값](#totient_single) | [직접](../solutions/boj/11689/manual.ez) | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | totient_single | 11689/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정방행렬 거듭제곱](#matrix_power) | [직접](../solutions/boj/10830/manual.ez) | [ez 모듈](../stdlib/matrix.ez) [예제](../examples/m14/optimal.ez) | matrix_power | 10830/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json)<br>[독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정수론적 변환](#ntt) | [직접](../solutions/boj/1067/manual.ez) | [ez 모듈](../stdlib/poly.ez) [예제](../solutions/boj/11385/library.ez) | ntt(a, p, inverse) · 998244353 또는 1004535809 | 1067/manual.ez [GCC](../benchmarks/results/ps-poly-gcc.json) · [Clang](../benchmarks/results/ps-poly-clang.json)<br>11385/library.ez [GCC](../benchmarks/results/ps-poly-gcc.json) · [Clang](../benchmarks/results/ps-poly-clang.json)<br>[독립 대조](../tests/m14/residues.py) | [묶음](M14_LIBRARY.md#measurements) |
| [NTT 다항식 곱](#poly_ntt) | [직접](../solutions/boj/1067/manual.ez) | [ez 모듈](../stdlib/poly.ez) [예제](../solutions/boj/17104/library.ez) | square_mod, convolve_mod · 두 배열을 제자리에서 갱신 | 1067/manual.ez [GCC](../benchmarks/results/ps-poly-gcc.json) · [Clang](../benchmarks/results/ps-poly-clang.json)<br>17104/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[독립 대조](../tests/m14/residues.py) | [묶음](M14_LIBRARY.md#measurements) |
| [세 법을 이용한 임의 법 곱](#poly_garner) | — | [ez 모듈](../stdlib/residues.ez) [예제](../examples/m14/residues.ez) | convolve_any | [독립 대조](../tests/m14/residues.py) | [묶음](M14_LIBRARY.md#measurements) |
| [복소 FFT](#fft) | — | [ez 모듈](../stdlib/spectrum.ez) [예제](../examples/m14/spectrum.ez) | fft_complex | [독립 대조](../tests/m14/spectrum.py) | [묶음](M14_LIBRARY.md#measurements) |
| [FFT 정수 다항식 곱](#poly_fft) | — | [ez 모듈](../stdlib/spectrum.ez) [예제](../examples/m14/spectrum.ez) | fft_product | [독립 대조](../tests/m14/spectrum.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정수 점·벡터·내적·외적·CCW](#point_int) | [직접](../solutions/boj/11758/manual.ez) | [ez 모듈](../stdlib/geometry.ez) [예제](../examples/m14/polygon.ez) | dot, cross, ccw | 11758/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[모듈 회귀 검사](../tests/test_string_geometry.py)<br>[독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정수 선분 교차](#segment_int) | [직접](../solutions/boj/17387/manual.ez) | [ez 모듈](../stdlib/geometry.ez) [예제](../examples/m14/polygon.ez) | on_segment, segments_intersect | 17387/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[모듈 회귀 검사](../tests/test_string_geometry.py)<br>[독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [직선 교점의 유리 매개변수](#line_int) | [직접](../solutions/boj/20149/manual.ez) | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | line_parameter | 20149/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>[독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정수 극각 정렬](#angle_int) | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | polar_order | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정수 볼록 껍질](#hull_int) | [직접](../solutions/boj/1708/manual.ez) | [ez 모듈](../stdlib/geometry.ez) [예제](../solutions/boj/1708/library.ez) | convex_hull(x, y, out) | 1708/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>1708/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_string_geometry.py)<br>[독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정수 신발끈 넓이](#area_int) | [직접](../solutions/boj/2166/manual.ez) | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | signed_area2 | 2166/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [픽의 정리](#pick) | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | lattice_boundary, lattice_interior | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정수 다각형 포함](#polygon_int) | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | polygon_location | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [볼록 다각형 포함](#convex_contains) | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | convex_location | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [회전하는 캘리퍼스·지름](#calipers) | [직접](../solutions/boj/10254/manual.ez) | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | diameter2 | 10254/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>[독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) |
| [실수 점·벡터·내적·외적·CCW](#point_real) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | plane_dot, plane_cross, plane_turn | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [실수 선분 교차](#segment_real) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | plane_segments | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [실수 직선 교점](#line_real) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | plane_intersection | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [실수 극각 정렬](#angle_real) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | plane_angles | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [실수 볼록 껍질](#hull_real) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | plane_hull | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [실수 다각형 넓이](#area_real) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | plane_area2 | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [볼록 다각형 자르기](#polygon_cut) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | clip_left | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [반평면 교집합](#half_plane) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | halfplanes | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최소 외접원](#min_circle) | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | enclosing_disk | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) |
| [DSU](#dsu) | [직접](../solutions/boj/1717/manual.ez) | [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) | dsu_reset, dsu_merge, dsu_find, dsu_count | 1717/manual.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json)<br>[M4 세 구조 합계 14,484연산 대조](../tests/test_ps.py)<br>[독립 대조](../tests/m14/ranges.py) | [M4 GCC 수기 C++ 대비 중앙값 0.982배](../benchmarks/results/m4-paired-gcc.json) |
| [롤백 DSU](#rollback_dsu) | [직접](../solutions/boj/16911/library.ez) | [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) | rollback_root, rollback_merge, rollback_to | 16911/library.ez [GCC](../benchmarks/results/ps-diamond_a-gcc.json) · [Clang](../benchmarks/results/ps-diamond_a-clang.json)<br>[독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) |
| [희소 테이블](#sparse_table) | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | sparse_size, sparse_build, sparse_min | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) |
| [Fenwick Tree](#fenwick) | [직접](../solutions/boj/16975/manual.ez) | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | frequency_add, frequency_prefix, frequency_sum | 16975/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json)<br>16975/library.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json)<br>[M4 세 구조 합계 14,484연산 대조](../tests/test_ps.py)<br>[독립 대조](../tests/m14/ranges.py) | [M4 GCC 수기 C++ 대비 중앙값 1.051배](../benchmarks/results/m4-paired-gcc.json) |
| [Fenwick 누적 순위 탐색](#fenwick_kth) | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | frequency_select | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) |
| [오프라인 2D Fenwick](#fenwick_2d) | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | fw_prepare, fw_point, fw_rect | [독립 대조](../tests/m14/data.py)<br>[11658](../solutions/extra/11658/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [반복형 세그먼트 트리](#segment_tree) | [직접](../solutions/boj/2042/manual.ez) | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | sum_build, sum_set, sum_query · 덧셈 | 2042/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json)<br>2042/library.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json)<br>[M4 세 구조 합계 14,484연산 대조](../tests/test_ps.py)<br>[독립 대조](../tests/m14/ranges.py) | [M4 GCC 수기 C++ 대비 중앙값 1.000배](../benchmarks/results/m4-paired-gcc.json) |
| [지연 전파 세그먼트 트리](#lazy_segment_tree) | [직접](../solutions/boj/10999/manual.ez) | [ez 모듈](../stdlib/ds.ez) [예제](../solutions/boj/10999/library.ez) | lazy_init, lazy_update, lazy_query · 덧셈과 합 mod 2⁶⁴에 lazy_build_wrap, lazy_add_wrap, lazy_sum_wrap | 10999/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json)<br>10999/library.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json)<br>[독립 대조](../tests/m14/ranges.py) | [10999 GCC 4종 비교](../benchmarks/results/ps-interval-bench-gcc.json) |
| [머지 소트 트리](#merge_sort_tree) | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | merge_index_size, merge_index_build, merge_count_less | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) |
| [Segment Tree Beats](#segment_beats) | [직접](../solutions/boj/17474/manual.ez) | [ez 모듈](../stdlib/advanced.ez) [예제](../examples/m14/advanced.ez) | clamp_storage, clamp_init, clamp_chmin, clamp_chmax, clamp_add, clamp_sum, clamp_min, clamp_max | 17474/manual.ez [GCC](../benchmarks/results/ps-diamond_c-gcc.json) · [Clang](../benchmarks/results/ps-diamond_c-clang.json)<br>[독립 대조](../tests/m14/advanced.py)<br>[17474](../solutions/extra/17474/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [영속 세그먼트 트리](#persistent_segment_tree) | [직접](../solutions/boj/13517/manual.ez) | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | version_add, version_sum, version_kth | 13517/manual.ez [GCC](../benchmarks/results/ps-diamond_a-gcc.json) · [Clang](../benchmarks/results/ps-diamond_a-clang.json)<br>[독립 대조](../tests/m14/data.py)<br>[16978](../solutions/extra/16978/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [리차오 트리](#li_chao) | — | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | lichao_space, lichao_add, lichao_min | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) |
| [스플레이 트리·순서 통계](#splay) | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | splay_rank, splay_lower, splay_split, splay_join, splay_insert, splay_remove | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) |
| [암시적 트립](#treap) | — | [ez 모듈](../stdlib/advanced.ez) [예제](../examples/m14/advanced.ez) | seq_storage, seq_init, seq_size, seq_split, seq_merge, seq_insert, seq_erase, seq_add, seq_reverse, seq_sum | [독립 대조](../tests/m14/advanced.py) | [묶음](M14_LIBRARY.md#measurements) |
| [링크 컷 트리](#link_cut) | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | forest_link, forest_cut, forest_sum, forest_set | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) |
| [이진 XOR 트라이](#xor_trie) | [직접](../solutions/boj/16903/manual.ez) | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | xor_add, xor_best, xor_change, xor_below, xor_extreme | 16903/manual.ez [GCC](../benchmarks/results/ps-platinum_c-gcc.json) · [Clang](../benchmarks/results/ps-platinum_c-clang.json)<br>[독립 대조](../tests/m14/data.py)<br>[13504](../solutions/extra/13504/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [모 알고리즘](#mo) | [직접](../solutions/boj/13548/library.ez) | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | mo_distinct | 13548/library.ez [GCC](../benchmarks/results/ps-platinum_c-gcc.json) · [Clang](../benchmarks/results/ps-platinum_c-clang.json)<br>[독립 대조](../tests/m14/data.py)<br>[13547](../solutions/extra/13547/library.ez) [GCC](../benchmarks/results/m14-applications-gcc.json) · [Clang](../benchmarks/results/m14-applications-clang.json) | [묶음](M14_LIBRARY.md#measurements) |
| [제곱근 분할](#sqrt_decomposition) | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | blocks_build, blocks_sum, blocks_set | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) |
| [오프라인 동적 연결성](#offline_connectivity) | [직접](../solutions/boj/16911/library.ez) | [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) | offline_connected | 16911/library.ez [GCC](../benchmarks/results/ps-diamond_a-gcc.json) · [Clang](../benchmarks/results/ps-diamond_a-clang.json)<br>[독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) |
| [CDQ 3차원 지배 개수](#cdq) | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | cdq_count | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) |
| [압축 인접 배열 CSR](#csr) | [직접](../solutions/boj/2188/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | csr_build | 2188/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [너비 우선 탐색](#bfs) | [직접](../solutions/boj/2178/manual.ez) | [ez 모듈](../stdlib/graph.ez) [예제](../examples/m14/graph.ez) | bfs(g, start, dist) · 도달 불가 −1 | 2178/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[모듈 회귀 검사](../tests/test_graph_library.py)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [0-1 BFS](#bfs01) | — | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | bfs01 | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [다익스트라](#dijkstra) | [직접](../solutions/boj/1753/manual.ez) | [ez 모듈](../stdlib/graph.ez) [예제](../solutions/boj/1753/library.ez) | dijkstra(g, start, dist) | 1753/manual.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json)<br>1753/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_graph_library.py)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [벨만–포드](#bellman_ford) | [직접](../solutions/boj/11657/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | bellman_ford | 11657/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [플로이드–워셜](#floyd_warshall) | [직접](../solutions/boj/11404/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | floyd_warshall | 11404/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [칸 위상 정렬](#topological_sort) | [직접](../solutions/boj/2252/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | topological_sort | 2252/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [크루스칼](#kruskal) | [직접](../solutions/boj/1197/library.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | kruskal_forest | 1197/library.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [프림](#prim) | — | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | prim_forest | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [타잔 강연결 성분](#scc) | [직접](../examples/manual/tarjan.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | strong_components | [2150 형식 · GCC 및 Clang 각 67건](../tests/boj/platinum_a.py)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [2-SAT](#two_sat) | [직접](../solutions/boj/11281/manual.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | two_sat | 11281/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [단절점](#articulation) | [직접](../solutions/boj/11266/manual.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | biconnected · cut | 11266/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [단절선](#bridge) | [직접](../solutions/boj/11400/library.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | biconnected · bridge | 11400/library.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>[독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [정점 이중연결 성분](#bcc) | — | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | biconnected · block | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) |
| [이분 그래프 증강 경로 매칭](#bipartite_matching) | [직접](../solutions/boj/2188/manual.ez) | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | bipartite_match | 2188/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>[독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) |
| [쾨니그 정리와 최소 정점 덮개](#konig) | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | minimum_cover | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최대 독립 집합·최소 간선 덮개](#matching_duals) | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | minimum_cover 의 여집합, minimum_edge_cover | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) |
| [DAG 최소 경로 덮개·딜워스 정리](#dag_path_cover) | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | dag_path_cover | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) |
| [홀의 정리](#hall) | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | hall_test | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) |
| [에드몬드–카프 최대 유량](#edmonds_karp) | [직접](../solutions/boj/6086/manual.ez) | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | edmonds_karp | 6086/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json)<br>[독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) |
| [디닉 최대 유량](#dinic) | [직접](../solutions/boj/17412/manual.ez) | [ez 모듈](../stdlib/flow.ez) [예제](../solutions/boj/17412/library.ez) | flow_init, flow_add, maxflow · 반복형 디닉 | 17412/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>17412/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_graph_library.py)<br>[독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최소 컷 복원](#minimum_cut) | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | minimum_cut | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최소 비용 최대 유량](#mcmf) | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | mincost_maxflow | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) |
| [이진 선택 비용의 컷 모델링](#cut_model) | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | binary_cut | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최대 가중 폐포](#max_closure) | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | maximum_closure | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) |
| [하한 유량·순환·최소 및 최대 유량](#lower_flow) | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | bounded_flow | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) |
| [루트 트리 BFS와 부모·깊이·부분 크기](#tree_bfs) | [직접](../solutions/boj/15681/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | tree_bfs | 15681/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [트리 DFS 전위 순회](#tree_dfs) | [직접](../solutions/boj/11725/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | tree_dfs | 11725/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [트리 DP](#tree_dp) | [직접](../solutions/boj/1949/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | distance_sums · 거리 합 재지정 | 1949/manual.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json)<br>[독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [작은 집합부터 합치기·일괄 오프셋](#small_to_large) | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | group_storage, group_init, group_add, group_count, group_value, small_to_large_merge | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [이진 리프팅·최소 공통 조상](#lca) | [직접](../solutions/boj/11438/manual.ez) | [ez 모듈](../stdlib/tree.ez) [예제](../solutions/boj/11438/library.ez) | lca_build, kth_ancestor, lca, tree_distance | 11438/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>11438/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_graph_library.py)<br>[독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [오일러 순회로 부분 트리 평탄화](#euler_tree) | [직접](../solutions/boj/17429/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | tree_dfs · enter, leave | 17429/manual.ez [GCC](../benchmarks/results/ps-diamond_a-gcc.json) · [Clang](../benchmarks/results/ps-diamond_a-clang.json)<br>[독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [무거운 경로 분할 HLD](#hld) | [직접](../solutions/boj/13510/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | heavy_light, chain_lca | 13510/manual.ez [GCC](../benchmarks/results/ps-platinum_a-gcc.json) · [Clang](../benchmarks/results/ps-platinum_a-clang.json)<br>[독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [센트로이드 분할](#centroid) | [직접](../solutions/boj/13514/manual.ez) | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | centroid_decompose | 13514/manual.ez [GCC](../benchmarks/results/ps-diamond_a-gcc.json) · [Clang](../benchmarks/results/ps-diamond_a-clang.json)<br>[독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [트리 중심](#tree_center) | — | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | tree_centers | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [AHU 트리 동형](#tree_isomorphism) | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | tree_isomorphic | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [케일리 공식과 프뤼퍼 수열](#prufer) | — | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | prufer_encode, prufer_decode | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) |
| [포리스트의 연결과 지정 루트 세기](#forest_counts) | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | forest_completions, rooted_forests | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [키르히호프 행렬 트리 정리](#matrix_tree) | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | matrix_tree | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) |
| [분할 정복 DP 최적화](#divide_dp) | — | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | partition_squares · 구간 합 제곱 | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) |
| [비트마스크 DP·부분마스크 순회](#bitmask_dp) | [직접](../solutions/boj/2098/manual.ez) | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | tour_cost · 완전 방향 그래프 순회 | 2098/manual.ez [GCC](../benchmarks/results/ps-gold_a-gcc.json) · [Clang](../benchmarks/results/ps-gold_a-clang.json)<br>[독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) |
| [엄격 증가 LIS 길이](#lis) | [직접](../solutions/boj/14003/manual.ez) | [ez 모듈](../stdlib/dp.ez) [예제](../solutions/boj/12015/library.ez) | lis_length(a) · 별도 점화식 전략 using tails | 14003/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>12015/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/sequence.py) | [M8 GCC tails 전략 n=4,096 참조 85.03 → 4.12ms](../benchmarks/results/m8-gcc.json) |
| [LIS 수열 복원](#lis_restore) | [직접](../solutions/boj/14003/manual.ez) | [ez 모듈](../stdlib/dp.ez) [예제](../examples/m14/sequence.ez) | lis_restore(a, path) · 원본 인덱스 반환 | 14003/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최장 공통 부분 수열과 복원](#lcs) | [직접](../solutions/boj/9252/manual.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | lcs_restore | 9252/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json)<br>9251/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [볼록 껍질 트릭](#cht) | [직접](../solutions/boj/13263/manual.ez) | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | hull_space, hull_add, hull_min | 13263/manual.ez [GCC](../benchmarks/results/ps-platinum_c-gcc.json) · [Clang](../benchmarks/results/ps-platinum_c-clang.json)<br>[독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) |
| [크누스 최적화](#knuth) | [직접](../solutions/boj/11066/manual.ez) | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | adjacent_merge_cost · 인접 병합 | 11066/manual.ez [GCC](../benchmarks/results/ps-gold_c-gcc.json) · [Clang](../benchmarks/results/ps-gold_c-clang.json)<br>[독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) |
| [부분집합 합 SOS DP와 역변환](#sos) | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | subset_sums | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) |
| [스프라그–그런디](#grundy) | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | grundy_values | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) |
| [님·미제르 님·한 번에 최대 k개](#nim) | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | nim_win, misere_nim_win, bounded_nim_win | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최대 k더미 동시 변경·계단 님](#nim_variants) | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | moore_nim_win, stair_nim_win | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) |
| [문자 트라이](#trie) | [직접](../solutions/boj/5052/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../examples/m14/strings.ez) | trie_size, trie_node, trie_count, trie_insert · 소문자 ASCII | 5052/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json)<br>[모듈 회귀 검사](../tests/test_string_geometry.py)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [접두 함수·실패 함수](#prefix_function) | [직접](../solutions/boj/1305/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../examples/m14/strings.ez) | prefix_function(pattern, pi) | 1305/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>[모듈 회귀 검사](../tests/test_string_geometry.py)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [KMP](#kmp) | [직접](../solutions/boj/1786/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../solutions/boj/1786/library.ez) | kmp(text, pattern, starts) | 1786/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>1786/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_string_geometry.py)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [비교 규칙을 바꾼 KMP](#kmp_variant) | — | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | shifted_kmp · 상수 이동 | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [아호–코라식](#aho_corasick) | [직접](../solutions/boj/9250/manual.ez) | [ez 모듈](../stdlib/automata.ez) [예제](../examples/m14/strings.ez) | aho_init, aho_insert, aho_build, aho_matches | 9250/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [두 법 문자열 롤링 해시](#rolling_hash) | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | substring_size, substring_build, substring_pair | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) |
| [Z 함수](#z_function) | — | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | z_function | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [매내처](#manacher) | [직접](../solutions/boj/13275/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../solutions/boj/13275/library.ez) | manacher(text, radius) | 13275/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>13275/library.ez [GCC](../benchmarks/results/ps-all-gcc.json) · [Clang](../benchmarks/results/ps-all-clang.json)<br>[모듈 회귀 검사](../tests/test_string_geometry.py)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [접미사 배열](#suffix_array) | [직접](../solutions/boj/9248/manual.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | suffix_array | 9248/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [카사이 LCP 배열](#kasai) | [직접](../solutions/boj/9248/manual.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | kasai | 9248/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [서로 다른 부분 문자열 수](#distinct_substrings) | [직접](../solutions/boj/11478/library.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | distinct_substrings | 11478/library.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [접미사 오토마톤](#suffix_automaton) | — | [ez 모듈](../stdlib/automata.ez) [예제](../examples/m14/strings.ez) | sam_size, sam_build, sam_count, sam_distinct | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) |
| [스택](#stack) | [직접](../solutions/boj/10828/manual.ez) | — | — | 10828/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) | — |
| [큐](#queue) | [직접](../solutions/boj/10845/manual.ez) | [ez 모듈](../stdlib/collections.ez) | queue_size, queue_push, queue_front, queue_pop, queue_count · 고정 용량 순환 큐 | 10845/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[모듈 회귀 검사](../tests/test_graph_library.py) | — |
| [덱](#deque) | [직접](../solutions/boj/10866/manual.ez) | — | — | 10866/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) | — |
| [이진 힙](#binary_heap) | [직접](../solutions/boj/1927/manual.ez) | [일부 ez 모듈](../stdlib/collections.ez) | heap_size, heap_push, heap_top, heap_priority, heap_pop · 정수 쌍 최소 힙, 삽입식 구축 | 1927/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[모듈 회귀 검사](../tests/test_graph_library.py) | — |
| [우선순위 큐](#priority_queue) | [직접](../solutions/boj/11279/manual.ez) | [일부 ez 모듈](../stdlib/collections.ez) | heap_size, heap_push, heap_top, heap_priority, heap_pop · 정수 쌍 최소 힙, 삽입식 구축 | 11279/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[모듈 회귀 검사](../tests/test_graph_library.py) | — |
| [비교 정렬](#sort) | [직접](../solutions/boj/1517/manual.ez) | [ez 모듈](../stdlib/algorithm.ez) [예제](../solutions/boj/1920/library.ez) | sort(a) | 1517/manual.ez [GCC](../benchmarks/results/ps-platinum_b-gcc.json) · [Clang](../benchmarks/results/ps-platinum_b-clang.json)<br>1920/library.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[두 프로필 AOT와 IR의 고정 기대값 대조](../tests/test_practice.py)<br>[독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) |
| [첫 이상 위치](#lower_bound) | [직접](../solutions/boj/11053/manual.ez) | [ez 모듈](../stdlib/algorithm.ez) [예제](../solutions/boj/1920/library.ez) | lower_bound(a, x) | 11053/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>1920/library.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[두 프로필 AOT와 IR의 고정 기대값 대조](../tests/test_practice.py)<br>[독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) |
| [첫 초과 위치](#upper_bound) | — | [ez 모듈](../stdlib/algorithm.ez) [예제](../solutions/boj/10816/library.ez) | upper_bound(a, x) | 10816/library.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) |
| [접두 합](#prefix_sum) | [직접](../solutions/boj/11659/manual.ez) | — | — | 11659/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) | — |
| [깊이 우선 탐색](#dfs) | [직접](../solutions/boj/1260/manual.ez) | — | — | 1260/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) | — |
| [최대공약수](#gcd) | — | [내장](../compiler/runtime.hpp) [예제](../examples/gcd.ez) | gcd(a,b) | [Python math.gcd 대조](../tests/test_compiler.py) | — |
| [팩토리얼](#factorial) | [직접](../examples/recursion.ez) | [일부 ez 모듈](../stdlib/math.ez) | factorial_mod(n, m) · 나머지 반환 | [모듈 회귀 검사](../tests/test_dp_math.py) | — |
| [행렬과 행렬 곱](#matrix) | [직접](../solutions/boj/10830/manual.ez) | [ez 모듈](../stdlib/matrix.ez) [예제](../examples/m14/optimal.ez) | matrix_product | 10830/manual.ez [GCC](../benchmarks/results/ps-gold_b-gcc.json) · [Clang](../benchmarks/results/ps-gold_b-clang.json)<br>[독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) |
| [Fenwick 두 개를 이용한 구간 갱신](#fenwick_pair) | [직접](../solutions/boj/10999/fenwick.ez) | — | — | 10999/fenwick.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) | [10999 GCC 4종 비교](../benchmarks/results/ps-interval-bench-gcc.json) |
| [구간 반전과 켜진 수](#lazy_flip) | [직접](../solutions/boj/1395/manual.ez) | — | — | 1395/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) | — |
| [구간 XOR과 XOR 집계](#lazy_xor) | [직접](../solutions/boj/12844/manual.ez) | — | — | 12844/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) | — |
| [모듈러 아핀 갱신과 합](#lazy_affine) | [직접](../solutions/boj/13925/manual.ez) | — | — | 13925/manual.ez [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) | — |
| [0/1 배낭](#knapsack) | [직접](../solutions/boj/12865/manual.ez) | [ez 모듈](../stdlib/dp.ez) [예제](../solutions/boj/12865/library.ez) | knapsack01(weight, value, capacity) | 12865/manual.ez [GCC](../benchmarks/results/ps-loop-gcc.json) · [Clang](../benchmarks/results/ps-loop-clang.json)<br>12865/library.ez [GCC](../benchmarks/results/ps-loop-gcc.json) · [Clang](../benchmarks/results/ps-loop-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) |
| [최대 연속 부분 합](#kadane) | [직접](../solutions/boj/1912/manual.ez) | [ez 모듈](../stdlib/dp.ez) [예제](../examples/m14/sequence.ez) | kadane(a) | 1912/manual.ez [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json)<br>[모듈 회귀 검사](../tests/test_dp_math.py)<br>[독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) |
| [행 단위 메모리 절약](#rolling) | — | [DP 전략](../compiler/dp.hpp) [예제](../examples/m8/rows.ez) | 직전 행만 필요한 표에 using rolling | [M8 81개 표 크기](../tests/test_dp_strategies.py) | [M8 GCC n=2,048에서 참조 56.80 → 45.98ms](../benchmarks/results/m8-gcc.json) |
| [순서 뒤집기](#reverse) | [직접](../solutions/boj/10811/manual.ez) | [ez 모듈](../stdlib/algorithm.ez) [예제](../examples/m14/sequence.ez) | reverse(a) | 10811/manual.ez [GCC](../benchmarks/results/ps-bronze-gcc.json) · [Clang](../benchmarks/results/ps-bronze-clang.json)<br>[독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) |
| [64비트 정수 비트 연산](#bit_ops) | — | [내장](../compiler/runtime.hpp) | bit_and/or/xor/not, shl, shr, popcount, bit_width, countl_zero, countr_zero, lowbit | [두 프로필 AOT와 IR의 고정 기대값 대조](../tests/test_practice.py) | — |

## 항목별 계약

각 행의 입력·출력과 경계가 기본 시험 조건이다. 위 근거 표에 없는 기능은 예제·API·검사·벤치마크를 등록하지 않았다. ‘별도’는 원문 밖에서 추가한 항목이다.

<a id="ez-collections"></a>

### ez.collections

<a id="stack"></a>

#### 스택 · 별도

마지막으로 넣은 값을 먼저 꺼낸다. 빈 스택과 고정 용량 초과를 검사한다.

- 상태 PARTIAL
직접 구현 범위 · 스택 명령을 받아 배열 끝의 원소를 읽거나 뺀다. 명령 수만큼 칸을 확보한다.

- 시간 연산 1 · 공간 n
- 선행 없음 · 필요 기능 배열, 인덱스
- BOJ [10828](https://www.acmicpc.net/problem/10828) · 직접 구현 [직접](../solutions/boj/10828/manual.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) · 측정 —

<a id="queue"></a>

#### 큐 · 별도

맨 뒤에 넣고 맨 앞에서 꺼낸다. 순환 버퍼에서 비어 있음과 가득 참을 구분한다.

- 상태 IMPLEMENTED
직접 구현 범위 · 명령 수만큼 칸을 잡고 읽기·쓰기 위치를 앞으로만 옮긴다. 빈 큐는 −1을 출력한다.

- 시간 연산 1 · 공간 n
- 선행 없음 · 필요 기능 배열, 인덱스
- BOJ [10845](https://www.acmicpc.net/problem/10845) · 직접 구현 [직접](../solutions/boj/10845/manual.ez) · 제공 기능 [ez 모듈](../stdlib/collections.ez) · 검사 [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) · 측정 —

<a id="deque"></a>

#### 덱 · 별도

순환 배열의 양쪽 끝으로 넣고 꺼낸다. 인덱스가 음수로 돌아갈 때 나머지 부호에 주의한다.

- 상태 PARTIAL
- 시간 연산 1 · 공간 n
- 선행 없음 · 필요 기능 배열, 인덱스
- BOJ [10866](https://www.acmicpc.net/problem/10866) · 직접 구현 [직접](../solutions/boj/10866/manual.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) · 측정 —

<a id="binary_heap"></a>

#### 이진 힙 · 별도

부모와 자식의 대소 관계가 어긋난 경로만 고쳐 루트에 최우선 값을 둔다. 자식이 하나뿐인 노드, 같은 값과 빈 힙을 검사한다.

- 상태 PARTIAL
직접 구현 범위 · 양수를 삽입하고 0이 들어오면 최솟값을 꺼낸다. 마지막 원소로 빈 루트를 채워 아래로 내린다.

- 시간 구축 n, 삽입·삭제 log n · 공간 n
- 선행 없음 · 필요 기능 배열, 인덱스
- BOJ [1927](https://www.acmicpc.net/problem/1927) · 직접 구현 [직접](../solutions/boj/1927/manual.ez) · 제공 기능 [일부 ez 모듈](../stdlib/collections.ez) · 검사 [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) · 측정 —

<a id="priority_queue"></a>

#### 우선순위 큐 · 별도

비교 기준에 따라 가장 우선하는 항목을 읽거나 뺀다. 최소·최대 방향 및 동률 처리, 빈 큐를 명시한다.

- 상태 PARTIAL
직접 구현 범위 · 가장 큰 수를 먼저 반환한다. 비교 함수로 우선순위를 정하고 빈 큐에서 꺼내면 0을 출력한다.

- 시간 삽입·삭제 log n, 조회 1 · 공간 n
- 선행 [이진 힙](#binary_heap) · 필요 기능 배열, 비교
- BOJ [11279](https://www.acmicpc.net/problem/11279) · 직접 구현 [직접](../solutions/boj/11279/manual.ez) · 제공 기능 [일부 ez 모듈](../stdlib/collections.ez) · 검사 [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) · 측정 —

<a id="ez-algorithm"></a>

### ez.algorithm

<a id="sort"></a>

#### 비교 정렬 · 별도

같은 비교 규칙으로 원소를 순서대로 재배치한다. 불안정 정렬에서 같은 키의 순서를 가정하지 않는다.

- 상태 TESTED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
직접 구현 범위 · 반복형 안정 병합 정렬을 이용해 역전 수를 센다. 보조 배열은 O(n) 공간을 쓴다.

- 시간 n log n · 공간 ez 힙 정렬 1
- 선행 [이진 힙](#binary_heap) · 필요 기능 배열, 비교
- BOJ [2750](https://www.acmicpc.net/problem/2750) [1920](https://www.acmicpc.net/problem/1920) [1517](https://www.acmicpc.net/problem/1517) · 직접 구현 [직접](../solutions/boj/1517/manual.ez) · 제공 기능 [ez 모듈](../stdlib/algorithm.ez) [예제](../solutions/boj/1920/library.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="lower_bound"></a>

#### 첫 이상 위치 · 별도

키보다 작지 않은 첫 원소의 경계를 찾는다. 같은 비교 규칙으로 정렬된 구간에서만 쓴다.

- 상태 TESTED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
직접 구현 범위 · 정렬된 LIS 끝값 중 현재 값 이상인 첫 위치를 찾는다. 해당 원소가 없으면 사용한 길이가 반환 위치다.

- 시간 log n · 공간 1
- 선행 [파라메트릭 서치](#parametric_search) · 필요 기능 배열, 비교
- BOJ [1920](https://www.acmicpc.net/problem/1920) [11053](https://www.acmicpc.net/problem/11053) · 직접 구현 [직접](../solutions/boj/11053/manual.ez) · 제공 기능 [ez 모듈](../stdlib/algorithm.ez) [예제](../solutions/boj/1920/library.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="upper_bound"></a>

#### 첫 초과 위치 · 별도

키보다 큰 첫 원소의 경계를 찾는다. 첫 이상과의 차가 같은 값 개수다. 끝 경계는 점이 아니다.

- 상태 TESTED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
- 시간 log n · 공간 1
- 선행 [파라메트릭 서치](#parametric_search) · 필요 기능 배열, 비교
- BOJ [10816](https://www.acmicpc.net/problem/10816) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/algorithm.ez) [예제](../solutions/boj/10816/library.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="prefix_sum"></a>

#### 접두 합 · 별도

양 끝의 누적값 차로 정적 구간 합을 얻는다. 접두 합과 차가 모두 표현 가능해야 한다. 빈 접두사는 0이다.

- 상태 PARTIAL
- 시간 구축 n, 질의 1 · 공간 n
- 선행 없음 · 필요 기능 배열, 비교
- BOJ [11659](https://www.acmicpc.net/problem/11659) · 직접 구현 [직접](../solutions/boj/11659/manual.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) · 측정 —

<a id="reverse"></a>

#### 순서 뒤집기 · 별도

양 끝의 원소를 교환하며 안으로 좁힌다. 빈 배열·홀수 길이·음수 하한에서도 범위를 벗어나면 안 된다.

- 상태 TESTED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
직접 구현 범위 · 닫힌 구간의 양 끝 원소를 교환하며 뒤집는다. 길이가 1이면 교환하지 않는다.

- 시간 n · 공간 1
- 선행 없음 · 필요 기능 배열, 가변인자
- BOJ [10811](https://www.acmicpc.net/problem/10811) · 직접 구현 [직접](../solutions/boj/10811/manual.ez) · 제공 기능 [ez 모듈](../stdlib/algorithm.ez) [예제](../examples/m14/sequence.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-math"></a>

### ez.math

<a id="mod_normalize"></a>

#### 나머지 정규화 · 1.0 · 1

부호 있는 나머지가 음수일 때만 양의 법을 더한다. 법은 양수다. 무조건 더하면 큰 양수에서 넘칠 수 있다.

- 상태 VERIFIED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 1 · 공간 1
- 선행 없음 · 필요 기능 정수, 넓은곱
- BOJ [10430](https://www.acmicpc.net/problem/10430) [2086 추가 풀이](../solutions/extra/2086/library.ez) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/math.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="mod_pow"></a>

#### 모듈러 거듭제곱 · 1.1 · 1

양의 법에 대해 지수의 비트별 제곱을 누적한다. e는 음이 아닌 지수다. 법 1과 지수 0을 동시에 시험한다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
직접 구현 범위 · 양의 밑·지수·법을 받는 문제의 범위에서 각 곱을 64비트로 계산한다.

- 시간 log(e+1) · 공간 1
- 선행 [나머지 정규화](#mod_normalize) · 필요 기능 정수, 넓은곱
- BOJ [1629](https://www.acmicpc.net/problem/1629) · 직접 구현 [직접](../solutions/boj/1629/manual.ez) · 제공 기능 [ez 모듈](../stdlib/math.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="miller_rabin"></a>

#### 밀러–라빈 소수 판정 · 1.5 · 2

문헌 항목 지원 범위 밖

- 상태 NOT_STARTED
- 시간 목록만 · 공간 목록만
- 선행 없음 · 필요 기능 목록만
- BOJ 미정 · 직접 구현 — · 제공 기능 — · 검사 — · 측정 —

<a id="pollard_rho"></a>

#### 폴라드 로 · 1.5.1 · 2

문헌 항목 지원 범위 밖

- 상태 NOT_STARTED
- 시간 목록만 · 공간 목록만
- 선행 없음 · 필요 기능 목록만
- BOJ 미정 · 직접 구현 — · 제공 기능 — · 검사 — · 측정 —

<a id="gcd"></a>

#### 최대공약수 · 별도

나머지로 큰 인수를 줄여 두 값의 최대공약수를 얻는다. ez는 둘 다 0이면 0, int 최솟값을 인수로 쓰면 오류다.

- 상태 PARTIAL
- 시간 log U · 공간 1
- 선행 없음 · 필요 기능 정수
- BOJ [2609](https://www.acmicpc.net/problem/2609) · 직접 구현 — · 제공 기능 [내장](../compiler/runtime.hpp) [예제](../examples/gcd.ez) · 검사 [검사](../tests/test_compiler.py) · 측정 —

<a id="factorial"></a>

#### 팩토리얼 · 별도

n부터 1까지 곱한다. 0! = 1이며 예제의 i64 범위는 n≤20이다.

- 상태 PARTIAL
- 시간 n · 공간 재귀 n
- 선행 없음 · 필요 기능 재귀, 정수
- BOJ [10872](https://www.acmicpc.net/problem/10872) · 직접 구현 [직접](../examples/recursion.ez) · 제공 기능 [일부 ez 모듈](../stdlib/math.ez) · 검사 [검사](../tests/test_dp_math.py) · 측정 —

<a id="ez-poly"></a>

### ez.poly

<a id="ntt"></a>

#### 정수론적 변환 · 1.7 · 2–3

유한체의 단위근으로 계수와 표본을 상호 변환한다. 2의 거듭제곱 n이 p−1을 나눠야 한다. 역변환 정규화를 검사한다.

- 상태 TESTED
- 대조 예제 [residues](../examples/m14/residues.ez) · [독립 정답기](../tests/m14/residues.py)
직접 구현 범위 · 길이를 두 배 이상으로 채워 998244353 법에서 변환한다. 역순 수열과의 합성곱으로 원형 상관의 최댓값을 구한다.

- 시간 n log n · 공간 제자리 1
- 선행 [소수 법 원소와 사칙연산](#mod_field) · 필요 기능 배열, 모듈러정수
- BOJ [11385](https://www.acmicpc.net/problem/11385) [1067](https://www.acmicpc.net/problem/1067) · 직접 구현 [직접](../solutions/boj/1067/manual.ez) · 제공 기능 [ez 모듈](../stdlib/poly.ez) [예제](../solutions/boj/11385/library.ez) · 검사 [독립 대조](../tests/m14/residues.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="poly_ntt"></a>

#### NTT 다항식 곱 · 1.7.1 · 3

필요한 차수까지 0을 채워 점별 곱을 역변환한다. L은 출력 길이 이상의 변환 길이다. 빈 다항식을 먼저 처리한다.

- 상태 VERIFIED
- 대조 예제 [residues](../examples/m14/residues.ez) · [독립 정답기](../tests/m14/residues.py)
- 시간 L log L · 공간 L
- 선행 [정수론적 변환](#ntt) · 필요 기능 배열, 모듈러정수
- BOJ [11385](https://www.acmicpc.net/problem/11385) [1067](https://www.acmicpc.net/problem/1067) [10531](https://www.acmicpc.net/problem/10531) [17104](https://www.acmicpc.net/problem/17104) · 직접 구현 [직접](../solutions/boj/1067/manual.ez) · 제공 기능 [ez 모듈](../stdlib/poly.ez) [예제](../solutions/boj/17104/library.ez) · 검사 [독립 대조](../tests/m14/residues.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-geometry"></a>

### ez.geometry

<a id="point_int"></a>

#### 정수 점·벡터·내적·외적·CCW · 2A.1 · 3

좌표차, 제곱거리와 부호 있는 넓이로 방향을 판정한다. 빼기 전에 폭을 넓힌다. 모든 i64 좌표차의 곱이 i128에 들어가지는 않는다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
직접 구현 범위 · 세 점의 좌표 차와 외적으로 CCW 부호를 구한다. 내적은 표준 모듈에서 별도로 검사한다.

- 시간 1 · 공간 1
- 선행 없음 · 필요 기능 점, 넓은곱
- BOJ [11758](https://www.acmicpc.net/problem/11758) · 직접 구현 [직접](../solutions/boj/11758/manual.ez) · 제공 기능 [ez 모듈](../stdlib/geometry.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="segment_int"></a>

#### 정수 선분 교차 · 2A.2 · 3

양 끝점의 방향과 경계 상자를 결합해 접촉까지 판정한다. 한 점인 선분, 공선 분리·부분 겹침·끝점 일치를 포함한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 1 · 공간 1
- 선행 [정수 점·벡터·내적·외적·CCW](#point_int) · 필요 기능 점, 넓은곱
- BOJ [17387](https://www.acmicpc.net/problem/17387) · 직접 구현 [직접](../solutions/boj/17387/manual.ez) · 제공 기능 [ez 모듈](../stdlib/geometry.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="hull_int"></a>

#### 정수 볼록 껍질 · 2A.5 · 3–4

정렬한 점을 두 방향으로 훑어 안쪽으로 꺾이는 점을 뺀다. 중복을 제거한다. 빈 집합과 공선 집합의 반환 규칙을 고정한다.

- 상태 VERIFIED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
직접 구현 범위 · 문제 좌표 범위에서 정렬 키를 만들고 양쪽 껍질을 직접 쌓는다. 공선인 중간 점은 빼고 꼭짓점 수를 출력한다.

- 시간 n log n · 공간 n
- 선행 [정수 점·벡터·내적·외적·CCW](#point_int), [비교 정렬](#sort) · 필요 기능 배열, 점, 넓은곱, 정렬
- BOJ [1708](https://www.acmicpc.net/problem/1708) · 직접 구현 [직접](../solutions/boj/1708/manual.ez) · 제공 기능 [ez 모듈](../stdlib/geometry.ez) [예제](../solutions/boj/1708/library.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-ds"></a>

### ez.ds

<a id="lazy_segment_tree"></a>

#### 지연 전파 세그먼트 트리 · 3.4.1 · 6

구간 전체의 갱신을 노드의 합과 대기 값에 반영한다. ez의 덧셈 구현은 태그를 제자리에 두고 겹치는 길이만큼 조회에 반영한다. 합은 길이×증분이다. 일반화하려면 이전 태그 뒤에 새 태그를 적용한다. 빈·음수·중첩 구간을 검사한다.

- 상태 TESTED
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
직접 구현 범위 · 닫힌 구간 덧셈·합을 처리한다. 합과 대기 중인 증분은 64비트 순환 연산을 사용한다.

- 시간 구축 n, 연산 log n · 공간 n
- 선행 [반복형 세그먼트 트리](#segment_tree) · 필요 기능 배열, 가변인자, 재귀
- BOJ [10999](https://www.acmicpc.net/problem/10999) [16975](https://www.acmicpc.net/problem/16975) · 직접 구현 [직접](../solutions/boj/10999/manual.ez) · 제공 기능 [ez 모듈](../stdlib/ds.ez) [예제](../solutions/boj/10999/library.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [측정](../benchmarks/results/ps-interval-bench-gcc.json)

<a id="fenwick_pair"></a>

#### Fenwick 두 개를 이용한 구간 갱신 · 별도

차분과 인덱스 가중 차분의 접두 합 두 개로 구간 덧셈과 구간 합을 처리한다. 한 칸 뒤의 취소 갱신은 배열 밖이면 생략한다. 가중 곱 범위에 주의한다.

- 상태 PARTIAL
직접 구현 범위 · 차분과 가중 차분, 큰 값을 낮은 부분과 높은 부분으로 나누는 처리를 직접 작성한다. 단일 트리 연산은 내장 Fenwick을 사용한다.

- 시간 구축 n, 연산 log n · 공간 n
- 선행 [Fenwick Tree](#fenwick) · 필요 기능 배열, 정수
- BOJ [10999](https://www.acmicpc.net/problem/10999) · 직접 구현 [직접](../solutions/boj/10999/fenwick.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) · 측정 [측정](../benchmarks/results/ps-interval-bench-gcc.json)

<a id="lazy_flip"></a>

#### 구간 반전과 켜진 수 · 별도

뒤집으면 켜진 개수는 길이에서 원래 개수를 뺀 값이다. 같은 구간을 두 번 뒤집는 경우를 검증한다.

- 상태 PARTIAL
- 시간 연산 log n · 공간 n
- 선행 [지연 전파 세그먼트 트리](#lazy_segment_tree) · 필요 기능 배열, 정수
- BOJ [1395](https://www.acmicpc.net/problem/1395) · 직접 구현 [직접](../solutions/boj/1395/manual.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) · 측정 —

<a id="lazy_xor"></a>

#### 구간 XOR과 XOR 집계 · 별도

태그를 XOR로 합성하고 홀수 길이에서만 집계값에 반영한다. 비트 폭과 빈 구간의 항등원을 고정한다.

- 상태 PARTIAL
- 시간 연산 log n · 공간 n
- 선행 [지연 전파 세그먼트 트리](#lazy_segment_tree) · 필요 기능 배열, 비트
- BOJ [12844](https://www.acmicpc.net/problem/12844) · 직접 구현 [직접](../solutions/boj/12844/manual.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) · 측정 —

<a id="lazy_affine"></a>

#### 모듈러 아핀 갱신과 합 · 별도

두 계수로 덧셈·곱셈·대입을 나타내고 이전 함수 뒤에 새 함수를 합성한다. 길이를 반영해야 한다. 대입 뒤 곱셈과 곱셈 뒤 대입을 대조한다.

- 상태 PARTIAL
- 시간 연산 log n · 공간 n
- 선행 [지연 전파 세그먼트 트리](#lazy_segment_tree) · 필요 기능 배열, 넓은곱
- BOJ [13925](https://www.acmicpc.net/problem/13925) · 직접 구현 [직접](../solutions/boj/13925/manual.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-interval-test-gcc.json) · [Clang](../benchmarks/results/ps-interval-test-clang.json) · 측정 —

<a id="ez-graph"></a>

### ez.graph

<a id="bfs"></a>

#### 너비 우선 탐색 · 4.2 · 10

거리 0인 시작점부터 큐로 처음 도달한 정점마다 간선 수를 배정한다. 모든 변의 비용이 같다. 미도달과 시작점 거리를 구분한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 격자에서 한 칸씩 이동한 최단 경로의 칸 수를 출력한다. 시작 칸의 거리는 1이다.

- 시간 n+m · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [큐](#queue) · 필요 기능 배열, 간선ID
- BOJ [24444](https://www.acmicpc.net/problem/24444) [2178](https://www.acmicpc.net/problem/2178) · 직접 구현 [직접](../solutions/boj/2178/manual.ez) · 제공 기능 [ez 모듈](../stdlib/graph.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="dijkstra"></a>

#### 다익스트라 · 4.3 · 10

가장 짧은 잠정 거리를 꺼내 낡은 후보를 버리고 나가는 간선을 완화한다. 음수 가중치를 거부한다. 미도달과 거리 합 오버플로를 분리한다.

- 상태 VERIFIED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 음수 가중치가 없는 유향 그래프에서 인접 리스트와 최소 힙을 직접 관리한다. 미도달 정점은 INF로 출력한다.

- 시간 n+m log(m+1) · 공간 n+m
- 선행 [압축 인접 배열 CSR](#csr), [우선순위 큐](#priority_queue) · 필요 기능 튜플, 배열, 비교
- BOJ [1753](https://www.acmicpc.net/problem/1753) [1916](https://www.acmicpc.net/problem/1916) · 직접 구현 [직접](../solutions/boj/1753/manual.ez) · 제공 기능 [ez 모듈](../stdlib/graph.ez) [예제](../solutions/boj/1753/library.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="dfs"></a>

#### 깊이 우선 탐색 · 별도

가장 최근 정점의 미방문 이웃으로 깊어지며 선행·종료 순서를 얻는다. 재귀와 순서가 같아야 하면 프레임에 다음 간선 위치도 보존한다.

- 상태 PARTIAL
직접 구현 범위 · 인접 행렬에서 방문 순서를 출력한다. 다음 이웃 위치를 보관하고 작은 번호부터 살핀다. 행렬 비용은 O(n²)다.

- 시간 n+m · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [스택](#stack) · 필요 기능 배열, 방문표시
- BOJ [24479](https://www.acmicpc.net/problem/24479) [1260](https://www.acmicpc.net/problem/1260) · 직접 구현 [직접](../solutions/boj/1260/manual.ez) · 제공 기능 — · 검사 [GCC](../benchmarks/results/ps-silver-gcc.json) · [Clang](../benchmarks/results/ps-silver-clang.json) · 측정 —

<a id="ez-flow"></a>

### ez.flow

<a id="dinic"></a>

#### 디닉 최대 유량 · 4.9.1 · 11–12

층별 잔여 그래프에서 간선 포인터를 전진시키며 차단 유량을 만든다. 서로 다른 원천과 싱크를 쓴다. 경로 깊이와 총량 범위에 유의한다.

- 상태 VERIFIED
- 대조 예제 [networks](../examples/m14/networks.ez) · [독립 정답기](../tests/m14/networks.py)
직접 구현 범위 · 정점 1에서 2까지 간선을 공유하지 않는 경로의 최대 개수를 구한다. 단위 용량의 잔여 행렬은 O(n²) 공간을 쓴다.

- 시간 n²m · 공간 n+m
- 선행 [큐](#queue) · 필요 기능 재귀, 배열, 가변인자
- BOJ [6086](https://www.acmicpc.net/problem/6086) [17412](https://www.acmicpc.net/problem/17412) · 직접 구현 [직접](../solutions/boj/17412/manual.ez) · 제공 기능 [ez 모듈](../stdlib/flow.ez) [예제](../solutions/boj/17412/library.ez) · 검사 [독립 대조](../tests/m14/networks.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-tree"></a>

### ez.tree

<a id="lca"></a>

#### 이진 리프팅·최소 공통 조상 · 5.2 · 12

거듭제곱 거리 조상으로 깊이를 맞추고 두 정점을 함께 올려 조상과 간선 거리를 찾는다. 루트를 넘는 요청은 부재다. 가중 거리에는 루트 누적 비용이 추가로 필요하다.

- 상태 VERIFIED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
직접 구현 범위 · 1번 루트의 깊이·조상 표를 구성하고 질의마다 두 정점의 가장 가까운 공통 조상을 출력한다.

- 시간 구축 n log n, 질의 log n · 공간 n log n
- 선행 [루트 트리 BFS와 부모·깊이·부분 크기](#tree_bfs) · 필요 기능 다차원배열, 비트
- BOJ [11438](https://www.acmicpc.net/problem/11438) · 직접 구현 [직접](../solutions/boj/11438/manual.ez) · 제공 기능 [ez 모듈](../stdlib/tree.ez) [예제](../solutions/boj/11438/library.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-dp"></a>

### ez.dp

<a id="lis"></a>

#### 엄격 증가 LIS 길이 · 6.3 · 13

길이별 가장 작은 끝값을 이진 탐색으로 교체하고 최대 길이를 얻는다. 같은 값은 길이를 늘리지 않는다. 비감소 버전은 첫 초과 위치를 쓴다.

- 상태 VERIFIED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
직접 구현 범위 · 같은 값에서 길이를 늘리지 않는 이진 탐색을 작성한다. 길이와 실제 증가 부분 수열 한 개를 출력한다.

- 시간 n log n · 공간 n
- 선행 [첫 이상 위치](#lower_bound) · 필요 기능 배열, 반복
- BOJ [12015](https://www.acmicpc.net/problem/12015) [14003](https://www.acmicpc.net/problem/14003) · 직접 구현 [직접](../solutions/boj/14003/manual.ez) · 제공 기능 [ez 모듈](../stdlib/dp.ez) [예제](../solutions/boj/12015/library.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [측정](../benchmarks/results/m8-gcc.json)

<a id="lis_restore"></a>

#### LIS 수열 복원 · 6.3 · 13

끝값의 위치와 이전 원소 번호를 저장해 최장 부분 수열 하나를 역추적한다. 빈 배열과 같은 값이 반복될 때 인덱스와 값 순서를 확인한다. M8 tails의 길이 출력과 구분한다.

- 상태 TESTED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
- 시간 n log n · 공간 n
- 선행 [엄격 증가 LIS 길이](#lis) · 필요 기능 배열, 반복
- BOJ [14003](https://www.acmicpc.net/problem/14003) · 직접 구현 [직접](../solutions/boj/14003/manual.ez) · 제공 기능 [ez 모듈](../stdlib/dp.ez) [예제](../examples/m14/sequence.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="knapsack"></a>

#### 0/1 배낭 · 별도

물건마다 용량 W에서 거꾸로 내려가며 가능한 최대 가치를 갱신한다. 오름차순으로 덮으면 같은 물건을 다시 쓸 수 있다. 무게 0을 확인한다.

- 상태 VERIFIED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
직접 구현 범위 · 각 물건의 무게와 가치를 읽고 용량을 역순으로 순회해 하나씩만 사용한 최대 가치를 구한다.

- 시간 nW · 공간 W
- 선행 없음 · 필요 기능 배열, 반복
- BOJ [12865](https://www.acmicpc.net/problem/12865) · 직접 구현 [직접](../solutions/boj/12865/manual.ez) · 제공 기능 [ez 모듈](../stdlib/dp.ez) [예제](../solutions/boj/12865/library.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="kadane"></a>

#### 최대 연속 부분 합 · 별도

현재 원소로 새로 시작하거나 직전 구간을 연장한다. 비어 있지 않은 수열이다. 음수만 있을 때 0으로 초기화하지 않는다.

- 상태 TESTED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
- 시간 n · 공간 입력 외 1
- 선행 없음 · 필요 기능 배열, 반복
- BOJ [1912](https://www.acmicpc.net/problem/1912) · 직접 구현 [직접](../solutions/boj/1912/manual.ez) · 제공 기능 [ez 모듈](../stdlib/dp.ez) [예제](../examples/m14/sequence.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="rolling"></a>

#### 행 단위 메모리 절약 · 별도

이전 행과 새 행을 번갈아 저장하여 마지막 행의 값을 얻는다. 과거 행을 관측하면 M8은 전체 표를 유지한다. 초기 행과 폭 1을 확인한다.

- 상태 PARTIAL
- 시간 nm · 공간 m
- 선행 없음 · 필요 기능 다차원배열, 점화식
- BOJ 미정 · 직접 구현 — · 제공 기능 [DP 전략](../compiler/dp.hpp) [예제](../examples/m8/rows.ez) · 검사 [검사](../tests/test_dp_strategies.py) · 측정 [측정](../benchmarks/results/m8-gcc.json)

<a id="ez-string"></a>

### ez.string

<a id="trie"></a>

#### 문자 트라이 · 7.1 · 14

문자별 간선을 따라가며 마지막 노드에서 단어 종료 횟수를 센다. 고정 소문자 알파벳이다. 단순 접두사와 단어를 구별하고 중복 삽입·노드 수를 검사한다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
직접 구현 범위 · 숫자 열을 삽입하며 기존 번호의 접두사인지 양방향으로 검사한다. 앞자리 0을 보존한다.

- 시간 삽입·검색 m · 공간 σN
- 선행 없음 · 필요 기능 문자열, 노드풀
- BOJ [14425](https://www.acmicpc.net/problem/14425) [5052](https://www.acmicpc.net/problem/5052) · 직접 구현 [직접](../solutions/boj/5052/manual.ez) · 제공 기능 [ez 모듈](../stdlib/string.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="prefix_function"></a>

#### 접두 함수·실패 함수 · 7.2 · 14

각 접두사의 가장 긴 진접두사 겸 접미사 길이를 이전 실패 링크로 갱신한다. 빈 패턴의 표는 비어 있다. 반복 문자를 포함한다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
- 시간 m · 공간 m
- 선행 없음 · 필요 기능 문자열, 배열
- BOJ [1305](https://www.acmicpc.net/problem/1305) · 직접 구현 [직접](../solutions/boj/1305/manual.ez) · 제공 기능 [ez 모듈](../stdlib/string.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="kmp"></a>

#### KMP · 7.2 · 14

실패 링크로 이미 검사한 구간을 재사용하고 겹치는 일치 위치를 모두 구한다. 빈 패턴 정책과 시작 인덱스를 고정한다. 일치 직후에도 실패 링크를 따른다.

- 상태 VERIFIED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
직접 구현 범위 · 공백이 있는 두 줄에서 패턴의 일치 횟수와 위치를 출력한다. 1부터 시작하며 겹치는 일치도 센다.

- 시간 n+m · 공간 m+출력
- 선행 [접두 함수·실패 함수](#prefix_function) · 필요 기능 문자열, 배열
- BOJ [1786](https://www.acmicpc.net/problem/1786) · 직접 구현 [직접](../solutions/boj/1786/manual.ez) · 제공 기능 [ez 모듈](../stdlib/string.ez) [예제](../solutions/boj/1786/library.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="manacher"></a>

#### 매내처 · 7.5 · 14–15

문자와 틈을 모두 중심으로 두고 대칭 구간의 반경을 재사용한다. 구분자가 문자와 겹치지 않아야 한다. 빈 입력·홀수·짝수 길이를 대조한다.

- 상태 VERIFIED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
- 시간 n · 공간 n
- 선행 없음 · 필요 기능 문자열, 배열
- BOJ [13275](https://www.acmicpc.net/problem/13275) · 직접 구현 [직접](../solutions/boj/13275/manual.ez) · 제공 기능 [ez 모듈](../stdlib/string.ez) [예제](../solutions/boj/13275/library.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-bit"></a>

### ez.bit

<a id="bit_ops"></a>

#### 64비트 정수 비트 연산 · 별도

논리 연산, 이동, 비트 수·폭과 양 끝의 0 개수, 최하위 비트를 구한다. 시프트 수는 0부터 63까지다. 부호 있는 입력과 0 처리 규칙을 따른다.

- 상태 PARTIAL
- 시간 1 · 공간 1
- 선행 없음 · 필요 기능 정수, 비트
- BOJ 미정 · 직접 구현 — · 제공 기능 [내장](../compiler/runtime.hpp) · 검사 [검사](../tests/test_practice.py) · 측정 —

<a id="ez-util"></a>

### ez.util

<a id="compression"></a>

#### 좌표 압축 · 0.2 · 1

서로 다른 값을 순서대로 저장해 좌표와 순위 사이를 오간다. 첫 이상과 이하 개수는 다르다. 음수·중복·범위 밖을 확인한다.

- 상태 VERIFIED
- 대조 예제 [sequence](../examples/m14/sequence.ez) · [독립 정답기](../tests/m14/sequence.py)
- 시간 n log n, 조회 log n · 공간 n
- 선행 [비교 정렬](#sort), [첫 이상 위치](#lower_bound), [첫 초과 위치](#upper_bound) · 필요 기능 배열, 정렬, 비교
- BOJ [18870](https://www.acmicpc.net/problem/18870) [13547 추가 풀이](../solutions/extra/13547/library.ez) · 직접 구현 [직접](../solutions/boj/18870/library.ez) · 제공 기능 [ez 모듈](../stdlib/util.ez) [예제](../examples/m14/sequence.ez) · 검사 [독립 대조](../tests/m14/sequence.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-automata"></a>

### ez.automata

<a id="aho_corasick"></a>

#### 아호–코라식 · 7.2.2 · 14

BFS로 실패 전이를 완성하고 방문 횟수를 역순으로 전파해 각 패턴 출현 수를 얻는다. 고정 문자 집합과 비어 있지 않은 패턴이다. 구축 후 삽입 금지, 접미 패턴과 중복을 검사한다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
직접 구현 범위 · 소문자 패턴 사전의 실패 전이를 BFS로 완성한다. 각 문자열에 사전 패턴이 하나라도 등장하는지만 판정한다.

- 시간 전체 패턴 길이+σN+n · 공간 σN
- 선행 [문자 트라이](#trie), [큐](#queue) · 필요 기능 문자열, 노드풀, 배열
- BOJ [9250](https://www.acmicpc.net/problem/9250) · 직접 구현 [직접](../solutions/boj/9250/manual.ez) · 제공 기능 [ez 모듈](../stdlib/automata.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="suffix_automaton"></a>

#### 접미사 오토마톤 · 7.7 · 15

상태 분할과 접미 링크로 부분 문자열을 표현한다. 긴 상태부터 출현 수를 합치고 길이 차로 종류를 센다. 소문자 ASCII에서 길이별 버킷으로 횟수를 합친다. 복제 상태의 초기 횟수는 0이다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
- 시간 고정 알파벳에서 구축 n, 검색 m · 공간 σN
- 선행 없음 · 필요 기능 문자열, 노드풀, 정렬
- BOJ [11478](https://www.acmicpc.net/problem/11478) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/automata.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-comb"></a>

### ez.comb

<a id="binomial"></a>

#### 팩토리얼·이항계수 · 1.2.1 · 1

팩토리얼과 역팩토리얼 표를 만들어 조합을 계산한다. 0≤n<p, 표 안의 n만 받는다. k가 범위 밖이면 0이다.

- 상태 TESTED
- 이전 API [binomial_prime · 소수 법 단건 질의, factorial_mod](../stdlib/math.ez) · [예제](../solutions/boj/11401/library.ez)
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 n+log p, 질의 1 · 공간 n
- 선행 [소수 법 원소와 사칙연산](#mod_field) · 필요 기능 배열, 넓은곱
- BOJ [11401](https://www.acmicpc.net/problem/11401) [13977](https://www.acmicpc.net/problem/13977) · 직접 구현 [직접](../solutions/boj/13977/manual.ez) · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="lucas"></a>

#### 뤼카 정리 · 1.2.2 · 1

n과 k의 p진 자릿수에 대응하는 이항계수를 곱한다. p는 표를 만들 수 있는 작은 소수다. 받아내림이 필요한 자릿수는 0이다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 전처리 p, 질의 1+logₚ n · 공간 p
- 선행 [팩토리얼·이항계수](#binomial) · 필요 기능 정수, 넓은곱
- BOJ [11402](https://www.acmicpc.net/problem/11402) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="catalan"></a>

#### 카탈랑 수 · 1.2.3 · 1

C(2n,n)−C(2n,n+1)로 균형 괄호·순서 있는 완전 이진 트리·볼록 다각형 삼각분할·격자 경로를 센다. 괄호 n쌍, 내부 노드 n개, 꼭짓점 n+2개, n×n 대각선 한쪽 경로에 대응한다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 표 이후 1, 점화식 n² · 공간 표 n
- 선행 [팩토리얼·이항계수](#binomial) · 필요 기능 정수, 넓은곱
- BOJ [10422](https://www.acmicpc.net/problem/10422) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ballot"></a>

#### 투표 경로 · 1.2.3 · 1

누계가 역전된 경로를 반사해 전체 경우에서 뺀다. n≥k, 동점 허용 기준이다. 엄격한 우위 조건과 구분한다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 표 이후 1 · 공간 표 n+k
- 선행 [팩토리얼·이항계수](#binomial) · 필요 기능 정수, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="derangement"></a>

#### 완전 순열 · 1.2.3 · 1

고정점이 없는 순열을 직전 두 크기로 세거나 포함배제한다. 빈 순열 하나, 원소 하나일 때 0에서 시작한다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 n · 공간 1
- 선행 없음 · 필요 기능 정수, 넓은곱
- BOJ [1947](https://www.acmicpc.net/problem/1947) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="involution"></a>

#### 대합 순열 · 1.2.3 · 1

마지막 원소가 고정되거나 한 짝과 교환되는 두 경우를 더한다. 크기 0과 1의 답은 모두 1이다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 n · 공간 1
- 선행 없음 · 필요 기능 정수, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="stirling2"></a>

#### 제2종 스털링 수와 벨 수 · 1.2.3 · 1

새 원소가 기존 블록에 들어가거나 단독 블록을 만든다. 행의 합으로 모든 분할을 센다. 비어 있지 않은 무순서 블록이다. k=n까지 계산해야 벨 수가 된다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 n(1+k)+k · 공간 k+1
- 선행 없음 · 필요 기능 배열, 정수
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="stirling1"></a>

#### 제1종 스털링 수 · 1.2.3 · 2

마지막 원소가 별도 사이클을 만들거나 기존 사이클에 들어간 순열을 센다. 부호 없는 정의를 사용한다. 빈 순열은 사이클 0개다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 n(1+k)+k · 공간 k+1
- 선행 없음 · 필요 기능 배열, 정수
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="binomial_sums"></a>

#### 방데르몽드·하키 스틱·이항 제곱합 · 1.2.3 · 2

두 집단의 선택 수 합, 고정 열 누계, 한 행의 제곱합을 각각 하나의 조합으로 바꾼다. 허용되는 선택 수와 합의 양 끝을 확인한다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 표 이후 1 · 공간 사전 표 크기
- 선행 [팩토리얼·이항계수](#binomial) · 필요 기능 정수, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="fibonacci"></a>

#### 피보나치 빠른 배가 · 1.2.4 · 2

연속 두 항을 유지하며 이진 접두사가 가리키는 항으로 갱신한다. 0번과 1번의 초기값 및 n의 최대 비트를 확인한다.

- 상태 TESTED
- 대조 예제 [counting](../examples/m14/counting.ez) · [독립 정답기](../tests/m14/counting.py)
- 시간 log(n+1) · 공간 1
- 선행 [소수 법 원소와 사칙연산](#mod_field) · 필요 기능 정수, 넓은곱
- BOJ [11444](https://www.acmicpc.net/problem/11444) · 직접 구현 [직접](../solutions/boj/11444/manual.ez) · 제공 기능 [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) · 검사 [독립 대조](../tests/m14/counting.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-components"></a>

### ez.components

<a id="scc"></a>

#### 타잔 강연결 성분 · 4.6 · 10–11

반복형 DFS에서 방문 순서와 아직 닫히지 않은 정점의 도달 번호로 성분을 만든다. 완료된 성분으로 향한 간선은 제외한다. 간선의 양 끝점이 다른 성분이면 출발 성분 번호가 더 크다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 두 차례 DFS로 원래 그래프와 전치 그래프를 훑고 성분을 정렬해 출력한다. 이 직접 풀이는 코사라주이며, 타잔은 ez.components에 있다.

- 시간 n+m · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [스택](#stack) · 필요 기능 배열, 간선ID
- BOJ [2150](https://www.acmicpc.net/problem/2150) · 직접 구현 [직접](../examples/manual/tarjan.ez) · 제공 기능 [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="two_sat"></a>

#### 2-SAT · 4.6.1 · 11

두 리터럴의 절을 함의 간선으로 만들고 강연결 성분에서 진리값을 꺼낸다. 변수와 부정이 같은 성분이면 해가 없다. 반환한 배정으로 모든 절을 다시 검사한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 함의 그래프에서 강연결 성분을 코사라주로 구한다. 성분 순서로 만족하는 변수 배정 한 개를 복원한다.

- 시간 n+m · 공간 n+m
- 선행 [타잔 강연결 성분](#scc) · 필요 기능 배열, 간선ID
- BOJ [11281](https://www.acmicpc.net/problem/11281) · 직접 구현 [직접](../solutions/boj/11281/manual.ez) · 제공 기능 [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="articulation"></a>

#### 단절점 · 4.7 · 11

자식이 부모의 엄격한 조상으로 갈 수 없는지를 조사한다. 무방향 DFS의 각 루트는 자식 수가 2 이상인지 별도로 본다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
- 시간 n+m · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [깊이 우선 탐색](#dfs) · 필요 기능 배열, 간선ID
- BOJ [11266](https://www.acmicpc.net/problem/11266) · 직접 구현 [직접](../solutions/boj/11266/manual.ez) · 제공 기능 [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="bridge"></a>

#### 단절선 · 4.7 · 11

자식에서 부모까지 올라갈 다른 길이 없는 변을 찾는다. 들어온 간선 번호 하나만 제외해야 평행 간선을 보존한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
- 시간 n+m · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [깊이 우선 탐색](#dfs) · 필요 기능 배열, 간선ID
- BOJ [11400](https://www.acmicpc.net/problem/11400) · 직접 구현 [직접](../solutions/boj/11400/library.ez) · 제공 기능 [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="bcc"></a>

#### 정점 이중연결 성분 · 4.7 · 11

DFS 간선 스택을 경계에서 잘라 간선 번호 블록을 얻는다. 평행 간선과 단절선 블록, 고립점 및 자기 루프의 출력 규약을 명시한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
- 시간 n+m · 공간 n+m
- 선행 [단절점](#articulation), [스택](#stack) · 필요 기능 배열, 간선ID
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-connect"></a>

### ez.connect

<a id="dsu"></a>

#### DSU · 3.1 · 5

루트에 크기를 두고 작은 트리를 큰 트리에 붙인다. 경로를 줄이며 대표·크기·연결을 얻는다. 대표 번호는 최소 정점이 아니다. 자기 병합과 반복 병합에서 크기가 유지돼야 한다.

- 상태 TESTED
- 이전 API [dsu[D] · unite, same, find, size](../compiler/ps_runtime.hpp) · [예제](../examples/m4/dsu.ez)
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
직접 구현 범위 · 집합을 합치거나 같은 집합인지 판정한다. 음수 크기를 루트에 저장하고 경로를 절반씩 줄인다.

- 시간 구축 n, 연산 상각 α(n) · 공간 n
- 선행 없음 · 필요 기능 배열, 인덱스
- BOJ [1717](https://www.acmicpc.net/problem/1717) · 직접 구현 [직접](../solutions/boj/1717/manual.ez) · 제공 기능 [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [측정](../benchmarks/results/m4-paired-gcc.json)

<a id="rollback_dsu"></a>

#### 롤백 DSU · 3.1.1 · 5

경로 압축 없이 작은 트리를 붙이고 변경을 역순으로 취소한다. 성공한 병합만 되돌린다. 저장된 깊이를 초과할 수 없다.

- 상태 TESTED
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
- 시간 검색·합치기 log n, 성공 한 건 복구 1 · 공간 n
- 선행 [DSU](#dsu), [스택](#stack) · 필요 기능 배열, 인덱스
- BOJ [16911](https://www.acmicpc.net/problem/16911) · 직접 구현 [직접](../solutions/boj/16911/library.ez) · 제공 기능 [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="offline_connectivity"></a>

#### 오프라인 동적 연결성 · 3.8 · 9

활성 시간 구간을 나무에 넣고 내려갈 때 연결한 뒤 나올 때 되돌린다. T는 시각 수, m은 활성 구간 수다. 중복 간선과 삭제 시점 포함 여부를 맞춘다.

- 상태 TESTED
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
- 시간 n+T+(m log(T+1)+T) log(n+1) · 공간 n+T+m log(T+1)
- 선행 [롤백 DSU](#rollback_dsu), [반복형 세그먼트 트리](#segment_tree) · 필요 기능 중첩배열, 재귀
- BOJ [16911](https://www.acmicpc.net/problem/16911) · 직접 구현 [직접](../solutions/boj/16911/library.ez) · 제공 기능 [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-games"></a>

### ez.games

<a id="bitmask_dp"></a>

#### 비트마스크 DP·부분마스크 순회 · 6.2 · 13

선택 집합과 마지막 원소로 상태를 만들거나 포함된 집합들을 열거한다. 정점 0에서 출발하고 되돌아오는 음이 아닌 완전 방향 그래프를 다룬다. 부분마스크 열거는 ez.bit에 있다.

- 상태 TESTED
- 대조 예제 [games](../examples/m14/games.ez) · [독립 정답기](../tests/m14/games.py)
직접 구현 범위 · 방문 집합과 마지막 도시를 상태로 사용하는 순회 DP다. 부분마스크 전체 순회는 사용하지 않는다.

- 시간 n²2ⁿ · 공간 n2ⁿ
- 선행 없음 · 필요 기능 배열, 비트
- BOJ [2098](https://www.acmicpc.net/problem/2098) · 직접 구현 [직접](../solutions/boj/2098/manual.ez) · 제공 기능 [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) · 검사 [독립 대조](../tests/m14/games.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="sos"></a>

#### 부분집합 합 SOS DP와 역변환 · 6.7 · 14

비트 한 개씩 해당 비트가 없는 부분집합의 값을 더한다. 역변환은 뺄셈이다. 표 길이는 정확히 2ⁿ이다. 역연산 존재와 누적 범위를 확인한다.

- 상태 TESTED
- 대조 예제 [games](../examples/m14/games.ez) · [독립 정답기](../tests/m14/games.py)
- 시간 n2ⁿ · 공간 2ⁿ
- 선행 없음 · 필요 기능 배열, 비트
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) · 검사 [독립 대조](../tests/m14/games.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="grundy"></a>

#### 스프라그–그런디 · 6.8 · 14

후속 값 집합의 최소 미포함 음수를 저장하고 독립 게임은 XOR로 합친다. 유한 비순환 불편부당 게임과 정상 종료 규칙이 필요하다. 방문 표식으로 mex 비용을 제한한다.

- 상태 TESTED
- 대조 예제 [games](../examples/m14/games.ez) · [독립 정답기](../tests/m14/games.py)
- 시간 도달 상태·전이 수 n+m · 공간 n+m
- 선행 없음 · 필요 기능 배열, 비트
- BOJ [16877](https://www.acmicpc.net/problem/16877) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) · 검사 [독립 대조](../tests/m14/games.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="nim"></a>

#### 님·미제르 님·한 번에 최대 k개 · 6.8 · 14

정상 님은 더미 크기의 XOR, 제거 상한 버전은 각 나머지의 XOR로 판정한다. 마지막 수를 두면 지는 규칙에서는 남은 양수 더미가 모두 1인 경우의 홀짝을 따로 본다.

- 상태 TESTED
- 대조 예제 [games](../examples/m14/games.ez) · [독립 정답기](../tests/m14/games.py)
- 시간 n · 공간 1
- 선행 [스프라그–그런디](#grundy) · 필요 기능 비트, 조건
- BOJ [11868](https://www.acmicpc.net/problem/11868) [11694](https://www.acmicpc.net/problem/11694) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) · 검사 [독립 대조](../tests/m14/games.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="nim_variants"></a>

#### 최대 k더미 동시 변경·계단 님 · 6.8 · 14

동시 변경의 영 위치는 비트별 개수를 k+1로 나눈다. 계단 게임은 홀수 위치의 XOR를 본다. 동시 선택과 한 더미의 제거 상한은 다른 규칙이다. 계단은 0번을 소멸점으로 둔다.

- 상태 TESTED
- 대조 예제 [games](../examples/m14/games.ez) · [독립 정답기](../tests/m14/games.py)
- 시간 nw · 공간 w
- 선행 [스프라그–그런디](#grundy) · 필요 기능 비트, 배열
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) · 검사 [독립 대조](../tests/m14/games.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-matching"></a>

### ez.matching

<a id="bipartite_matching"></a>

#### 이분 그래프 증강 경로 매칭 · 4.8 · 11

왼쪽 정점별로 경로를 찾아 기존 짝을 재배치한다. L,R은 양쪽 크기다. 매회 오른쪽 방문 배열을 비우는 비용까지 포함한다.

- 상태 TESTED
- 대조 예제 [matching](../examples/m14/matching.ez) · [독립 정답기](../tests/m14/matching.py)
- 시간 L+R+L(m+R) · 공간 L+R
- 선행 [압축 인접 배열 CSR](#csr), [깊이 우선 탐색](#dfs) · 필요 기능 배열, 가변인자
- BOJ [2188](https://www.acmicpc.net/problem/2188) · 직접 구현 [직접](../solutions/boj/2188/manual.ez) · 제공 기능 [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) · 검사 [독립 대조](../tests/m14/matching.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="konig"></a>

#### 쾨니그 정리와 최소 정점 덮개 · 4.8.1 · 11

미매칭 왼쪽에서 교대 경로로 도달한 집합 Z를 구해 왼쪽 바깥과 오른쪽 안쪽을 고른다. 이분 그래프와 최대 매칭이 필요하다. 덮개 크기는 매칭 수와 같다.

- 상태 TESTED
- 대조 예제 [matching](../examples/m14/matching.ez) · [독립 정답기](../tests/m14/matching.py)
- 시간 매칭 후 n+m · 공간 n
- 선행 [이분 그래프 증강 경로 매칭](#bipartite_matching) · 필요 기능 배열, 가변인자
- BOJ [2051](https://www.acmicpc.net/problem/2051) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) · 검사 [독립 대조](../tests/m14/matching.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="matching_duals"></a>

#### 최대 독립 집합·최소 간선 덮개 · 4.8.1 · 11

최소 정점 덮개의 여집합을 취하거나 미매칭 정점마다 간선을 보충해 크기 n−매칭 수를 얻는다. 이분 그래프다. 최소 간선 덮개는 고립점이 없을 때만 존재한다.

- 상태 TESTED
- 대조 예제 [matching](../examples/m14/matching.ez) · [독립 정답기](../tests/m14/matching.py)
- 시간 매칭 후 n+m · 공간 n
- 선행 [쾨니그 정리와 최소 정점 덮개](#konig) · 필요 기능 배열, 가변인자
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) · 검사 [독립 대조](../tests/m14/matching.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="dag_path_cover"></a>

#### DAG 최소 경로 덮개·딜워스 정리 · 4.8.1 · 11

정점을 양쪽으로 복제해 매칭 수만큼 경로를 합친다. 부분 순서의 최소 사슬 수는 최대 반사슬 크기다. 서로소 경로와 도달 관계를 쓰는 사슬 덮개를 구분한다. 추이 폐쇄 비용은 별도다.

- 상태 TESTED
- 대조 예제 [matching](../examples/m14/matching.ez) · [독립 정답기](../tests/m14/matching.py)
- 시간 분할 그래프 매칭 비용 · 공간 n+m
- 선행 [이분 그래프 증강 경로 매칭](#bipartite_matching), [칸 위상 정렬](#topological_sort) · 필요 기능 배열, 가변인자
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) · 검사 [독립 대조](../tests/m14/matching.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="hall"></a>

#### 홀의 정리 · 4.8.1 · 11

모든 왼쪽 부분집합의 이웃 수가 그 크기 이상인지 왼쪽 포화 매칭 존재로 판정한다. 전체 이웃 수만 비교하면 부족하다. 왼쪽 포화와 양쪽 완전 매칭을 구분한다.

- 상태 TESTED
- 대조 예제 [matching](../examples/m14/matching.ez) · [독립 정답기](../tests/m14/matching.py)
- 시간 매칭 판정 비용 · 공간 매칭 보조 공간
- 선행 [이분 그래프 증강 경로 매칭](#bipartite_matching) · 필요 기능 배열, 가변인자
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) · 검사 [독립 대조](../tests/m14/matching.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-matrix"></a>

### ez.matrix

<a id="matrix_power"></a>

#### 정방행렬 거듭제곱 · 1.6 · 2

단위행렬에서 시작해 지수에 따라 같은 행렬의 제곱을 곱한다. 법 m은 1 이상 2,000,000,000 이하다. 지수 0은 단위행렬을 m으로 나눈 값이다.

- 상태 TESTED
- 대조 예제 [optimal](../examples/m14/optimal.ez) · [독립 정답기](../tests/m14/optimal.py)
- 시간 n³ log(e+1)+n² · 공간 n²
- 선행 [행렬과 행렬 곱](#matrix) · 필요 기능 다차원배열, 넓은곱
- BOJ [10830](https://www.acmicpc.net/problem/10830) · 직접 구현 [직접](../solutions/boj/10830/manual.ez) · 제공 기능 [ez 모듈](../stdlib/matrix.ez) [예제](../examples/m14/optimal.ez) · 검사 [독립 대조](../tests/m14/optimal.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="matrix"></a>

#### 행렬과 행렬 곱 · 별도

행과 열의 대응 항을 곱해 누적한다. 행 우선으로 저장하고 법 m은 1 이상 2,000,000,000 이하다.

- 상태 TESTED
- 대조 예제 [optimal](../examples/m14/optimal.ez) · [독립 정답기](../tests/m14/optimal.py)
직접 구현 범위 · 정사각 행렬 곱을 세 겹 반복문으로 구현한다. 1000으로 나눈 나머지를 유지하며 거듭제곱 결과를 출력한다.

- 시간 n×k와 k×m의 곱 nkm · 공간 결과 nm
- 선행 없음 · 필요 기능 다차원배열, 정수
- BOJ [2740](https://www.acmicpc.net/problem/2740) [10830](https://www.acmicpc.net/problem/10830) · 직접 구현 [직접](../solutions/boj/10830/manual.ez) · 제공 기능 [ez 모듈](../stdlib/matrix.ez) [예제](../examples/m14/optimal.ez) · 검사 [독립 대조](../tests/m14/optimal.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-networks"></a>

### ez.networks

<a id="edmonds_karp"></a>

#### 에드몬드–카프 최대 유량 · 4.9 · 11

잔여 용량이 양수인 최단 간선 수의 경로로 흘리고 역간선에 복원량을 더한다. 정수 용량은 음이 아니어야 한다. 원래 간선과 그 역간선의 ID를 따로 다룬다.

- 상태 TESTED
- 대조 예제 [networks](../examples/m14/networks.ez) · [독립 정답기](../tests/m14/networks.py)
- 시간 nm² · 공간 n+m
- 선행 [큐](#queue) · 필요 기능 배열, 가변인자
- BOJ [6086](https://www.acmicpc.net/problem/6086) · 직접 구현 [직접](../solutions/boj/6086/manual.ez) · 제공 기능 [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) · 검사 [독립 대조](../tests/m14/networks.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="minimum_cut"></a>

#### 최소 컷 복원 · 4.9.1 · 12

마지막 잔여 그래프에서 원천 도달 집합과 그 밖으로 나가는 원래 간선을 얻는다. 용량 합과 유량을 대조한다. 두 방향을 별도 간선으로 다룬다.

- 상태 TESTED
- 대조 예제 [networks](../examples/m14/networks.ez) · [독립 정답기](../tests/m14/networks.py)
- 시간 최대 유량 후 n+m · 공간 n
- 선행 [디닉 최대 유량](#dinic) · 필요 기능 배열, 가변인자
- BOJ [13161](https://www.acmicpc.net/problem/13161) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) · 검사 [독립 대조](../tests/m14/networks.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="mcmf"></a>

#### 최소 비용 최대 유량 · 4.9.2 · 12

잔여 그래프의 최저 비용 경로를 벨만–포드로 구하고 병목까지 흘린다. 음수 비용 순환이 없어야 한다. 역비용의 부호, 비용×유량과 덧셈을 검사한다.

- 상태 TESTED
- 대조 예제 [networks](../examples/m14/networks.ez) · [독립 정답기](../tests/m14/networks.py)
- 시간 (F+1)n(n+m), F는 정수 유량 · 공간 n+m
- 선행 [큐](#queue) · 필요 기능 배열, 가변인자
- BOJ [11405](https://www.acmicpc.net/problem/11405) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) · 검사 [독립 대조](../tests/m14/networks.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="cut_model"></a>

#### 이진 선택 비용의 컷 모델링 · 4.9.3 · 12

두 선택의 개별 비용과 방향 의존 비용을 원천·싱크와 두 변수 사이 간선으로 옮긴다. 쌍비용은 E₀₀+E₁₁≤E₀₁+E₁₀이어야 한다. 음수 상수 보정과 충분한 금지 용량을 확인한다.

- 상태 TESTED
- 대조 예제 [networks](../examples/m14/networks.ez) · [독립 정답기](../tests/m14/networks.py)
- 시간 구축 n+m, 이후 최소 컷 · 공간 n+m
- 선행 [최소 컷 복원](#minimum_cut) · 필요 기능 배열, 가변인자
- BOJ [13161](https://www.acmicpc.net/problem/13161) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) · 검사 [독립 대조](../tests/m14/networks.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="max_closure"></a>

#### 최대 가중 폐포 · 4.9.3 · 12

양의 이득 합에서 의존 관계를 지키는 최소 손실을 뺀다. 강제 선택의 용량은 유한한 손실 합보다 커야 한다. 모순과 넘침을 검출한다.

- 상태 TESTED
- 대조 예제 [networks](../examples/m14/networks.ez) · [독립 정답기](../tests/m14/networks.py)
- 시간 최소 컷 비용 · 공간 n+m
- 선행 [최소 컷 복원](#minimum_cut) · 필요 기능 배열, 가변인자
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) · 검사 [독립 대조](../tests/m14/networks.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="lower_flow"></a>

#### 하한 유량·순환·최소 및 최대 유량 · 4.9.4 · 12

하한을 뺀 잔여 용량과 정점 수지로 순환 가능성을 검사하고 보조 간선을 없앤 뒤 증감한다. 0≤하한≤상한이다. 수지를 전부 채워야 하며 보조 역간선도 제거한다.

- 상태 TESTED
- 대조 예제 [networks](../examples/m14/networks.ez) · [독립 정답기](../tests/m14/networks.py)
- 시간 상수 회 최대 유량 · 공간 n+m
- 선행 [디닉 최대 유량](#dinic) · 필요 기능 배열, 가변인자
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) · 검사 [독립 대조](../tests/m14/networks.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-optimization"></a>

### ez.optimization

<a id="parametric_search"></a>

#### 파라메트릭 서치 · 0.3 · 1

단조 판정이 거짓에서 참으로 바뀌는 첫 위치를 찾는다. P는 판정 비용이다. 모두 거짓일 때 끝 경계를 반환하고 중점의 오버플로를 피한다.

- 상태 TESTED
- 대조 예제 [optimal](../examples/m14/optimal.ez) · [독립 정답기](../tests/m14/optimal.py)
직접 구현 범위 · 조건을 만족하는 최대 길이를 찾는다. 길이가 커질수록 만들 수 있는 조각 수가 줄어드는 문제다.

- 시간 P log U · 공간 1
- 선행 없음 · 필요 기능 반복, 조건
- BOJ [1654](https://www.acmicpc.net/problem/1654) [2805](https://www.acmicpc.net/problem/2805) · 직접 구현 [직접](../solutions/boj/1654/manual.ez) · 제공 기능 [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) · 검사 [독립 대조](../tests/m14/optimal.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="li_chao"></a>

#### 리차오 트리 · 3.4.5 · 7

중점에서 작은 직선을 남기고 역전 가능한 쪽만 분기해 최솟값을 구한다. 0 이상 U 미만 정수 좌표를 모두 저장할 수 있어야 한다. 한 개 이상 삽입하고 질의하며 직선 평가가 int에 들어야 한다.

- 상태 TESTED
- 대조 예제 [optimal](../examples/m14/optimal.ez) · [독립 정답기](../tests/m14/optimal.py)
- 시간 구축 U, 삽입·질의 log(U+1) · 공간 U
- 선행 [반복형 세그먼트 트리](#segment_tree) · 필요 기능 노드풀, 넓은곱
- BOJ [12795](https://www.acmicpc.net/problem/12795) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) · 검사 [독립 대조](../tests/m14/optimal.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="divide_dp"></a>

#### 분할 정복 DP 최적화 · 6.1 · 13

가운데 상태의 최적 분할점을 구하고 자식의 후보 범위를 제한한다. 음이 아닌 가중치를 비지 않은 k개 구간으로 나눈다. 각 구간 합의 제곱을 더한 값을 최소화한다.

- 상태 TESTED
- 대조 예제 [optimal](../examples/m14/optimal.ez) · [독립 정답기](../tests/m14/optimal.py)
- 시간 행당 n log n · 공간 n
- 선행 없음 · 필요 기능 재귀, 비용함수, 배열
- BOJ [13261](https://www.acmicpc.net/problem/13261) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) · 검사 [독립 대조](../tests/m14/optimal.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="cht"></a>

#### 볼록 껍질 트릭 · 6.5 · 13–14

더는 최솟값을 낼 수 없는 중간 직선을 빼고 x별 최적 직선을 이진 탐색한다. 기울기를 내림차순으로 넣고 같은 기울기에서는 더 싼 절편을 유지한다. 차와 직선 평가값은 int여야 하며 교차점 비교의 곱만 넓게 계산한다.

- 상태 TESTED
- 대조 예제 [optimal](../examples/m14/optimal.ez) · [독립 정답기](../tests/m14/optimal.py)
직접 구현 범위 · 기울기가 엄격하게 감소하고 질의 좌표가 증가한다. 정수 교체 지점과 앞쪽 포인터로 최종 비용을 구한다.

- 시간 삽입 상각 1, 질의 log n · 공간 n
- 선행 [파라메트릭 서치](#parametric_search) · 필요 기능 배열, 넓은곱
- BOJ [13263](https://www.acmicpc.net/problem/13263) · 직접 구현 [직접](../solutions/boj/13263/manual.ez) · 제공 기능 [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) · 검사 [독립 대조](../tests/m14/optimal.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="knuth"></a>

#### 크누스 최적화 · 6.6 · 14

인접 구간의 최적 분할점으로 현재 구간의 후보 범위를 양쪽에서 줄인다. 인접 파일 병합 등 합칠 때의 비용이 음이 아닌 가중치의 구간 합인 경우를 다룬다.

- 상태 TESTED
- 대조 예제 [optimal](../examples/m14/optimal.ez) · [독립 정답기](../tests/m14/optimal.py)
- 시간 n² · 공간 n²
- 선행 없음 · 필요 기능 다차원배열, 비용함수
- BOJ [11066](https://www.acmicpc.net/problem/11066) · 직접 구현 [직접](../solutions/boj/11066/manual.ez) · 제공 기능 [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) · 검사 [독립 대조](../tests/m14/optimal.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-paths"></a>

### ez.paths

<a id="csr"></a>

#### 압축 인접 배열 CSR · 4.1 · 9–10

차수의 접두 합으로 이웃을 연속 배치하고 정점과 원래 간선 번호를 함께 보관한다. 방향 그래프는 한 번, 무방향은 양방향으로 넣는다. 가중치는 간선 번호로 읽는다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 한쪽 정점별 구간 시작점과 연속된 목적지 배열을 만든다. 문제의 차수 상한을 이용해 목적지 공간을 미리 잡는다.

- 시간 구축 n+m, 열거 차수 · 공간 n+m
- 선행 없음 · 필요 기능 구조체, 배열, 뷰
- BOJ [24444](https://www.acmicpc.net/problem/24444) [2188](https://www.acmicpc.net/problem/2188) · 직접 구현 [직접](../solutions/boj/2188/manual.ez) · 제공 기능 [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="bfs01"></a>

#### 0-1 BFS · 4.2.1 · 10

더 짧은 경로가 생기면 비용 0은 덱 앞에, 1은 뒤에 넣는다. 입력은 0과 1뿐이다. 0비용 사이클과 같은 거리 재방문을 확인한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
- 시간 n+m · 공간 n+m
- 선행 [압축 인접 배열 CSR](#csr), [덱](#deque) · 필요 기능 배열, 간선ID
- BOJ [13549](https://www.acmicpc.net/problem/13549) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="bellman_ford"></a>

#### 벨만–포드 · 4.3.1 · 10

도달한 정점의 간선을 여러 번 완화하고 n번째 변화로 음의 순환을 판정한다. 인접 배열을 매회 모두 순회하는 비용이다. 출발점에서 못 가는 순환은 제외한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 1번 정점에서 출발해 도달 가능한 간선만 완화한다. 마지막 회차의 변화로 도달 가능한 음수 순환을 판정한다.

- 시간 n(n+m) · 공간 n
- 선행 [압축 인접 배열 CSR](#csr) · 필요 기능 배열, 간선ID
- BOJ [11657](https://www.acmicpc.net/problem/11657) · 직접 구현 [직접](../solutions/boj/11657/manual.ez) · 제공 기능 [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="floyd_warshall"></a>

#### 플로이드–워셜 · 4.3.2 · 10

허용할 경유지를 하나씩 추가하며 모든 쌍의 거리를 줄인다. 대각선 0과 평행 간선 최솟값으로 시작한다. 무한대 덧셈을 피하고 음수 대각선을 검사한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 양수 요금의 평행 간선을 최솟값으로 합쳐 도시 쌍별 최저 비용을 구한다. 결측 거리의 표식 두 개도 더할 수 있다.

- 시간 n³ · 공간 n²
- 선행 없음 · 필요 기능 다차원배열, 정수
- BOJ [11404](https://www.acmicpc.net/problem/11404) · 직접 구현 [직접](../solutions/boj/11404/manual.ez) · 제공 기능 [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="topological_sort"></a>

#### 칸 위상 정렬 · 4.4 · 10

남은 진입차수가 0인 정점을 꺼내 순서를 얻는다. 정점 1..n인 ez.graph를 받는다. 출력한 정점 수가 n보다 작으면 순환이다. 간선이 없는 그래프를 허용한다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
- 시간 n+m · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [큐](#queue) · 필요 기능 배열, 간선ID
- BOJ [2252](https://www.acmicpc.net/problem/2252) · 직접 구현 [직접](../solutions/boj/2252/manual.ez) · 제공 기능 [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="kruskal"></a>

#### 크루스칼 · 4.5 · 10

가중치 순으로 서로 다른 성분을 잇는 간선의 번호를 고른다. 무방향 그래프다. n−1개 미만이면 최소 신장 숲이다. 같은 비용의 해가 여럿일 수 있다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
직접 구현 범위 · 가중치와 간선 번호를 정수로 묶어 정렬한다. 경로 단축과 크기 병합으로 신장 트리 비용을 구한다.

- 시간 n+m log(m+1) · 공간 n+m
- 선행 [DSU](#dsu), [비교 정렬](#sort) · 필요 기능 배열, 간선ID
- BOJ [1197](https://www.acmicpc.net/problem/1197) · 직접 구현 [직접](../solutions/boj/1197/library.ez) · 제공 기능 [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="prim"></a>

#### 프림 · 4.5.1 · 10

선택한 정점 집합 밖으로 가는 가장 싼 간선을 추가해 총비용을 얻는다. 비어 있지 않은 무방향 그래프다. 방문 수가 모자라면 연결 실패다.

- 상태 TESTED
- 대조 예제 [graph](../examples/m14/graph.ez) · [독립 정답기](../tests/m14/graph.py)
- 시간 n+m log(m+1) · 공간 n+m
- 선행 [압축 인접 배열 CSR](#csr), [우선순위 큐](#priority_queue) · 필요 기능 배열, 간선ID
- BOJ [1197](https://www.acmicpc.net/problem/1197) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) · 검사 [독립 대조](../tests/m14/graph.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-polygon"></a>

### ez.polygon

<a id="line_int"></a>

#### 직선 교점의 유리 매개변수 · 2A.3 · 3

외적 비를 양의 분모와 분자로 반환한다. 평행·일치는 유일한 교점이 없다. 외적과 분모 부호 변경이 int에 들어야 한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 1 · 공간 1
- 선행 [정수 점·벡터·내적·외적·CCW](#point_int) · 필요 기능 점, 넓은곱, 선택값
- BOJ [20149](https://www.acmicpc.net/problem/20149) · 직접 구현 [직접](../solutions/boj/20149/manual.ez) · 제공 기능 [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="angle_int"></a>

#### 정수 극각 정렬 · 2A.4 · 3

기준점과 같은 점, 반평면, 방향, 거리의 순으로 비교한다. 같은 광선 위 점과 영벡터에도 비교 순서가 일관돼야 한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 n log n · 공간 n
- 선행 [정수 점·벡터·내적·외적·CCW](#point_int), [비교 정렬](#sort) · 필요 기능 점, 넓은곱, 비교
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="area_int"></a>

#### 정수 신발끈 넓이 · 2A.6 · 4

이어지는 꼭짓점의 외적을 합해 부호 있는 넓이의 두 배를 얻는다. 닫는 변을 포함한다. 자기 교차의 대수적 넓이와 실제 영역을 구분한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 n · 공간 1
- 선행 [정수 점·벡터·내적·외적·CCW](#point_int) · 필요 기능 점, 넓은곱
- BOJ [2166](https://www.acmicpc.net/problem/2166) · 직접 구현 [직접](../solutions/boj/2166/manual.ez) · 제공 기능 [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="pick"></a>

#### 픽의 정리 · 2A.6.1 · 4

격자 변의 좌표차 최대공약수를 합한 경계점 수 B와 두 배 넓이로 내부점 수를 구한다. 단순 격자 다각형에서 2I=2A−B+2를 쓴다. 구멍이 없어야 한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 n log U · 공간 1
- 선행 [정수 신발끈 넓이](#area_int), [최대공약수](#gcd) · 필요 기능 점, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="polygon_int"></a>

#### 정수 다각형 포함 · 2A.7 · 4

변 위의 점은 따로 반환하고 반직선 교차 횟수의 홀짝으로 안팎을 나눈다. 단순 다각형에서 꼭짓점을 두 번 세지 않도록 한쪽 끝을 제외한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 n · 공간 1
- 선행 [정수 선분 교차](#segment_int) · 필요 기능 점, 넓은곱
- BOJ [1688](https://www.acmicpc.net/problem/1688) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="convex_contains"></a>

#### 볼록 다각형 포함 · 2A.7.1 · 4

첫 꼭짓점에서 본 부채꼴을 이진 탐색하고 해당 변의 방향을 본다. 반시계 순서의 엄격한 볼록 다각형이다. 꼭짓점이 3개 미만인 경우를 분리한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 log n · 공간 1
- 선행 [파라메트릭 서치](#parametric_search), [정수 점·벡터·내적·외적·CCW](#point_int), [정수 볼록 껍질](#hull_int) · 필요 기능 점, 넓은곱
- BOJ [20670](https://www.acmicpc.net/problem/20670) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="calipers"></a>

#### 회전하는 캘리퍼스·지름 · 2A.8 · 4

평행 지지선의 접점을 전진시키며 최대 제곱거리를 찾는다. 반시계 엄격 볼록 껍질에서 평행 변의 양 끝을 검사한다. 공선은 두 끝점으로 압축한다. 거리 제곱과 외적이 int여야 한다.

- 상태 TESTED
- 대조 예제 [polygon](../examples/m14/polygon.ez) · [독립 정답기](../tests/m14/polygon.py)
- 시간 껍질 이후 n · 공간 1
- 선행 [정수 볼록 껍질](#hull_int) · 필요 기능 점, 넓은곱
- BOJ [10254](https://www.acmicpc.net/problem/10254) · 직접 구현 [직접](../solutions/boj/10254/manual.ez) · 제공 기능 [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) · 검사 [독립 대조](../tests/m14/polygon.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-ranges"></a>

### ez.ranges

<a id="sparse_table"></a>

#### 희소 테이블 · 3.2 · 5

거듭제곱 길이의 요약 둘로 정적 구간을 덮는다. 겹치는 구간에는 결합법칙과 멱등성이 필요하다. 합에는 쓸 수 없다.

- 상태 TESTED
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
- 시간 구축 n log n, 질의 1 · 공간 n log n
- 선행 없음 · 필요 기능 다차원배열, 비트, 결합함수
- BOJ [10868](https://www.acmicpc.net/problem/10868) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="fenwick"></a>

#### Fenwick Tree · 3.3 · 5

최하위 비트에 따른 블록 합을 유지한다. 점 덧셈과 접두·구간 합을 처리한다. ez는 임의 하한과 반열린 구간을 사용한다. 논리 원소와 블록 합이 모두 표현 가능해야 한다.

- 상태 TESTED
- 이전 API [fenwick[D] · add, prefix, query](../compiler/ps_runtime.hpp) · [예제](../solutions/boj/16975/library.ez)
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
직접 구현 범위 · 차분에 두 번 점 갱신해 닫힌 구간에 더한다. 한 점의 값은 원래 값과 차분 접두 합의 합이다.

- 시간 영 초기화 n, 점 추가와 구간 합 log(n+1) · 공간 n
- 선행 없음 · 필요 기능 배열, 인덱스
- BOJ [2042](https://www.acmicpc.net/problem/2042) [16975](https://www.acmicpc.net/problem/16975) · 직접 구현 [직접](../solutions/boj/16975/manual.ez) · 제공 기능 [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [측정](../benchmarks/results/m4-paired-gcc.json)

<a id="fenwick_kth"></a>

#### Fenwick 누적 순위 탐색 · 3.3 · 5

가장 높은 비트부터 누적 합이 목표 미만인 접두 길이를 확장한다. 빈도는 음이 아니며 순위가 1부터 전체 합 이내여야 한다. M4의 prefix와 별도다.

- 상태 TESTED
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
- 시간 log n · 공간 추가 1
- 선행 [Fenwick Tree](#fenwick) · 필요 기능 배열, 비트
- BOJ [2243](https://www.acmicpc.net/problem/2243) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="segment_tree"></a>

#### 반복형 세그먼트 트리 · 3.4 · 6

점 대입 뒤 조상의 합을 갱신하고 구간의 좌우 경계에서 선택한 노드들의 합을 구한다. 순수 모듈은 덧셈, 항등원 0을 쓴다. 사용자 결합 규칙은 내장 세그먼트 트리에서 지정한다.

- 상태 TESTED
- 이전 API [segtree[D] · set, query, using merge](../compiler/ps_runtime.hpp) · [예제](../solutions/boj/2042/library.ez)
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
직접 구현 범위 · 점 대입과 닫힌 구간 합을 처리한다. 잎은 n부터 놓고 합은 64비트 모듈러 연산으로 유지한다.

- 시간 구축 n, 연산 log n · 공간 n
- 선행 없음 · 필요 기능 배열, 결합함수
- BOJ [2042](https://www.acmicpc.net/problem/2042) [10868](https://www.acmicpc.net/problem/10868) · 직접 구현 [직접](../solutions/boj/2042/manual.ez) · 제공 기능 [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [측정](../benchmarks/results/m4-paired-gcc.json)

<a id="merge_sort_tree"></a>

#### 머지 소트 트리 · 3.4.2 · 6

각 구간의 정렬 목록에서 임계값 미만인 수를 세어 합친다. 정적 원소만 대상으로 한다. 같은 값의 포함 여부를 확인한다.

- 상태 TESTED
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
- 시간 구축 n log n, 질의 log² n · 공간 n log n
- 선행 [반복형 세그먼트 트리](#segment_tree), [첫 이상 위치](#lower_bound) · 필요 기능 중첩배열, 정렬
- BOJ [13537](https://www.acmicpc.net/problem/13537) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="sqrt_decomposition"></a>

#### 제곱근 분할 · 3.7.1 · 9

완전 블록은 요약값, 양 끝의 조각은 원소를 직접 읽는다. 요약 병합은 상수 시간으로 가정한다. 마지막 짧은 블록과 갱신 비용을 확인한다.

- 상태 TESTED
- 대조 예제 [ranges](../examples/m14/ranges.ez) · [독립 정답기](../tests/m14/ranges.py)
- 시간 질의 B+n/B · 공간 n
- 선행 없음 · 필요 기능 배열, 인덱스
- BOJ [14504](https://www.acmicpc.net/problem/14504) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) · 검사 [독립 대조](../tests/m14/ranges.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-rooted"></a>

### ez.rooted

<a id="tree_bfs"></a>

#### 루트 트리 BFS와 부모·깊이·부분 크기 · 5.1 · 12

부모·자식·간선 순서를 저장해 깊이를 얻고 역순 누적으로 부분 크기를 구한다. 단일 연결 무사이클 트리다. 루트의 부모와 크기 1인 트리를 분리한다.

- 상태 TESTED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
직접 구현 범위 · BFS로 부모와 방문 순서를 정하고 부분 트리 크기를 구한다. 깊이 표는 만들지 않는다.

- 시간 n · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [큐](#queue) · 필요 기능 배열, 간선ID
- BOJ [11725](https://www.acmicpc.net/problem/11725) [15681](https://www.acmicpc.net/problem/15681) · 직접 구현 [직접](../solutions/boj/15681/manual.ez) · 제공 기능 [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="tree_dfs"></a>

#### 트리 DFS 전위 순회 · 5.1.1 · 12

부모를 제외한 이웃을 스택에 넣어 부분 트리가 연속인 방문열을 얻는다. 트리 전용이다. 일반 그래프에서 부모만 건너뛰면 재방문한다.

- 상태 TESTED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
직접 구현 범위 · 부모를 제외하고 명시적 스택으로 순회해 각 정점의 부모를 출력한다.

- 시간 n · 공간 n
- 선행 [압축 인접 배열 CSR](#csr), [스택](#stack) · 필요 기능 배열, 간선ID
- BOJ [15681](https://www.acmicpc.net/problem/15681) [11725](https://www.acmicpc.net/problem/11725) · 직접 구현 [직접](../solutions/boj/11725/manual.ez) · 제공 기능 [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="tree_dp"></a>

#### 트리 DP · 5.1.2 · 12

처음 루트의 거리 합에서 자식 쪽으로 내려갈 때 그 자식의 부분 트리 크기만큼 빼고 나머지 정점 수만큼 더한다. 무향 트리에서 모든 간선의 길이를 1로 센다. 최대 독립 집합의 직접 풀이와 별개의 점화식이다.

- 상태 TESTED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
직접 구현 범위 · 양수 가중치 트리의 독립 집합 최대 합을 구한다. 부모의 선택 여부에 따라 자식의 두 상태를 병합한다.

- 시간 정점·간선당 상수면 n · 공간 n
- 선행 [루트 트리 BFS와 부모·깊이·부분 크기](#tree_bfs) · 필요 기능 배열, 간선ID
- BOJ [1949](https://www.acmicpc.net/problem/1949) [2533](https://www.acmicpc.net/problem/2533) · 직접 구현 [직접](../solutions/boj/1949/manual.ez) · 제공 기능 [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="euler_tree"></a>

#### 오일러 순회로 부분 트리 평탄화 · 5.3 · 12

전위 방문 번호와 부분 크기로 한 정점 아래를 연속 구간으로 나타낸다. 닫힌 끝과 반열린 끝을 혼용하지 않는다. 간선을 모두 쓰는 오일러 경로와 구별한다.

- 상태 TESTED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
- 시간 n · 공간 n
- 선행 [트리 DFS 전위 순회](#tree_dfs) · 필요 기능 배열, 간선ID
- BOJ [14268](https://www.acmicpc.net/problem/14268) [17429](https://www.acmicpc.net/problem/17429) · 직접 구현 [직접](../solutions/boj/17429/manual.ez) · 제공 기능 [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="hld"></a>

#### 무거운 경로 분할 HLD · 5.4 · 12–13

무거운 자식과 같은 사슬에 정점을 배치한다. 루트 경로에서 가벼운 간선은 로그 개 이하이다. 가장 큰 자식의 위치를 연속 배치한다. 부모와 사슬 머리로 LCA를 찾는다. 구간 자료구조는 호출자가 결합한다.

- 상태 TESTED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
직접 구현 범위 · 간선 값을 더 깊은 정점에 붙여 갱신한다. 경로 최댓값을 찾을 때 공통 조상의 자리는 뺀다.

- 시간 구축 n, 공통 조상 질의 log n · 공간 n
- 선행 [루트 트리 BFS와 부모·깊이·부분 크기](#tree_bfs), [반복형 세그먼트 트리](#segment_tree) · 필요 기능 배열, 간선ID
- BOJ [13510](https://www.acmicpc.net/problem/13510) · 직접 구현 [직접](../solutions/boj/13510/manual.ez) · 제공 기능 [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="tree_center"></a>

#### 트리 중심 · 5.6 · 13

잎을 한 층씩 제거하여 이심도가 최소인 한두 정점을 얻는다. 무가중치 트리다. 센트로이드와 일반적으로 다르다.

- 상태 TESTED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
- 시간 n · 공간 n
- 선행 [압축 인접 배열 CSR](#csr) · 필요 기능 배열, 간선ID
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="prufer"></a>

#### 케일리 공식과 프뤼퍼 수열 · 5.7 · 13

라벨 트리를 n−2개 이웃 번호로 바꾸고 출현 수로 차수를 구한다. 전체 수는 n^(n−2)이다. 정점이 둘 이상이다. 항상 가장 작은 잎을 꺼내며 정점이 둘이면 수열이 빈다.

- 상태 TESTED
- 대조 예제 [trees](../examples/m14/trees.ez) · [독립 정답기](../tests/m14/trees.py)
- 시간 부호화·복호화 n log n · 공간 n
- 선행 [우선순위 큐](#priority_queue) · 필요 기능 배열, 간선ID
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) · 검사 [독립 대조](../tests/m14/trees.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-textindex"></a>

### ez.textindex

<a id="lcs"></a>

#### 최장 공통 부분 수열과 복원 · 6.4 · 13

두 접두 길이별 답을 만들고 표를 역추적해 공통 수열을 얻는다. 동률에서는 첫 번째 수열의 마지막 원소부터 버린다. 결과가 비어도 된다.

- 상태 TESTED
- 이전 API [lcs_length(a, b) · 길이만 반환](../stdlib/dp.ez) · [예제](../solutions/boj/9251/library.ez)
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
- 시간 nm · 공간 nm
- 선행 없음 · 필요 기능 문자열, 다차원배열
- BOJ [9252](https://www.acmicpc.net/problem/9252) [9251](https://www.acmicpc.net/problem/9251) · 직접 구현 [직접](../solutions/boj/9252/manual.ez) · 제공 기능 [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="kmp_variant"></a>

#### 비교 규칙을 바꾼 KMP · 7.2.1 · 14

각 기호에 같은 정수 상수를 더한 일치를 인접 차 수열의 정확한 KMP로 바꾼다. 인접 차가 int에 들어야 한다. 길이 1은 모든 위치, 길이 0은 모든 경계에 대응한다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
- 시간 상수 비교 시 n+m · 공간 m+출력
- 선행 [KMP](#kmp) · 필요 기능 문자열, 비교
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="z_function"></a>

#### Z 함수 · 7.4 · 14

가장 오른쪽 일치 구간을 이용해 각 위치에서 접두사와 일치하는 길이를 계산한다. 0번째 길이의 규칙을 정한다. 빈 입력과 단일 반복 문자를 포함한다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
- 시간 n · 공간 n
- 선행 없음 · 필요 기능 문자열, 배열
- BOJ [13713](https://www.acmicpc.net/problem/13713) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="suffix_array"></a>

#### 접미사 배열 · 7.6 · 15

정수 심벌을 압축하고, 폭을 두 배씩 늘리며 두 순위를 안정적인 두 번의 계수 정렬로 갱신한다. 빈 수열도 허용한다. 시작점은 0 기준이며 수열 바깥 순위 0은 모든 실제 순위보다 작다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
직접 구현 범위 · 바이트 접미사의 순위를 두 배씩 늘리며 두 번의 안정 계수 정렬을 한다. O(n log n)에 접미사 배열과 LCP를 출력한다.

- 시간 n log(n+1) · 공간 n
- 선행 [비교 정렬](#sort) · 필요 기능 문자열, 배열, 비교
- BOJ [9248](https://www.acmicpc.net/problem/9248) · 직접 구현 [직접](../solutions/boj/9248/manual.ez) · 제공 기능 [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="kasai"></a>

#### 카사이 LCP 배열 · 7.6.1 · 15

역순위 배열을 만들고 이전 공통 접두 길이를 한 칸 줄여 이웃 접미사를 비교한다. 접미사 순위가 순열이어야 한다. 첫 접미사의 이전 LCP는 0이다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
- 시간 접미사 배열 이후 n · 공간 n
- 선행 [접미사 배열](#suffix_array) · 필요 기능 문자열, 배열
- BOJ [9248](https://www.acmicpc.net/problem/9248) · 직접 구현 [직접](../solutions/boj/9248/manual.ez) · 제공 기능 [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="distinct_substrings"></a>

#### 서로 다른 부분 문자열 수 · 7.6.2 · 15

전체 비어 있지 않은 출현 구간 수에서 인접 공통 접두 길이 합을 뺀다. 곱셈 전 넓은 정수로 바꾼다. 빈 문자열은 세지 않는다.

- 상태 TESTED
- 대조 예제 [strings](../examples/m14/strings.ez) · [독립 정답기](../tests/m14/strings.py)
직접 구현 범위 · 접미사를 모두 복사해 정렬하고 인접 LCP를 직접 센다. 정렬 포함 최악의 시간은 O(n² log n), 공간은 O(n²)이다.

- 시간 LCP 이후 n · 공간 추가 1
- 선행 [카사이 LCP 배열](#kasai) · 필요 기능 문자열, 배열
- BOJ [11478](https://www.acmicpc.net/problem/11478) · 직접 구현 [직접](../solutions/boj/11478/library.ez) · 제공 기능 [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) · 검사 [독립 대조](../tests/m14/strings.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-countmore"></a>

### ez.countmore

<a id="fibonacci_identities"></a>

#### 피보나치 합·제곱합·최대공약수·피사노 주기 · 1.2.5 · 2

연속 항의 곱으로 제곱합을, 지수의 최대공약수로 두 항의 최대공약수를 구한다. 합과 2·5·10의 거듭제곱 주기도 포함한다. 음이 아닌 첨자와 1..2000000000의 법, 밑이 2·5·10인 양의 거듭제곱 주기를 다룬다. 결과는 int에 들어야 한다.

- 상태 VERIFIED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 log(U+2), 주기 계산은 지수 e · 공간 1
- 선행 [피보나치 빠른 배가](#fibonacci), [최대공약수](#gcd) · 필요 기능 정수, 넓은곱
- BOJ [2086](https://www.acmicpc.net/problem/2086) [9471](https://www.acmicpc.net/problem/9471) [2086 추가 풀이](../solutions/extra/2086/library.ez) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="extended_gcd"></a>

#### 확장 유클리드 · 1.3 · 2

나눗셈 과정을 따라 최대공약수를 나타내는 두 정수 계수를 얻는다. 두 입력의 절댓값은 각각 10⁹ 이하다. 입력 둘이 0이면 (0,1,0)을 반환한다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 log U · 공간 1
- 선행 [최대공약수](#gcd) · 필요 기능 튜플, 넓은곱
- BOJ [14565](https://www.acmicpc.net/problem/14565) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="mod_inverse"></a>

#### 일반 법 역원 · 1.3.1 · 2

서로소이면 베주 계수를 대표 잉여로 바꾼다. 법은 1..10⁹ 범위다. 역원이 없으면 −1이다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 log m · 공간 1
- 선행 [나머지 정규화](#mod_normalize), [확장 유클리드](#extended_gcd) · 필요 기능 선택값, 넓은곱
- BOJ [14565](https://www.acmicpc.net/problem/14565) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="crt"></a>

#### 일반화 중국인의 나머지 정리 · 1.3.2 · 2

두 합동 조건의 교집합을 대표 잉여와 주기로 표현한다. 두 주기는 각각 1..10⁹ 범위다. 공통 일정이 없으면 (−1,0)을 반환한다.

- 상태 VERIFIED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 법 두 개 log U · 공간 1
- 선행 [확장 유클리드](#extended_gcd), [나머지 정규화](#mod_normalize) · 필요 기능 튜플, 선택값, 넓은곱
- BOJ [6064](https://www.acmicpc.net/problem/6064) [6064 추가 풀이](../solutions/extra/6064/library.ez) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="floor_sum"></a>

#### 일차식 내림 합 · 1.3.3 · 2

정수 부분을 먼저 더하고 나머지 격자 영역의 두 축을 바꿔 크기를 줄인다. 항 수는 0..10⁶, 법은 1..10⁶, 계수의 절댓값은 각각 10⁶ 이하다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 1+log m · 공간 1
- 선행 [나머지 정규화](#mod_normalize) · 필요 기능 넓은곱, 내림나눗셈
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="linear_sieve"></a>

#### 선형 체와 최소 소인수·φ·μ 표 · 1.4 · 2

각 합성수에 처음 기여하는 소수를 이용해 세 표를 동시에 채운다. 1의 함수값과 n=0의 배열 크기, 곱셈의 범위를 검사한다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 n · 공간 n
- 선행 없음 · 필요 기능 배열, 정수
- BOJ [1929](https://www.acmicpc.net/problem/1929) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="mobius"></a>

#### 뫼비우스 반전과 디리클레 합성곱 · 1.4.1 · 2

약수에 대한 누계를 반전한다. 일·항등·단위원 함수 및 약수 개수·약수 합·φ의 관계를 이용한다. 1에서의 값과 합성곱 항등원을 구별한다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
직접 구현 범위 · 제곱 인수의 포함·배제에 쓸 뫼비우스 값을 체로 구한다. 이진 탐색마다 제곱수의 배수 개수를 가중 합산한다.

- 시간 표 계산 n log n · 공간 n
- 선행 [선형 체와 최소 소인수·φ·μ 표](#linear_sieve) · 필요 기능 배열, 정수
- BOJ [8464](https://www.acmicpc.net/problem/8464) · 직접 구현 [직접](../solutions/boj/8464/manual.ez) · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="coprime_pairs"></a>

#### 서로소 쌍의 수 · 1.4.1 · 2

두 좌표의 공약수마다 배수 쌍 수를 세고 μ로 가중한다. A,B는 양수이며 n=min(A,B)까지 μ의 접두 합이 필요하다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 표 이후 √A+√B · 공간 n
- 선행 [뫼비우스 반전과 디리클레 합성곱](#mobius), [몫 구간 분할](#quotient_blocks) · 필요 기능 배열, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="quotient_blocks"></a>

#### 몫 구간 분할 · 1.4.1 · 2

같은 정수 몫이 나오는 분모의 연속 구간을 한 번에 처리한다. 1부터 n까지만 나눈다. 마지막 구간의 다음 좌표에 유의한다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 √n · 공간 1
- 선행 없음 · 필요 기능 정수, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="dujiao"></a>

#### 두자오 체 · 1.4.1 · 2

합성곱 누계와 작은 몫의 캐시를 이용해 큰 인수의 누계를 계산한다. 0..10⁸ 안에서 두 누계를 계산한다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
- 시간 n^(2/3) · 공간 n^(2/3)
- 선행 [몫 구간 분할](#quotient_blocks), [뫼비우스 반전과 디리클레 합성곱](#mobius) · 필요 기능 재귀, 캐시, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="totient_single"></a>

#### 오일러 φ 단일값 · 1.5.2 · 2

주어진 약수 정보로 단일 n의 서로소 개수를 계산한다. 양의 n에 대해 중복을 제거한 소수 목록이 입력이다. 목록을 구하는 비용은 제외한다.

- 상태 TESTED
- 대조 예제 [countmore](../examples/m14/countmore.ez) · [독립 정답기](../tests/m14/countmore.py)
직접 구현 범위 · 소인수를 직접 나눠 찾으며 각 소수에 한 번씩 φ 공식을 적용한다. 인수분해를 포함한 시간은 O(√n)이다.

- 시간 주어진 서로 다른 소수 개수 k · 공간 1
- 선행 없음 · 필요 기능 정수, 넓은곱
- BOJ [11689](https://www.acmicpc.net/problem/11689) · 직접 구현 [직접](../solutions/boj/11689/manual.ez) · 제공 기능 [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) · 검사 [독립 대조](../tests/m14/countmore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-data"></a>

### ez.data

<a id="fenwick_2d"></a>

#### 오프라인 2D Fenwick · 3.3.1 · 5–6

가로 블록별로 세로 좌표를 모아 압축하고 사각형 합에 포함배제를 적용한다. K개 갱신점의 x 좌표는 0 이상 n 미만이다. y는 부호 있는 정수다. 빈 직사각형의 합은 0이다.

- 상태 VERIFIED
- 대조 예제 [data](../examples/m14/data.ez) · [독립 정답기](../tests/m14/data.py)
- 시간 준비 n+K log n log(K+1), 연산 log n log(K+1) · 공간 n+K log n
- 선행 [좌표 압축](#compression), [Fenwick Tree](#fenwick) · 필요 기능 중첩배열, 정렬
- BOJ [11658](https://www.acmicpc.net/problem/11658) [11658 추가 풀이](../solutions/extra/11658/library.ez) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) · 검사 [독립 대조](../tests/m14/data.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="persistent_segment_tree"></a>

#### 영속 세그먼트 트리 · 3.4.4 · 7

갱신 경로만 복제해 버전별 루트에서 합을 얻고 두 버전의 빈도 차로 순위를 찾는다. 순위 탐색에는 차분 빈도가 음이 아니어야 한다. 이전 루트가 바뀌지 않는지 확인한다.

- 상태 VERIFIED
- 대조 예제 [data](../examples/m14/data.ez) · [독립 정답기](../tests/m14/data.py)
직접 구현 범위 · 정점마다 빈도 트리의 루트를 보관한다. 양 끝점과 LCA, 그 부모의 네 버전으로 경로의 k번째 값을 찾는다.

- 시간 갱신·질의 log U · 공간 q log U
- 선행 [반복형 세그먼트 트리](#segment_tree) · 필요 기능 노드풀, 재귀, 가변인자
- BOJ [7469](https://www.acmicpc.net/problem/7469) [16978](https://www.acmicpc.net/problem/16978) [13517](https://www.acmicpc.net/problem/13517) [16978 추가 풀이](../solutions/extra/16978/library.ez) · 직접 구현 [직접](../solutions/boj/13517/manual.ez) · 제공 기능 [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) · 검사 [독립 대조](../tests/m14/data.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="splay"></a>

#### 스플레이 트리·순서 통계 · 3.5 · 7–8

최근 접근한 키를 회전해 루트로 올리고 크기로 순위·선택을 처리한다. 탐색·분리·병합·삽입·삭제를 지원하는 설계다. 키 중복 정책, 빈 핸들, 자식이 한쪽만 있는 후속자, 분리 시 부모와 크기를 다시 검사한다.

- 상태 TESTED
- 대조 예제 [data](../examples/m14/data.ez) · [독립 정답기](../tests/m14/data.py)
- 시간 상각 log n · 공간 노드풀 용량
- 선행 없음 · 필요 기능 노드풀, 가변인자, 비교
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) · 검사 [독립 대조](../tests/m14/data.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="link_cut"></a>

#### 링크 컷 트리 · 3.5.2 · 8–9

선호 경로를 스플레이로 표현하고 루트 변경과 경로 노출로 연결·절단·점 갱신·경로 합을 처리한다. 사이클을 만드는 연결과 존재하지 않는 변 절단을 거부한다. 경로는 연결된 두 점에만 정의한다.

- 상태 TESTED
- 대조 예제 [data](../examples/m14/data.ez) · [독립 정답기](../tests/m14/data.py)
- 시간 상각 log n · 공간 n
- 선행 [스플레이 트리·순서 통계](#splay) · 필요 기능 노드풀, 가변인자
- BOJ [2927](https://www.acmicpc.net/problem/2927) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) · 검사 [독립 대조](../tests/m14/data.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="xor_trie"></a>

#### 이진 XOR 트라이 · 3.6 · 9

상위 비트부터 분기하며 부분 개수로 삽입·삭제·XOR 극값·임계 미만 개수를 계산한다. w비트 값만 받는다. 빈 집합·중복·없는 원소 삭제·폭 이상의 시프트를 구분한다.

- 상태 VERIFIED
- 대조 예제 [data](../examples/m14/data.ez) · [독립 정답기](../tests/m14/data.py)
직접 구현 범위 · 삽입·삭제와 XOR 최댓값을 처리한다. 임계값 미만 개수는 포함하지 않는다.

- 시간 연산 w · 공간 최대 qw
- 선행 없음 · 필요 기능 노드풀, 비트
- BOJ [16903](https://www.acmicpc.net/problem/16903) [13504 추가 풀이](../solutions/extra/13504/library.ez) · 직접 구현 [직접](../solutions/boj/16903/manual.ez) · 제공 기능 [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) · 검사 [독립 대조](../tests/m14/data.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="mo"></a>

#### 모 알고리즘 · 3.7 · 9

왼쪽 블록과 오른쪽 끝으로 질의를 재배열하고 양 끝을 이동해 원래 순서에 답을 쓴다. 정적 배열의 값이 [0,n)이며 블록 크기 B는 양수다. 구간마다 서로 다른 원소 수를 계산한다.

- 상태 VERIFIED
- 대조 예제 [data](../examples/m14/data.ez) · [독립 정답기](../tests/m14/data.py)
- 시간 q log q+n²/B+qB+n · 공간 n+q
- 선행 [비교 정렬](#sort) · 필요 기능 배열, 비교, 가변인자
- BOJ [13547](https://www.acmicpc.net/problem/13547) [13548](https://www.acmicpc.net/problem/13548) [13547 추가 풀이](../solutions/extra/13547/library.ez) · 직접 구현 [직접](../solutions/boj/13548/library.ez) · 제공 기능 [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) · 검사 [독립 대조](../tests/m14/data.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="cdq"></a>

#### CDQ 3차원 지배 개수 · 3.9 · 9

첫 좌표를 입력 순서로 고정한다. 분할한 두 절반을 y 순으로 합치면서 z의 누적 빈도를 센다. j<i와 y[j]≤y[i], z[j]≤z[i]인 원소 수를 구한다. z는 [0,n)이다. 첫 좌표 동률을 처리할 경우 먼저 순서를 정한다.

- 상태 TESTED
- 대조 예제 [data](../examples/m14/data.ez) · [독립 정답기](../tests/m14/data.py)
- 시간 n log² n · 공간 n
- 선행 [좌표 압축](#compression), [Fenwick Tree](#fenwick), [비교 정렬](#sort) · 필요 기능 튜플, 재귀, 정렬
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) · 검사 [독립 대조](../tests/m14/data.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-dialog"></a>

### ez.dialog

<a id="interactive"></a>

#### 대화형 입출력 · 0.5 · 1

모듈은 송수신 순서와 질의 예산을 관리한다. 최상위 코드의 query가 질의를 출력하고 비운 뒤 read로 응답을 읽는다. b는 총 송수신량이다. 질의 수와 조기 종료 신호를 지킨다.

- 상태 TESTED
- 이전 API [두 프로토콜의 query, answer와 후속 read](../compiler/ez2cpp.hpp) · [예제](../examples/m7/lost.ez)
- 대조 예제 [dialog](../examples/m14/dialog.ez) · [독립 정답기](../tests/m14/dialog.py)
- 시간 b · 공간 버퍼 크기
- 선행 없음 · 필요 기능 입출력, flush
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/dialog.ez) [예제](../examples/m14/sphinx.ez) · 검사 [독립 대조](../tests/m14/dialog.py) · 측정 [측정](../benchmarks/results/m7-gcc.json)

<a id="ez-plane"></a>

### ez.plane

<a id="point_real"></a>

#### 실수 점·벡터·내적·외적·CCW · 2B.1 · 4

실수 좌표의 차와 외적의 부호로 방향을 판정한다. 길이·면적의 오차 단위가 다르다. 근사 동등성을 정렬에 쓰지 않는다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 1 · 공간 1
- 선행 없음 · 필요 기능 점, 실수, 허용오차
- BOJ [11758](https://www.acmicpc.net/problem/11758) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="segment_real"></a>

#### 실수 선분 교차 · 2B.2 · 4

방향과 경계 상자 양쪽에 오차를 반영해 교차를 판정한다. 거의 평행인 선, 매우 짧은 선분과 접점을 따로 검증한다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 1 · 공간 1
- 선행 [실수 점·벡터·내적·외적·CCW](#point_real) · 필요 기능 점, 실수, 허용오차
- BOJ [17387](https://www.acmicpc.net/problem/17387) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="line_real"></a>

#### 실수 직선 교점 · 2B.3 · 4

방향 벡터의 외적 비로 한 직선 위 위치를 계산한다. 퇴화 직선과 평행선을 거부하고 작은 분모의 오차 증폭을 검사한다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 1 · 공간 1
- 선행 [실수 점·벡터·내적·외적·CCW](#point_real) · 필요 기능 점, 실수, 허용오차
- BOJ [20149](https://www.acmicpc.net/problem/20149) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="angle_real"></a>

#### 실수 극각 정렬 · 2B.4 · 4

영벡터·팔분면·작은 좌표 절댓값을 큰 값으로 나눈 비·큰 좌표 절댓값을 차례로 비교한다. 비교 키는 유한해야 한다. 근사 동등성은 쓰지 않는다. 반올림 후 비가 같은 방향이 생길 수 있다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 n log n · 공간 n
- 선행 [실수 점·벡터·내적·외적·CCW](#point_real), [비교 정렬](#sort) · 필요 기능 점, 실수, 허용오차
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="hull_real"></a>

#### 실수 볼록 껍질 · 2B.5 · 4

사전식 정렬 뒤 두 방향으로 껍질을 구성한다. 입력이 같은 점만 병합한다. 유한한 f64에서 외적 반올림이 부호를 바꾸지 않는 크기와 간격을 사용한다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 n log n · 공간 n
- 선행 [실수 점·벡터·내적·외적·CCW](#point_real), [비교 정렬](#sort) · 필요 기능 점, 실수, 허용오차
- BOJ [1708](https://www.acmicpc.net/problem/1708) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="area_real"></a>

#### 실수 다각형 넓이 · 2B.6 · 4

각 변이 만드는 부호 있는 삼각형의 두 배 넓이를 누적한다. 큰 좌표에서 작은 영역을 빼는 소거 오차를 검사한다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 n · 공간 1
- 선행 [실수 점·벡터·내적·외적·CCW](#point_real) · 필요 기능 점, 실수, 허용오차
- BOJ [2166](https://www.acmicpc.net/problem/2166) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="polygon_cut"></a>

#### 볼록 다각형 자르기 · 2B.7 · 4

지정 방향의 왼쪽과 경계를 유지하고 경계를 건너는 변에 교점을 넣는다. 반시계 또는 시계 순서의 볼록 다각형을 닫힌 반평면으로 자른다. 같은 좌표의 연속 교점을 합친다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 n · 공간 n
- 선행 [실수 직선 교점](#line_real) · 필요 기능 점, 실수, 허용오차
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="half_plane"></a>

#### 반평면 교집합 · 2B.8 · 4–5

사용자가 지정한 바깥 정사각형에서 시작해 왼쪽 반평면으로 하나씩 잘라 교집합을 만든다. 유계 교집합 전체를 포함하는 상자를 준다. 상자가 작으면 그 내부만 반환한다. 빈 결과와 면적 0인 결과를 구분한다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 n² · 공간 n
- 선행 [실수 직선 교점](#line_real), [실수 극각 정렬](#angle_real), [덱](#deque) · 필요 기능 점, 실수, 허용오차
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="min_circle"></a>

#### 최소 외접원 · 2B.9 · 5

입력 순서대로 경계 밖의 점을 포함하도록 지지점 세 개까지 갱신한다. 모든 점을 다시 확인해 제곱반지름을 보정한다. 빈 집합은 빈 벡터로 돌려준다. 허용 오차는 제곱거리 단위다. 근접 공선에서 오차가 커질 수 있다.

- 상태 TESTED
- 대조 예제 [plane](../examples/m14/plane.ez) · [독립 정답기](../tests/m14/plane.py)
- 시간 최악 n³ · 공간 출력 제외 1
- 선행 [균등 정수·셔플](#random), [실수 점·벡터·내적·외적·CCW](#point_real) · 필요 기능 점, 실수, 허용오차
- BOJ [13708](https://www.acmicpc.net/problem/13708) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) · 검사 [독립 대조](../tests/m14/plane.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-residues"></a>

### ez.residues

<a id="mod_field"></a>

#### 소수 법 원소와 사칙연산 · 1.2 · 1

같은 소수 p의 잉여류끼리 계산하고 역원으로 나눈다. 2 이상 3037000500 이하인 같은 소수 법 p를 명시한다. 소수 여부는 호출자가 보장한다. 나누는 값은 p의 배수일 수 없다.

- 상태 VERIFIED
- 대조 예제 [residues](../examples/m14/residues.ez) · [독립 정답기](../tests/m14/residues.py)
- 시간 사칙 중 나눗셈 log p, 나머지 1 · 공간 1
- 선행 [나머지 정규화](#mod_normalize), [모듈러 거듭제곱](#mod_pow) · 필요 기능 값타입, 정적매개변수, 넓은곱
- BOJ [11401](https://www.acmicpc.net/problem/11401) [13172 추가 풀이](../solutions/extra/13172/library.ez) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/residues.ez) [예제](../examples/m14/residues.ez) · 검사 [독립 대조](../tests/m14/residues.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="poly_garner"></a>

#### 세 법을 이용한 임의 법 곱 · 1.7.2 · 3

세 나머지에서 계수의 혼합 기수 표현을 구해 원하는 법으로 줄인다. 법은 1 이상 2147483647 이하다. 출력 길이는 최대 2²¹이고 입력을 주어진 법으로 먼저 환원한다.

- 상태 TESTED
- 대조 예제 [residues](../examples/m14/residues.ez) · [독립 정답기](../tests/m14/residues.py)
- 시간 L log L · 공간 L
- 선행 [NTT 다항식 곱](#poly_ntt), [일반화 중국인의 나머지 정리](#crt) · 필요 기능 배열, 넓은곱
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/residues.ez) [예제](../examples/m14/residues.ez) · 검사 [독립 대조](../tests/m14/residues.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-spectrum"></a>

### ez.spectrum

<a id="fft"></a>

#### 복소 FFT · 1.8 · 3

복소 단위근과 짝홀 분해로 순방향·역방향 변환을 수행한다. f64 실수부와 허수부 길이는 같은 양의 2의 거듭제곱이다. 역변환은 길이로 나누며 부동소수점 오차가 남는다.

- 상태 TESTED
- 대조 예제 [spectrum](../examples/m14/spectrum.ez) · [독립 정답기](../tests/m14/spectrum.py)
- 시간 n log n · 공간 제자리 1
- 선행 없음 · 필요 기능 배열, 실수, 복소수
- BOJ [1067](https://www.acmicpc.net/problem/1067) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/spectrum.ez) [예제](../examples/m14/spectrum.ez) · 검사 [독립 대조](../tests/m14/spectrum.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="poly_fft"></a>

#### FFT 정수 다항식 곱 · 1.8.1 · 3

변환한 표본의 곱에서 정수 계수를 복원한다. 오차가 반 단위 미만이라는 근거가 필요하다. 특정 계수 크기만으로 보장하지 않는다.

- 상태 TESTED
- 대조 예제 [spectrum](../examples/m14/spectrum.ez) · [독립 정답기](../tests/m14/spectrum.py)
- 시간 L log L · 공간 L
- 선행 [복소 FFT](#fft) · 필요 기능 배열, 실수, 복소수
- BOJ [1067](https://www.acmicpc.net/problem/1067) [13277](https://www.acmicpc.net/problem/13277) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/spectrum.ez) [예제](../examples/m14/spectrum.ez) · 검사 [독립 대조](../tests/m14/spectrum.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-toolbox"></a>

### ez.toolbox

<a id="types"></a>

#### 정수·실수·인덱스 · 기본 · 1

고정폭 정수와 실수는 언어 타입이다. 공개 모듈은 i128·u128을 int로 옮기거나 인덱스로 사용할 때 성공 여부와 값을 함께 반환한다. 인덱스 0과 미존재를 구분한다. 언어의 각 정수 폭과 실수 타입을 검사하되 실수의 표현 정밀도는 대상별로 다르다.

- 상태 TESTED
- 이전 API [int(i64), bool과 명목 인덱스](../compiler/types.hpp) · [예제](../examples/negative_domain.ez)
- 대조 예제 [toolbox](../examples/m14/toolbox.ez) · [독립 정답기](../tests/m14/toolbox.py)
- 시간 1 · 공간 1
- 선행 없음 · 필요 기능 고정폭정수, 실수, 선택값
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) · 검사 [독립 대조](../tests/m14/toolbox.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="random"></a>

#### 균등 정수·셔플 · 0.1 · 1

정해진 범위에서 한 값 또는 임의 순열을 얻는다. 상태는 1..2147483646, 상한은 1..2147483646이다. 0부터 상한 미만까지 뽑는다. 재현 가능한 의사 난수이며 독립성은 보장하지 않는다.

- 상태 TESTED
- 대조 예제 [toolbox](../examples/m14/toolbox.ez) · [독립 정답기](../tests/m14/toolbox.py)
- 시간 기대 1, 셔플 n · 공간 1
- 선행 없음 · 필요 기능 난수, 시드
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) · 검사 [독립 대조](../tests/m14/toolbox.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="fast_input"></a>

#### SWAR 정수 입력 · 0.4 · 1

입력 바이트를 묶어 숫자 구간을 판별하고 정수로 누적한다. 최상위 코드가 준비한 정수 바이트 배열을 받는다. EOF·잘못된 토큰·범위 초과를 나눠 반환하며 부호만 있는 입력은 잘못된 토큰이다.

- 상태 TESTED
- 대조 예제 [toolbox](../examples/m14/toolbox.ez) · [독립 정답기](../tests/m14/toolbox.py)
- 시간 n · 공간 n
- 선행 없음 · 필요 기능 바이트, 버퍼, 비트, EOF
- BOJ [15552](https://www.acmicpc.net/problem/15552) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) · 검사 [독립 대조](../tests/m14/toolbox.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="rolling_hash"></a>

#### 두 법 문자열 롤링 해시 · 7.3 · 14

접두 다항식과 거듭제곱을 저장해 구간의 두 지문을 얻는다. 0..255 바이트에 고정 밑 257을 사용한다. 같은 값이 나와도 정확한 일치 여부는 실제 바이트를 비교한다.

- 상태 TESTED
- 대조 예제 [toolbox](../examples/m14/toolbox.ez) · [독립 정답기](../tests/m14/toolbox.py)
- 시간 전처리 n, 질의 1 · 공간 n
- 선행 없음 · 필요 기능 문자열, 배열, 넓은곱
- BOJ [15829](https://www.acmicpc.net/problem/15829) · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) · 검사 [독립 대조](../tests/m14/toolbox.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-treemore"></a>

### ez.treemore

<a id="small_to_large"></a>

#### 작은 집합부터 합치기·일괄 오프셋 · 5.1.3 · 12

크기가 작은 쪽의 원소만 옮기고 전체 덧셈은 집합별 보정량으로 보관한다. 원소의 번호로 소속을 구분한다. 같은 값을 가진 원소도 보존한다.

- 상태 TESTED
- 대조 예제 [treemore](../examples/m14/treemore.ez) · [독립 정답기](../tests/m14/treemore.py)
- 시간 한 번 min(x,y), 전체 n log n · 공간 n
- 선행 [루트 트리 BFS와 부모·깊이·부분 크기](#tree_bfs) · 필요 기능 맵, 이동, 가변인자
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) · 검사 [독립 대조](../tests/m14/treemore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="centroid"></a>

#### 센트로이드 분할 · 5.5 · 13

제거 후 남는 최대 성분이 절반 이하인 정점을 선택해 성분마다 반복한다. 이미 제거한 노드는 크기에 넣지 않는다. 각 하위 성분의 크기를 다시 산출한다.

- 상태 TESTED
- 대조 예제 [treemore](../examples/m14/treemore.ez) · [독립 정답기](../tests/m14/treemore.py)
직접 구현 범위 · 센트로이드 조상과 거리 표를 추가해 색을 바꿀 때 가장 가까운 흰 정점까지 질의한다. 추가 공간은 O(n log n)이다.

- 시간 n log n · 공간 n
- 선행 [압축 인접 배열 CSR](#csr) · 필요 기능 배열, 간선ID
- BOJ [13514](https://www.acmicpc.net/problem/13514) · 직접 구현 [직접](../solutions/boj/13514/manual.ez) · 제공 기능 [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) · 검사 [독립 대조](../tests/m14/treemore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="tree_isomorphism"></a>

#### AHU 트리 동형 · 5.6.1 · 13

자식 모양 번호의 정렬열을 같은 사전에 등록해 중심을 루트로 한 모양을 비교한다. 중심이 둘이면 대응 양쪽을 확인한다. 라벨·가중치 없는 트리 기준이다.

- 상태 TESTED
- 대조 예제 [treemore](../examples/m14/treemore.ez) · [독립 정답기](../tests/m14/treemore.py)
- 시간 정렬·균형 사전 n log n · 공간 n
- 선행 [트리 중심](#tree_center), [루트 트리 BFS와 부모·깊이·부분 크기](#tree_bfs) · 필요 기능 정렬, 맵, 중첩배열
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) · 검사 [독립 대조](../tests/m14/treemore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="forest_counts"></a>

#### 포리스트의 연결과 지정 루트 세기 · 5.7 · 13

크기 sᵢ인 c개 성분의 연결 수는 n^(c−2)∏sᵢ, 지정 k개 루트를 가진 숲은 k·n^(n−k−1)이다. 라벨 있는 정점과 지정한 루트를 다룬다. c=1과 k=n의 답은 1이며 법은 1..3037000500이다.

- 상태 TESTED
- 대조 예제 [treemore](../examples/m14/treemore.ez) · [독립 정답기](../tests/m14/treemore.py)
- 시간 단위 곱 기준 c+log n · 공간 추가 1
- 선행 없음 · 필요 기능 넓은곱, 큰정수
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) · 검사 [독립 대조](../tests/m14/treemore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="matrix_tree"></a>

#### 키르히호프 행렬 트리 정리 · 5.7 · 13

가중 라플라시안의 같은 행·열 하나를 지운 행렬식으로 신장 트리 가중치 합을 얻는다. 무향 가중 그래프에서 2..3037000500 범위의 소수 법 p로 계산한다. 비연결·평행 간선과 음의 가중치를 허용한다.

- 상태 TESTED
- 대조 예제 [treemore](../examples/m14/treemore.ez) · [독립 정답기](../tests/m14/treemore.py)
- 시간 m+n³+n log p · 공간 n²
- 선행 [행렬과 행렬 곱](#matrix) · 필요 기능 다차원배열, 정확연산
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) · 검사 [독립 대조](../tests/m14/treemore.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="ez-advanced"></a>

### ez.advanced

<a id="segment_beats"></a>

#### Segment Tree Beats · 3.4.3 · 6–7

두 극값과 다음 극값·개수를 저장해 상한·하한·덧셈을 적용하고 합과 극값을 얻는다. 센티널과 다른 값만 허용한다. 원소 절댓값은 4×10¹⁸ 미만이고 중간 계산이 int에 들어야 한다.

- 상태 VERIFIED
- 이전 API [beats_build, beats_cap, beats_sum](../stdlib/data.ez) · [예제](../examples/m14/data.ez)
- 대조 예제 [advanced](../examples/m14/advanced.ez) · [독립 정답기](../tests/m14/advanced.py)
- 시간 상각 log² n · 공간 n
- 선행 [지연 전파 세그먼트 트리](#lazy_segment_tree) · 필요 기능 값타입, 재귀, 가변인자
- BOJ [17474](https://www.acmicpc.net/problem/17474) [17474 추가 풀이](../solutions/extra/17474/library.ez) · 직접 구현 [직접](../solutions/boj/17474/manual.ez) · 제공 기능 [ez 모듈](../stdlib/advanced.ez) [예제](../examples/m14/advanced.ez) · 검사 [독립 대조](../tests/m14/advanced.py) · 측정 [묶음](M14_LIBRARY.md#measurements)

<a id="treap"></a>

#### 암시적 트립 · 3.5.1 · 8

위치로 분리하고 임의 우선순위로 합쳐 삽입·삭제·구간 덧셈·뒤집기·합을 처리한다. 반열린 구간과 0 기반 순위를 사용한다. 삭제한 노드는 풀에 돌려주며 저장할 최대 원소 수를 미리 지정한다.

- 상태 TESTED
- 이전 API [treap_insert, treap_at](../stdlib/data.ez) · [예제](../examples/m14/data.ez)
- 대조 예제 [advanced](../examples/m14/advanced.ez) · [독립 정답기](../tests/m14/advanced.py)
- 시간 기대 log n, 최악 n · 공간 노드풀 용량
- 선행 [균등 정수·셔플](#random) · 필요 기능 노드풀, 재귀, 난수
- BOJ 미정 · 직접 구현 — · 제공 기능 [ez 모듈](../stdlib/advanced.ez) [예제](../examples/m14/advanced.ez) · 검사 [독립 대조](../tests/m14/advanced.py) · 측정 [묶음](M14_LIBRARY.md#measurements)
