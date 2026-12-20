# 연산으로 고르는 자료구조

## 일반 함수로 실행 순서 선택하기

[스케줄 모듈](SCHEDULES.md)의 tabulate는 상태 번호가 의존 순서를 따를 때 사용한다.
memoize는 필요한 상태에서 시작해 명시적 스택으로 선행 상태를 방문한다. 두 함수는 같은 후보와
선행값 콜백을 받는다. 반환한 성공 여부를 확인한 뒤 결과를 사용한다. 자동 선택기는 정적 근거가
있는 기존 DP 문법에 한정한다. 전체 상태를 방문하는 문제에서 메모이제이션의 비용도 별도로 측정한다.

구간 `[l,r)`은 원래 배열의 좌표를 쓴다. 인스턴스는 선언 시 배열을 독립 상태로 구체화한다. 원본이 바뀌어도 상태는 유지된다. 기존 서명에서 `add`는 해당 구간 전체에 값을 더하고 `set`은 한 점을 대입한다. `sum`은 빈 구간에서 0, `min`은 빈 구간에서 실행 오류다. `get`은 점 하나를 읽는다. 이 서명에서 `sum` 또는 `add`를 쓰면 상태에 `wrapping`을 명시해야 한다. 64비트 잉여류의 합과 곱을 계산하고 결과 비트를 `int`로 해석한다. 원소의 순서 비교는 부호 있는 `int` 기준이다.

[사용자 정의 본문](ALGORITHM_BODIES.md)은 호출 이름과 연산의 의미를 분리한다. 예컨대 `credit`이 현재 칸에 세 번째 인자를 더하고 `subtotal`이 같은 범위를 합하면 `wrapping` 모드에서 아래 `add`·`sum`과 같은 후보를 검사한다. 반면 이름이 `add`여도 곱셈을 하거나 순차 덧셈의 중간 오버플로를 검사해야 하면 `auto`는 `Direct`를 선택한다. `--strategy reference`는 본문을 직접 평가한다.

| 갱신과 조회 | auto | 같은 명세의 다른 선택 |
|---|---|---|
| 정적 sum | PrefixSum | SegmentTree, Direct |
| 정적 min | SparseTable | SegmentTree, Direct |
| set과 sum | Fenwick | SegmentTree, Direct |
| set과 min | SegmentTree | Direct |
| add와 get | Fenwick | Direct |
| add와 sum | TwoFenwick | LazySegmentTree, Direct |
| 정적 get, set과 get | Direct | 원소 직접 접근 |
| `versions`를 선언한 set과 sum 서명 | PersistentTree | Direct |
| 대응하는 최적화가 없는 유효한 본문 | Direct | 지정한 점·범위에서 순서대로 계산 |

차분 d에서 길이 k인 접두 합은 k 곱하기 Σd에서 Σ(i 곱하기 d)를 뺀 값이다. TwoFenwick은 두 항을 별도로 유지하며 add 한 번에 양 끝만 수정한다. LazySegmentTree는 완전히 덮인 노드에 덧셈을 남기고 부분 구간에는 교집합 길이만큼 반영한다. min의 멱등성은 SparseTable 두 블록의 겹침을 허용한다. 임의 함수의 역원이나 결합법칙을 추측하지 않는다.

[서명 예제](../examples/algorithm/range.ez)의 `using auto`를 `using Fast` 또는 `using LazySegmentTree`로 바꿀 수 있다. [본문 예제](../examples/bodies/range.ez)에서는 `ezc plan examples/bodies/range.ez --json`으로 산술 모드와 연산 분류, 각 후보의 비용·탈락 사유를 확인한다. 명시한 구현이 명세와 호환되지 않으면 컴파일 오류다. 후보는 온라인 처리가 가능한 구현을 고정 순서로 검사한다. 데이터 분포나 실측으로 최적 전략을 예측하지 않는다. DSU는 기존 명시 타입으로 유지하고 순서 통계의 자동 계획은 미지원이다.

Direct 본문의 점 연산은 O(1)이고, 칸마다 고정 길이의 정수식을 계산하는 순회는 O(N) 상계다. 같은 조회에 여러 축약을 허용하되 중첩 순회는 거부한다. [과거 버전](STATE_MANAGEMENT.md)의 Direct 비용은 변경 이력 길이에도 의존한다. [프로그램 전체 비용](COST_INFERENCE.md)의 입력 기호와 컬렉션의 원소 수 N은 별도로 해석한다.
