# 분석과 실행 비용의 구분

## 합성된 호출 경로

[크기를 전달하는 예제](../examples/functions/adapters.ez)는 정수 i에 대해 2i+1을 만든 뒤
0이 될 때까지 2로 나눈다. 반복 횟수의 상계는 각 호출에서 O(log N), 전체에서 O(N log N)이다.
함수 인자가 다른 호출의 결과일 때 반환문 한 개로 구성된 int 함수의 매개변수에 절댓값 상계를 대입한다.
덧셈·뺄셈에는 크기의 합, 곱셈에는 크기의 곱을 쓴다. 이 값은 실제 연산의 오버플로 검사를 대체하지 않는다.
순환, 여러 문장, 상한 없는 인자, 32단계 또는 크기 식 방문 10,000회 한도에서는 미확인으로 돌린다.

`ezc plan FILE --json`의 `composition.calls`는 호출 지점 단위로 호출자·피호출자·행·열과
한 번의 본문 비용을 보인다. 인자 평가는 호출자에 포함하며 행들을 더하지 않는다. 재귀가 상위 점화식에
포함된 간선의 per_invocation은 null이다. 128행에서 잘리면 truncated를 설정한다.
이 목록은 분석기가 방문한 직접 호출에 한정된다. 자료구조 내부의 임의 연산이나 종료 시 복원은 별도의
상계를 증명하지 못하면 전체를 UNKNOWN으로 유지한다.

[반복 탐색 예제](../examples/algorithm/membership.ez)는 N회 순회하며 매번 최대 M개를 검사한다. [다변수 분석](MULTIVARIATE.md)은 전체 시간 상계를 O(N·M)으로 설명하고 7행에서 탐색 비용 후보를 알린다. N log N 목표는 M과 N의 관계를 모르므로 UNKNOWN으로 표시한다.

## 목표와 판정

[구간 합](../examples/algorithm/range.ez)의 cost update log, cost query log, cost space linear는 인스턴스 크기 N에 대한 최악 연산과 상태 저장 상계를 요청한다. 최상위 cost time linear 또는 cost space constant는 아래의 제한된 프로그램 분석을 요청한다. 허용하는 증가율은 constant, log, linear, nlogn, quadratic이다. 후보마다 build도 별도로 보고한다. 버전의 갱신 수 U처럼 목표 언어로 표현할 수 없는 차원은 UNKNOWN으로 남긴다.

- PROVEN_WITHIN_BOUND는 증명한 상계로 목표를 만족한다.
- PROVEN_VIOLATION은 전체 범위를 훑는 Direct처럼 대응하는 최악 입력이 있거나 자료 표현 자체가 더 큰 저장 공간을 요구할 때만 사용한다.
- UPPER_BOUND_TOO_LOOSE는 상계가 느슨해 목표를 확인하지 못한 경우다. 더 느리다는 결론은 내리지 않는다.
- UNKNOWN은 지원하는 비교 근거가 없는 경우다. RUNTIME_MEASURED는 profile의 실제 실행 횟수에만 쓴다.

반복 안의 any 동등 비교는 순차 탐색 후보로 알린다. 데이터가 불변이며 조회가 충분히 많다면 Set이나 HashSet을 검토한다. 최악 로그 비용과 해시의 기대 비용을 분리해야 하므로 자동 교체하지 않는다. 카운터는 collection_update, collection_query를 기존 대화형 queries와 분리한다. 구조체 내부 노드 방문 횟수나 CPU 명령 수와는 다르다. 재귀 깊이, 할당량과 동적 상각·기대 비용의 범용 추론은 미지원이다.

`input_widths`는 스칼라별 보관 폭과 산술 폭을 나눈다. `ezc explain examples/problem.ez --release --opt --json`에서 0~3이 보장된 n은 i8로 저장하고 i64로 계산한다. 단일 변수의 저장 폭 절약이 프로세스 RSS 절감으로 이어진다고 추정하지 않는다. `collect`는 통과 원소 k개에 O(k) 공간, `distinct`는 서로 다른 원소 d개에 O(d) 공간을 쓰며 트리 삽입 비용이 추가된다. [측정 명령](LOCAL_CHECKS.md)은 관측 결과를 반환한다.

`ezc analyze FILE --json`, `ezc explain FILE --json`, `ezc check FILE --explain`은 동일한 분석 경로를 사용한다. `dp`는 M8 선택 기록이다. `aggregates`는 직접 바인딩된 반복 접두 집계마다 위치, 요청, 선택 결과, 근거, 해당 집계의 총 시간과 추가 공간을 제공한다. `fused_loops`는 독립적 전구간 카운트를 하나의 순회로 합친 횟수다.

프로그램 전체 비용은 두 모델로 분석한다. 입력 문자열 하나의 바이트 순회 모델에서는 N이 입력 바이트 수다. [정수·배열 모델](COST_INFERENCE.md)은 독립 정수 입력에서 크기를 유도해 제한된 반복, 함수 호출과 직접 재귀, 누적 할당과 추가 공간을 추론한다. 컨테이너의 상각·기대 비용은 연산별 가정으로만 보고한다. 범위를 입증할 수 없는 차원은 UNKNOWN이다. `default_int`는 기존 int의 의미다. 실제 비용과 메모리는 [비용 계측](COST.md)과 별도 벤치마크로 확인한다. 유한 실험은 임의 크기의 실행 시간 보장이 아니다.
