# 알고리즘 구성 요소

[벽을 한 번 부술 수 있는 미로](../solutions/extra/2206/traversal.ez)에서 두 경로가 같은 칸에 도착했다. 한쪽만 벽을 부순 상태라면 남은 경로의 선택지가 다르다. 이 차이를 어디에 적을지 정하는 것이 설계의 출발점이다. 아래 이름은 설계할 때 쓰는 용어다. 대부분은 일반 타입과 함수, 모듈로 표현한다.

| 역할 | ez에서의 표현 | 확인할 조건 |
|---|---|---|
| 상태 State | `struct Player`의 `cell`과 `broken` | 다음 선택에 필요한 정보가 남는가 |
| 전이 Transition | `move(g,p,j)`로 j번째 이웃 생성 | 벽을 두 번 부수는 경로가 배제되는가 |
| 조건 Predicate | `valid(g,p)`와 `finish(g,p)` | 잘못된 위치로 배열을 읽기 전에 거르는가 |
| 관계 Relation | `state_id(g,p)`가 같은 두 상태를 같은 방문으로 취급 | 같은 키를 가진 두 상태의 미래 선택이 동등한가 |
| 순회 Traversal | [`search`](../stdlib/traversal.ez)가 이웃 수와 순번으로 탐색 | 최초 방문을 확정할 때와 다시 완화할 때를 구분하는가 |
| 후보 관리 Frontier | `Deque`의 앞·뒤 또는 `PriorityQueue`의 최솟거리 후보 | 간선 비용과 처리 순서가 맞는가 |
| 변환 Transform | `fn(T) -> U`, 람다, [함수 연결](FUNCTIONS.md) | 중간값의 부호와 폭이 충분한가 |
| 집계 Reduce | 초기값과 단계 함수, `sum`, [트리 병합](AGGREGATION.md) | 빈 구간과 연산 순서가 정의됐는가 |
| 갱신 Update | `mut` 대여, `apply`와 `compose`, [블록 복원](STATE_MANAGEMENT.md) | 두 갱신의 선후관계와 되돌릴 범위가 정확한가 |
| 전략 Strategy | [`memoize`와 `tabulate`](SCHEDULES.md), `using auto` | 필요한 선행 상태가 먼저 완성되는가 |
| 제약 Constraint | [입력 범위](CONSTRAINTS.md), 명목 좌표, 타입 제약 | 유효한 입력과 표현 가능한 값의 범위가 일치하는가 |
| 계약 Contract | [사전 검사와 불변식](CONTRACTS.md) | 검사 이후 쓰기로 근거가 무효화됐는가 |
| 합성 Composition | 타입·함수·상수 인자, `impl`, `>>`, `|>` | 타입 검사로 보장되는 부분과 따로 검증할 법칙은 무엇인가 |

## 같은 탐색 함수를 쓸 때

[격자 최단 거리](../solutions/extra/2178/traversal.ez)는 한 칸에 키 하나를 쓴다. 벽 파괴 여부를 더하면 칸 p의 두 키는 `2*p`와 `2*p+1`이다. [최대 K회](../solutions/extra/14442/traversal.ez)라면 한 칸에 K+1개, [낮과 밤](../solutions/extra/16933/traversal.ez)도 나누면 각 상태에 시간 정보가 더 필요하다. 키가 배열 범위를 벗어나면 접근 검사가 실패한다. 두 상태에 우연히 같은 유효 키를 배정한 오류는 타입 검사로 잡기 어렵다.

| 정책 | 후보 저장과 갱신 | 전제와 종료 |
|---|---|---|
| `flood` | 뒤에 넣고 앞에서 꺼낸다. 최초 방문만 채택한다. | 이동 비용 1, 첫 목표의 거리로 중단 가능 |
| `zero_one` | 0은 앞, 1은 뒤에 넣는다. 더 짧아지면 다시 넣는다. | [비용 0 또는 1](../solutions/extra/13549/traversal.ez), 오래된 후보는 건너뜀 |
| `weighted` | 우선순위 큐에서 현재 최소 거리 후보를 꺼낸다. | [비음수 가중치](../solutions/extra/1753/traversal.ez), 모든 거리가 필요하면 조기에 중단하지 않음 |

세 함수는 0부터 시작하는 방문 키, 거리의 미방문 표시 `-1`, 이웃을 번호로 열거하는 방식을 공유한다. 저장할 키의 개수가 크면 거리 배열 초기화와 공간도 그만큼 필요하다. [탐색 검사](../tests/test_traversal.py)는 독립 정답과 방문 순서를 대조한다. 사용자 정의 정책 전체의 종료성과 최단 거리까지 검증하지는 않는다.

## 집계 함수 바꾸기

다음 프로그램은 항등원을 0으로 정하고 두 원소를 더한다. 빈 구간, 두 원소, 점 갱신 뒤 전체 합이 차례로 `0 9`와 `7`로 출력된다.

```ez
import ez.aggregation

fn merge(a: int, b: int) -> int:
    return a+b

t = segment_tree(3,0)
segment_seed(t,0,4)
segment_seed(t,1,5)
segment_build(t,merge)
print segment_query(t,1,1,merge), segment_query(t,0,2,merge)
segment_set(t,1,3,merge)
print segment_query(t,0,3,merge)
```

왼쪽과 오른쪽 부분의 순서는 유지되며 묶는 순서는 달라질 수 있다. 구간 전체를 같은 의미로 읽으려면 항등원과 결합법칙이 필요하다. 뺄셈으로 바꾸면 서명은 맞아도 `(7−4)−2`와 `7−(4−2)`가 달라진다. 정수의 최종 합이 범위 안이어도 중간 합이 넘칠 수 있다. 부동소수점에서는 반올림으로 값이 달라질 수 있다.

[지연 갱신](../stdlib/aggregation.ez)은 노드 병합과 갱신 적용, 갱신 합성을 나눈다. `compose(old,new)`는 먼저 old, 다음 new를 적용한다. 3을 대입한 뒤 2를 더하면 5가 되고, 반대로 하면 3이 된다. 빈 갱신의 항등원, 두 번 적용한 결과와 합성 결과의 일치, 병합 전후 적용 결과의 일치를 각각 검사해야 한다. [구간 연산 검사](../tests/test_aggregation.py)와 [실제 풀이별 근거](COMPOSITION_CASES.md)에서 어느 조합을 확인했는지 볼 수 있다.
