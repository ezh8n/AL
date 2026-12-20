# 합성 가능한 알고리즘 중심 프로그래밍

*Composable Algorithm-Oriented Programming*은 풀이에서 달라지는 부분을 독립적으로 정의하고 그 조합이 성립하는 조건을 검사하는 방식이다. 새 풀이를 쓸 때는 답으로 관측할 값, 필요한 상태, 허용한 변경, 가능한 계산 순서를 먼저 구분한다.

## 두 종류의 교체

**같은 알고리즘에서 연산을 바꾼다.** [일반 구간 트리](../stdlib/aggregation.ez)는 값 타입과 항등원, 결합 함수를 받는다. 최솟값 대신 합을 구하려면 결합 함수와 빈 구간의 값을 함께 바꾼다. [지연 트리](AGGREGATION.md)에서는 노드에 갱신을 적용하는 방법과 연속된 갱신을 합치는 방법도 지정한다. 이 선택은 사용자가 일반 ez 함수로 표현한다.

**같은 명세에서 구현을 바꾼다.** [구간 덧셈과 합](../examples/algorithm/range.ez)은 `[l,r)`에 x를 더하고 같은 구간의 합을 읽는다고 선언한다. 이 예제의 `wrapping`은 64비트 범위를 벗어났을 때의 동작까지 정한다. `Direct`는 원소별로 계산하고 `using auto`는 해당 연산을 구현할 수 있는 등록된 후보 중에서 고른다. 선택된 두 펜윅 트리와 직접 계산을 다음처럼 대조한다.

```sh
ezc plan examples/algorithm/range.ez --json
echo "3 1 1 1 2 3 1 1 2 7 2 1 3" | ezc compare examples/algorithm/range.ez --json
```

처음 값은 1, 2, 3이다. 문제의 1번부터 2번까지를 내부 좌표 `[0,2)`로 바꾸고 7씩 더한다. 이어서 세 값의 합을 물으면 양쪽에서 20을 얻는다. 이 한 입력에서의 일치와 모든 입력에 대해 전략을 바꿀 수 있다는 근거는 구분한다.

## 명세에 남길 정보

| 설계 단위 | 프로그래머가 지정하는 정보 | 컴파일러와 도구가 하는 일 |
|---|---|---|
| Specification | 원소별 갱신과 관측, 점화식과 초기 조건 | 서명·좌표·전이 검사, 직접 전개 보존 |
| Strategy | 직접 지정, 이름 있는 구현 또는 auto | 유한한 후보 중 호환되는 구현을 선택하고 다른 구현을 제출본에서 제외 |
| Cost | 연산별 또는 프로그램의 시간·공간 목표 | [증가율](COST_MODEL.md)과 실제 자원 측정을 구분하고 근거를 보고 |
| Verification | 원소별 기준, 외부 정답기, 입력 제약과 계약 | 양쪽 실행, 첫 차이, 축소, 재생, 측정 |
| State | 소유 상태, 관측 지점, 복구할 변경 | 타입별 변경 제한, 블록 종료 시 복원, [분기 이력](STATE_MANAGEMENT.md) 유지 |
| Constraint | 값의 범위, 축과 유효한 입력 구조 | 검사·생성·축소에 사용하고 무효화되지 않은 전제만 변환에 사용 |

구간 끝 규칙, 입력 상계, 변경 효과와 관측 위치가 실행 계획의 근거가 된다. 예를 들어 배낭 DP에서 마지막 행 외에 다른 행을 관측하면 한 행으로 줄일 수 없다. 무게와 가치가 음수가 될 수 있거나 합산 범위를 증명할 수 없어도 같은 제한이 생긴다. [회귀 검사](../tests/test_dp_plans.py)는 이러한 변환 보류까지 검사한다.

## 어떤 문법을 언어에 넣는가

그래프 탐색, 기하, 문자열 처리처럼 일반 함수로 표현할 수 있는 부분은 [ez 모듈](PS_LIBRARY.md)에 둔다. [공통 순회와 정책](ALGORITHM_PRIMITIVES.md)이나 [DP의 순서](SCHEDULES.md)는 사용자 모듈에서도 바꿀 수 있다. 함수와 타입의 기존 조합이 표현하지 못하는 정보, 비용의 노출, 추가 검증의 가치와 학습 부담을 함께 검토한다.

| 실수하기 쉬운 작업 | 기존 조합과 한계 | 채택한 최소 단위와 비용 |
|---|---|---|
| 콜백마다 동일한 순회 다시 작성 | 직접 함수 호출로는 대상별 반복문이 중복됨 | [정적 함수 타입과 상수 인자](GENERICS.md). 직접 호출이 가능하며 조합별 코드 크기가 늘 수 있음 |
| 모든 분기의 태그를 직접 확인 | 잘못된 필드에 접근하거나 경우를 누락할 수 있음 | [열거형과 완전한 분기](../examples/functions/commands.ez). 태그와 활성 값 저장, 분기 검사 |
| 실패값과 정상값 혼동 | 두 필드와 태그를 직접 관리하면 잘못된 쪽을 읽을 수 있음 | Optional·Result 접근 검사. 값과 태그의 저장 및 분기 |
| 여러 구간 자료구조의 조건 비교 | 함수 단위 구현만으로는 요구한 연산 집합과 후보가 분리됨 | algorithm과 using. 유한 연산 서명, 명시적인 구축 비용과 산술 |
| 이전 분기에서 이어서 탐색 | 기존 버전 루트를 정수로 넘기면 다른 트리 번호와 섞임 | versions와 소유자에 묶인 루트. 갱신 시 경로 저장 |
| 정렬 후 데이터 변경 | 계약 검사만으로는 이후 쓰기를 통제할 수 없음 | 필수 정렬 검사와 지배 경로 분석. 전체 검사 한 번 후 반복 이분 탐색 |
| 동일 표를 메모리에 전부 보관 | 역순 반복과 종료 조건을 직접 작성해야 함 | 기존 dp에 전략 추가. 마지막 행과 입력 범위 확인 후에만 변환 |

## 비용을 어떻게 비교하는가

1. **같은 계산을 직접 적는다.** [함수 합성 측정](COMPOSITION_BENCHMARKS.md)은 같은 입력에 대해 합성한 ez, 직접 쓴 ez, 수기 C++20의 출력을 검사한다. 간접 호출이 없어도 산술 검사와 남은 분기, 생성 코드에 따라 실행 시간은 달라진다.
2. **계산량이 바뀌면 따로 기록한다.** [배낭 풀이](KNAPSACK_COMPOSED.md)는 무게·가치 추출 함수를 받는 동시에 갱신할 용량 범위도 줄였다. 정렬과 새 구간을 채우는 비용을 포함하고 같은 순서의 수기 구현과 다시 비교한다.
3. **분석의 전제를 명시한다.** [비용 추론](COST_INFERENCE.md)의 정적 상계와 상각·기대 비용, [실행 계측](COST.md)의 관측값을 구분한다. 분석할 수 없는 호출은 `UNKNOWN`으로 남는다. [대표 문제](COMPOSITION_CASES.md)에서 재사용된 코드와 실제 대조한 입력 수를 볼 수 있다.

## 다른 언어에서 얻은 설계 판단

- [Halide](https://halide-lang.org/index.html)의 정의와 스케줄 분리, [PostgreSQL 실행 계획](https://www.postgresql.org/docs/19/using-explain.html)의 후보와 비용 설명을 참고했다. ez의 첫 후보 순서는 고정되어 있다. 입력 분포·캐시 적중률을 모르는 상태에서 최속을 보장하지 않는다.
- [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines)의 범위 기반 자원 관리와 [Rust 제네릭](https://doc.rust-lang.org/book/ch10-01-syntax.html)을 참고해 자동 복구와 정적 단형화를 선택했다. [Nim](https://nim-lang.org/2.0.0/manual.html)의 정적 인자와 [Julia](https://docs.julialang.org/en/v1/manual/performance-tips/)의 특수화 비용은 정적 상수 키 및 중복 인스턴스 검사에 반영했다.
- [Python](https://docs.python.org/3.11/tutorial/datastructures.html)의 식 기반 집계, [OCaml](https://ocaml.org/docs/tour-of-ocaml)의 변형 타입과 [Haskell](https://www.haskell.org/tutorial/functions.html)의 고차 함수를 참고했다. 현재는 순회 순서를 정하고 즉시 계산한 결과와 명시적 수집을 구별한다. 함수 반환은 [정적인 팩토리](CAPTURES.md)로, 사용자 정의 열거형의 패턴은 [생성자별 분기](TRAITS.md)로 제한한다.
- [Dyalog APL](https://course.dyalog.com/Operators/), [J](https://www.jsoftware.com/help/primer/terminology.htm), [BQN](https://mlochbaum.github.io/BQN/)에서는 배열과 연산자의 조합을, [MATLAB](https://www.mathworks.com/help/pdf_doc/matlab/learn_matlab.pdf#page=44)에서는 행렬과 원소 연산의 구분을 참고했다. [SageMath](https://doc.sagemath.org/html/en/tutorial/tour.html)처럼 예제와 계산 도구를 함께 찾을 수 있도록 했다. 암묵적 배열 확장 및 임의 정밀도 승격은 연구 과제다.
- [Lean](https://lean-lang.org/theorem_proving_in_lean4/Propositions-and-Proofs/), [Coq의 귀납형](https://rocq-prover.org/doc/V8.20.0/refman/language/core/inductive.html), [Agda](https://agda.readthedocs.io/en/v2.6.0/getting-started/what-is-agda.html)에서 명제와 타입의 연결을 검토했다. [Dafny 계약](https://dafny.org/dafny/DafnyRef/DafnyRef)과 [F* 정제](https://fstar-lang.org/tutorial/book/part1/part1_getting_off_the_ground.html)에서 착안해 확인 가능한 경로와 사용자가 제시한 조건의 신뢰 수준을 구별한다. 범용 증명은 지원하지 않는다.
- [MLIR의 설계 근거](https://mlir.llvm.org/docs/Rationale/Rationale/)와 [LLVM의 분석 관리](https://blog.llvm.org/posts/2021-03-26-the-new-pass-manager/)에서 표현 계층과 변환 후 무효화 원칙을 참고했다. [Unity IL2CPP](https://docs.unity3d.com/ru/current/Manual/IL2CPP-HowItWorks.html)의 소스 변환 후 네이티브 빌드처럼 ez2CPP도 C++20 파일을 만들고 외부 도구 체인으로 AOT 빌드한다. ez 제출본에 이 시스템들의 런타임은 필요하지 않다.

## 한계와 다음 검증

[실행 계획](EXECUTION_PLAN.md)은 등록된 법칙과 지역 분석이 있는 경우에만 전략을 바꾼다. 새 알고리즘을 자동 발견하거나 사용자가 작성한 임의의 명제를 증명하지 않는다. 후보와 참조를 동일 입력에서 대조해도 모든 입력에 대한 증명이 생기지는 않는다. [현재 상태](STATUS.md)와 [후속 작업](HANDOFF.md)에서 구현, 측정, 미해결 항목을 분리한다.
