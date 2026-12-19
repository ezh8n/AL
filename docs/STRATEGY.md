# 연산으로 고르는 자료구조

구간 [l,r)은 원래 배열의 좌표를 쓴다. 인스턴스는 선언 시 배열을 독립 상태로 구체화한다. 원본이 바뀌어도 상태는 유지된다. add는 모든 원소에 값을 더하고 set은 한 점을 대입한다. sum은 빈 구간에서 0, min은 빈 구간에서 실행 오류다. get은 점 하나를 읽는다. sum 또는 add가 있으면 state에 wrapping을 적는다. 64비트 잉여류의 합과 곱을 계산하고 결과 비트를 int로 해석한다. 원소의 순서 비교는 부호 있는 int 기준이다.

| 갱신과 조회 | auto | 같은 명세의 다른 선택 |
|---|---|---|
| 정적 sum | PrefixSum | SegmentTree, Direct |
| 정적 min | SparseTable | SegmentTree, Direct |
| set과 sum | Fenwick | SegmentTree, Direct |
| set과 min | SegmentTree | Direct |
| add와 get | Fenwick | Direct |
| add와 sum | TwoFenwick | LazySegmentTree, Direct |
| 정적 get, set과 get | Direct | 원소 직접 접근 |

차분 d에서 길이 k인 접두 합은 k 곱하기 Σd에서 Σ(i 곱하기 d)를 뺀 값이다. TwoFenwick은 두 항을 별도로 유지하며 add 한 번에 양 끝만 수정한다. LazySegmentTree는 완전히 덮인 노드에 덧셈을 남기고 부분 구간에는 교집합 길이만큼 반영한다. min의 멱등성은 SparseTable 두 블록의 겹침을 허용한다. 임의 함수의 역원이나 결합법칙을 추측하지 않는다.

[예제](../examples/algorithm/range.ez)의 using auto를 using Fast 또는 using LazySegmentTree로 바꿀 수 있다. 후보는 온라인 처리만 허용하는 고정 우선순위다. 데이터 분포나 실측으로 최적 전략을 예측하지 않는다. DSU는 기존 명시 타입으로 유지하고 순서 통계의 자동 계획은 미지원이다.
