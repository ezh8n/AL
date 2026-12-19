# 연산 본문에서 실행 전략 고르기

[구간 덧셈과 합](../examples/bodies/range.ez)은 아래와 같이 각 원소에 일어나는 일을 먼저 적는다. `credit`과 `subtotal`을 호출하는 쪽에서는 인스턴스를 첫 인자에 넣는다.

```ez
algorithm Balances:
    state a: int[] wrapping
    operation credit(l, r, x):
        forall i in l..<r:
            a[i] += x
    operation subtotal(l, r):
        return sum(a[l..<r])
    cost update log
    cost query log
    cost space linear
    verify reference Direct

read input: int[3]
collection data = Balances(input) using auto
credit(data, 0, 2, 7)
print subtotal(data, 0, 3)
```

입력이 `1 2 3`이면 20을 출력한다. `data`는 원본과 독립적인 상태다. `using auto`는 여기서 두 펜윅 트리를 선택한다. `using LazySegmentTree`로 지연 세그먼트 트리, `using Direct`로 원소별 직접 실행을 지정할 수 있다. [이름 있는 전략](../examples/algorithm/range.ez)과 같은 호환성 검사를 적용한다.

## 본문과 범위 규칙

1. 최상위 `algorithm` 안에 상태 하나를 `state a: int[]` 또는 `state a: int[] wrapping`으로 먼저 선언한다. 조회 하나는 필수이고 갱신 하나를 선택해 추가한다. 같은 명세에 기존 서명만 있는 `update`·`query`나 과거 버전용 `versions`를 함께 쓰면 거부한다.
2. 각 `operation`의 본문은 갱신 한 개 또는 `return` 한 개다. 호출할 이름과 매개변수 이름은 사용자가 정한다. 매개변수는 모두 `int`다. 매개변수와 순회 변수는 서로 다른 이름을 쓰고 상태 이름을 가릴 수 없다. 상태의 변경은 호출문에서만 허용하고 조회는 식에서 쓴다.
3. 점 갱신 `operation put(p, x):`의 본문은 `a[p] = x` 같은 한 칸 대입이다. 점 조회 `operation read_at(p):`에서는 `return a[p]`처럼 해당 칸을 읽는다. 점 좌표에는 기존 명목 도메인 검사를 적용한다.
4. 구간 갱신의 매개변수는 순서대로 시작, 끝, 값이다. `forall i in l..<r:` 바로 아래에 `a[i]`에 대한 `=`, `+=`, `-=`, `*=`, `/=`, `%=` 중 하나를 쓴다. 각 칸은 자기 변경 전 값과 좌표, 매개변수만 읽을 수 있다. 다른 위치나 외부 상태를 읽는 식은 컴파일 오류다.
5. 구간 조회는 시작, 끝 두 매개변수를 받는다. `sum(a[l..<r])`, `min(a[l..<r])`, `max(a[l..<r])`와 `sum(a[i]*i for i in l..<r)` 같은 원소별 변환을 쓸 수 있다. 여러 축약 결과를 조합할 수 있다. 모든 순회에는 첫째·둘째 매개변수를 그대로 쓴다. 끝을 포함하는 범위, 뒤집은 매개변수, 중첩 순회는 허용하지 않는다.
6. 모든 구간은 원래 배열의 좌표를 쓴다. 호출 인자를 평가하고 `lo ≤ l ≤ r ≤ end`를 검사한 뒤 낮은 좌표부터 한 번씩 순회한다. 잘못된 범위와 점은 Debug·Release에서 실행 오류다. 빈 구간의 갱신은 해당 식도 실행하지 않으며 합은 0이다. 빈 구간에서 최솟값이나 최댓값을 구하면 실행 오류다.
7. 식은 부호 있는 64비트 정수 리터럴, 묶음, 단항 부호, `+ - * / %`와 두 정수의 `min, max`를 지원한다. 부분식은 왼쪽부터 평가한다. 기본은 오버플로를 검사한다. `wrapping`을 지정하면 덧셈·뺄셈·곱셈·부호 반전·합을 2⁶⁴를 법으로 계산하고 부호 있는 정수로 해석한다. 나눗셈과 나머지의 0 제수 및 최솟값과 -1의 조합은 양쪽 모드에서 실행 오류다.
8. 본문은 외부 함수 호출, 재귀, 입출력, 상태 간 참조를 허용하지 않는다. 한 식의 노드는 최대 256개이고 파서가 허용하는 식 재귀 깊이는 64다. 별도 매개변수 없이 호출하거나 임의 차원의 배열·복수 상태를 다루는 명세는 이 범위에 포함되지 않는다.

[에너지 계산](../examples/bodies/energy.ez)은 `value[pos] = value[pos] * factor + pos`로 갱신하고 `sum(value[j] * value[j] for j in left..<right)`를 반환한다. 입력 `1 2 3`에서 좌표 -1, 0, 1의 값이 1, 4, 3으로 바뀌고 제곱합 26을 출력한다. 이 본문은 직접 실행한다.

## 왜 어떤 연산만 바꿀 수 있는가

[본문 파서](../compiler/operation.hpp)가 매개변수와 순회 좌표, 현재 원소의 참조를 구분해 정수 연산 트리를 만든다. [계획기](../compiler/algorithm.hpp)는 전체 트리 모양과 산술 모드를 검사한다. 호출 이름은 전략 선택에 쓰지 않는다. 매개변수 이름을 바꿔도 같은 동작이며 `add`라는 이름을 곱셈에 붙여도 두 펜윅 트리는 선택할 수 없다.

| 본문의 의미 | 최적화 후보 |
|---|---|
| 변경 없는 원소 합, `wrapping` | PrefixSum, SegmentTree |
| 변경 없는 원소 최솟값 | SparseTable, SegmentTree |
| 점 대입과 원소 합, `wrapping` | Fenwick, SegmentTree |
| 점 대입과 원소 최솟값 | SegmentTree |
| 구간 덧셈과 한 원소 읽기, `wrapping` | Fenwick |
| 구간 덧셈과 원소 합, `wrapping` | TwoFenwick, LazySegmentTree |

- 구간 덧셈은 `a[i] += x`, `a[i] = a[i]+x`, `a[i] = x+a[i]`를 같은 트리로 분류한다. 점 대입은 입력값 그대로, 원소 합과 최솟값은 해당 원소 그대로를 축약해야 한다. `sum(a[i] for i in l..<r)`도 단순 투영이다.
- 두 펜윅 트리에서 0부터 센 오프셋 j의 차분을 D[j]라 하면 첫 t개 합은 `t·ΣD[j] − Σj·D[j]`다. 두 합 모두 j가 t보다 작은 항만 쓴다. 구간 가산은 시작과 끝의 차분만 바꾼다. 지연 세그먼트 트리는 겹친 구간 길이만큼 증분을 합에 더한다. 이 항등식들은 2⁶⁴를 법으로 해도 성립한다. 순차 합의 중간 오버플로를 검출해야 할 때는 재결합하지 않는다.
- 최솟값에는 대소 관계가 필요하다. `wrapping` 덧셈이 대소 관계를 뒤집을 수 있으므로 범위 덧셈과 최솟값을 결합한 명세는 Direct에 남긴다. 부수 효과나 실패를 없앨 수 있는 식 단순화도 적용하지 않는다.
- 어느 한 본문이라도 조건을 충족하지 않으면 `auto`는 Direct를 택한다. 비호환 전략을 명시하면 컴파일 오류다. Direct는 최적화된 모양을 인식한 경우에도 [원래 트리의 연산](../compiler/operation_cpp.hpp)을 실행한다. `plan --json`의 `body`는 산술 모드와 분류 결과를, `candidates`는 비용과 선택·거부 이유를 보여 준다. `change`와 `evaluate`는 직접 평가가 필요한 갱신과 조회다.
- Direct는 상태 사본에 O(N) 공간을 쓴다. 점 연산과 순회 없는 조회는 O(1), 구간 갱신과 축약은 O(N) 상계다. 스캔별로 칸당 연산 수가 입력 크기와 무관하고 중첩 스캔이 없다. 임의 식의 조기 오류 가능성이 남으면 상계 초과만으로 목표 위반을 확정하지 않는다.

## 검증과 측정

```sh
build/ezc plan examples/bodies/range.ez --json
echo "3 1 1 1 2 3 1 1 2 7 2 1 3" | build/ezc compare examples/bodies/range.ez --json
python3 -B tests/test_algorithm_bodies.py --ezc build/ezc --cxx g++
python3 -B tests/test_algorithm_bodies.py --ezc build/ezc --cxx clang++
python3 -B benchmarks/operation_bodies.py --ezc build/ezc --cxx g++ --out gcc-bodies.json
python3 -B benchmarks/operation_bodies.py --ezc build/ezc --cxx clang++ --out clang-bodies.json
```

[회귀 검사](../tests/test_algorithm_bodies.py)는 컴파일 오류 36건, 13개 바인딩, 10,000단계의 갱신과 86,211개 결과, 실행 오류 10건을 검사한다. Python 정수 모델과 [IR 좌표별 해석기](../tests/reference_operations.hpp), 전략 선택 및 Direct 강제 C++20을 Debug와 Release에서 대조한다. 자동 선택 시 중첩 금지, 바인더 혼동, checked 연산의 보류, 부호 경계, 빈 구간, 이름만 같은 비동치 연산을 확인한다.

[측정 스크립트](../benchmarks/operation_bodies.py)는 [기존 구간 비교](RANGE_BENCH.md)의 독립 정답기와 [수기 두 펜윅 트리](../solutions/extra/10999/two.cpp)를 사용한다. 두 입력 모두 갱신·조회 각각 10,000회다. 본문 예제와 [기존 서명 예제](../solutions/extra/10999/auto.ez)가 생성한 Release C++20은 3,896바이트로 **내용이 완전히 같았다**. Direct는 작은 입력에서만 측정했다.

| 컴파일러 | 원소 수 | 본문 ms | 기존 서명 ms | 수기 C++ ms | Direct ms | 본문 최대 RSS MiB |
|---|---:|---:|---:|---:|---:|---:|
| GCC 13.3 | 4,096 | 8.572 ± 0.885 | 8.285 ± 0.641 | 13.774 ± 0.406 | 25.174 ± 1.129 | 3.828 |
| GCC 13.3 | 1,000,000 | 73.930 ± 6.201 | 77.978 ± 5.966 | 200.064 ± 19.506 | 미측정 | 26.078 |
| Clang 18.1.3 | 4,096 | 9.125 ± 1.014 | 10.279 ± 1.382 | 15.310 ± 1.374 | 16.696 ± 0.949 | 3.797 |
| Clang 18.1.3 | 1,000,000 | 79.920 ± 21.553 | 82.391 ± 17.708 | 179.187 ± 33.381 | 미측정 | 26.055 |

Linux WSL2, Core Ultra 5 125H에서 `-std=c++20 -O2`로 빌드했다. 두 번 예열하고 순서를 바꿔 10회 실행했다. 시간은 입출력과 프로세스 시작을 포함한 중앙값 ± 중앙절대편차, 메모리는 10회 중 최대 RSS다. 실행 중 다른 작업이 병행되어 1분 부하 평균이 약 7.5~7.9였고 특히 큰 입력의 시간 편차가 컸다. 같은 생성 코드 사이의 차이는 속도 개선으로 해석하지 않는다. 이 환경에서 본문 실행 시간과 최대 RSS는 수기 기준의 1.20배 이내였다. [GCC](../benchmarks/results/operation-bodies-gcc.json)와 [Clang](../benchmarks/results/operation-bodies-clang.json)의 원자료에 회차별 실행 순서와 부하, 코드 해시, 독립 정답 일치 여부를 기록했다. 온라인 제출은 하지 않았다.
