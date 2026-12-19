# AL과 경쟁 언어·도구 비교

**AL이 입증해야 할 가설은 문제의 제약을 한 번 바꾸면 풀이와 검증 도구가 함께 바뀌고, 그 결과 제출까지 걸리는 시간이 줄어든다는 것이다.** 범위 타입, 음수 인덱스, C++ 코드 생성, 반례 축소에는 모두 선행 사례가 있다. 비교 대상은 숙련자가 평소 쓰는 언어와 팀노트, 테스트 도구의 조합으로 잡는다.

이 문서는 공개 명세와 프로젝트 문서를 검토한 설계 분석이다. 외부 도구의 기능은 해당 프로젝트가 설명한 범위에 한정한다. 경쟁 언어 간 성능이나 사용자 생산성을 실측한 결과는 없다. AL의 현재 지원 범위는 [명세](SPEC.md)와 [상태 보고서](STATUS.md), 평가 방법은 [벤치마크](BENCHMARKS.md)에서 관리한다.

## 1. 같은 문제를 풀 때의 선택

비교 문제로 정점 번호가 `1..=n`인 그래프를 생각하자. 정점과 간선 번호는 같은 정숫값일 수 있다. 두 번호의 **역할**을 구별하는 일과 입력마다 달라지는 **범위**를 검사하는 일은 서로 다른 문제다.

| 언어 | 활용할 수 있는 기능과 선행 사례 | AL 설계에 주는 시사점 |
|---|---|---|
| C++20 | [표준 초안의 vector](https://timsong-cpp.github.io/cppwp/n4861/vector.overview)는 일반 정수 원소를 연속 저장한다. [span](https://timsong-cpp.github.io/cppwp/n4861/span.overview)으로 저장소를 소유하지 않는 뷰를 전달할 수 있다. | 팀노트에서 전용 인덱스 래퍼를 써도 된다. AL은 논리 시작점과 실제 오프셋 변환이 C++ 호출 경계에서 한 번만 적용되는지 검증한다. |
| Nim | [언어 명세](https://nim-lang.org/docs/manual.html)는 범위 타입과 별도 타입, 순서형 인덱스 배열을 제공한다. C++ 연동과 매크로도 갖췄다. | 도메인별 타입과 입력 도구를 Nim 라이브러리로 구성한 경우까지 비교한다. 아래에 차이를 구체화했다. |
| Rust | [newtype 패턴](https://doc.rust-lang.org/book/ch20-02-advanced-traits.html)과 [Index 트레이트](https://doc.rust-lang.org/std/ops/trait.Index.html)를 조합하면 전용 컨테이너에 `Index<Vertex>`만 구현할 수 있다. | 정점·간선 혼용을 컴파일 시 거부해도 정점 번호 100이 현재 그래프에 존재하는지는 별도 검사해야 한다. 이 두 오류를 구분해 진단한다. |
| Python | [내장 정수와 시퀀스](https://docs.python.org/3/library/stdtypes.html)는 임의 정밀도 정수와 끝에서 세는 음수 인덱스를 지원한다. | 작은 입력의 독립 정답 계산에 유용하다. AL에서 `a[-1]`은 논리 좌표다. Python 비교 코드에서는 `a[i - lo]`로 변환하기 전에 범위를 검사해야 한다. 정수 범위를 벗어난 답도 따로 분류한다. |
| Julia | [사용자 정의 인덱스 지침](https://docs.julialang.org/en/v1/devdocs/offset-arrays/)은 `axes`와 `eachindex`를 활용한다. [OffsetArrays.jl](https://juliaarrays.github.io/OffsetArrays.jl/dev/)은 축마다 다른 시작점을 둘 수 있다. | 다차원 배열을 도입할 때 원소 수뿐 아니라 축별 논리 범위를 보존한다. 같은 크기의 두 축을 뒤바꾸는 실패 사례를 넣는다. |
| Zig | [0.14.1 언어 참조](https://ziglang.org/documentation/0.14.1/)는 컴파일 시점의 `comptime`, 고정 길이 배열과 실행 중 길이를 갖는 슬라이스를 구분한다. | 알려진 상한으로 메모리 예산을 추정하면서 실제 할당은 입력 크기에 맞춘다. 상한과 실제 크기를 바꿔 쓰지 않는다. |
| D | [계약 명세](https://dlang.org/spec/contracts.html)에 전제·사후조건과 불변식이 있고 [unittest](https://dlang.org/spec/unittest.html)를 언어에서 지원한다. | 다익스트라 실행 전 전체 간선을 검사한 결과와 유한한 입력에서만 최단거리가 일치한 결과를 따로 보여 준다. |

## 2. Nim으로 어디까지 구현할 수 있는가

### 값의 범위와 역할

Nim의 `range[1..100]`은 값의 범위를 제한한다. 범위 밖 대입을 정적으로 판정할 수 있으면 컴파일 오류가 되고, 그렇지 않으면 실행 중 검사할 수 있다. `distinct int`로 만든 타입은 기반 타입과 구분된다. 정점과 간선에 별개의 타입을 쓰고 필요한 연산만 정의하거나 `borrow`로 가져올 수 있다. 두 장치를 결합해 문제별 API를 구성할 수 있다. [Nim Manual의 Subrange types 및 Distinct type](https://nim-lang.org/docs/manual.html)

| 사용 상황 | Nim에서 가능한 표현 | AL이 검증할 부분 |
|---|---|---|
| 경계가 상수인 DP | `array[-10..10, int64]`처럼 순서형으로 인덱싱한다. | 음수 좌표 자체를 신규 기능으로 평가하지 않는다. |
| 입력한 `n`을 경계로 사용 | 고정 배열의 길이는 상수식이다. 동적 `seq`는 0부터 시작하므로 패딩을 두거나 래퍼에 하한을 넣어 논리 좌표를 제공할 수 있다. | 기존 `int[1..=n]`과 `indices(a)`가 같은 경계를 사용하는지 확인한다. 향후 이름 있는 도메인도 같은 규칙을 공유한다. |
| 함수를 거쳐 배열 전달 | `openArray`의 인덱스는 0부터 시작한다. 원래 좌표가 필요하면 하한을 전달하거나 별도 타입을 쓴다. | 함수와 C++ 브리지에서 좌표를 보존할지 물리 인덱스로 변환할지 명시하고, 빈 구간과 음수 하한을 시험한다. |

배열 비교 근거는 [Nim Manual의 Array and sequence types 및 Open arrays](https://nim-lang.org/docs/manual.html)다. AL 부트스트랩의 배열은 런타임 경계를 보관하지만 인덱스 식의 타입은 `int`다. 현 단계에서 정점과 간선 혼용을 정적으로 잡는다고 볼 수 없다.

### 매크로와 메타프로그래밍

[Nim 템플릿](https://nim-lang.org/docs/manual.html)은 구문 트리를 치환한다. [매크로 튜토리얼](https://nim-lang.org/docs/tut3.html)에 따르면 매크로는 컴파일 중 구문 트리를 변환하며 `untyped`는 의미 검사 전의 트리, `typed`는 이름과 타입이 해석된 트리, `static[T]`는 컴파일 시점 값을 받는다. 이를 이용하면 Nim에서도 제약 선언에서 입력 코드와 테스트용 코드를 함께 생성하는 방식을 설계할 수 있다.

AL에서 별도 언어를 유지할 실익은 진단과 재사용에서 검증한다. 예를 들어 길이 제약을 수정할 때 파서, 생성기, 축소기, 메모리 추정기가 같은 필드와 원본 위치를 가리키는지 확인한다. 초기에는 지원하는 제약 형태를 좁혀 각 도구의 의미를 맞춘다. 임의의 사용자 함수를 조건으로 받으면 검사할 수 있어도 효율적인 생성법을 유도하지 못할 수 있다.

### C++ 호출과 코드 생성

[Nim Backend Integration](https://nim-lang.org/docs/backends.html)에 따르면 `nim cpp`가 생성한 C++ 소스를 `nimcache`에서 볼 수 있다. [ImportCpp 명세](https://nim-lang.org/docs/manual.html)에는 `header`, `emit`, C++ 메서드 호출 패턴, 생성자와 템플릿 매핑까지 있다. [Nim-ACL](https://github.com/Nim-ACL/Nim-ACL)은 AtCoder Library를 Nim으로 옮기고 라이브러리 의존성을 소스에 펼치는 도구도 제공한다.

따라서 평가를 두 단계로 나눈다. 먼저 기존 C++ 팀노트를 재사용할 때 필요한 선언 수와 수정 시간을 측정한다. 다음으로 내보낸 AL 제출 파일 **하나만** 새 디렉터리로 복사하고 같은 C++20 도구 체인으로 빌드해 입력별 출력을 대조한다. Nim의 일반 백엔드 출력과 Nim-ACL의 Nim 소스 확장은 목적이 다르므로 각각에 맞는 산출물을 조사한다. [AL의 연동 범위](CPP_INTEGRATION.md)

## 3. 라이브러리·검증 도구와 겹치는 영역

| 과제 | 이미 존재하는 방법 | AL이 선택할 검증 기준 |
|---|---|---|
| 자료구조와 팀노트 | [AtCoder Library의 세그먼트 트리](https://atcoder.github.io/ac-library/production/document_en/segtree.html)는 모노이드 법칙과 연산 비용 가정을 적고 반열린 구간을 사용한다. [KACTL](https://github.com/kth-competitive-programming/kactl)은 ICPC 팀노트와 스트레스 테스트를 함께 관리한다. | `op` 비용을 포함한 복잡도, 항등원 및 결합법칙, 경계값, 독립 구현과의 비교 결과를 API마다 연결한다. 비가환 연산으로 좌우 순서도 검사한다. |
| 라이브러리 회귀 | [verification-helper](https://github.com/online-judge-tools/verification-helper)는 문제 URL과 검증 코드를 연결하고 로컬 헤더 확장을 지원한다. | 문제 ID, 독립 정답, 고정 입력을 연결해 온라인 접근 없이 회귀를 재실행한다. |
| 제약과 입력 데이터 | [TCFrame](https://tcframe.toki.id/docs/topic-guides/spec/)은 문제 명세와 테스트 명세를 한 실행기로 컴파일한다. [Google Moriarty](https://github.com/google/moriarty/blob/main/README.md)는 다른 필드에 의존하는 길이를 기술하고 데이터를 생성하거나 가져와 검사한다. | 동일한 길이 관계가 풀이의 입력 처리, 테스트 데이터, 축소 후 재검사, 비용 추정까지 유지되는지 측정한다. |
| 채점과 상호작용 | [testlib](https://github.com/MikeMirzayanov/testlib)은 생성기·입력 검증기·출력 판정기·인터랙터 예제를 제공한다. [oj](https://github.com/online-judge-tools/oj)는 생성기와 참조 풀이 실행, 대화형 테스트를 지원한다. | 입력 오류, 판정기 오류, 풀이 오답을 구분한다. 대화형 세션은 질의 한도와 메시지 순서까지 기록해 재생한다. |
| 스트레스와 구조 축소 | [ccmin](https://github.com/binxgtl/ccmin)은 생성기·완전탐색 풀이·후보 풀이를 비교하며 배열과 다중 케이스, 명시적으로 지정한 무가중 트리·그래프를 축소한다. | 필드 간 의존 관계까지 보존한다. 가중 트리의 잎을 지우고 번호를 다시 매길 때 루트, 가중치, 질의 참조도 재검사한다. |
| 속성 기반 테스트 | [RapidCheck](https://github.com/emil-e/rapidcheck)는 C++ 속성을 무작위 입력으로 시험하고 반례를 축소한다. [Hypothesis의 생성 전략](https://hypothesis.readthedocs.io/en/latest/reference/strategies.html)과 [실패 재현](https://hypothesis.readthedocs.io/en/latest/tutorial/replaying-failures.html)은 값의 단순화와 저장한 사례의 재실행을 보여 준다. | 시드에 더해 원본·축소 입력과 비교 기준을 보관한다. 생성기가 바뀐 뒤에도 저장된 입력으로 다시 실행한다. |
| 축소기의 설계 | [Rust proptest의 ValueTree](https://docs.rs/proptest/latest/proptest/strategy/trait.ValueTree.html)는 단순화와 되돌리기를 분리한다. [C-Reduce](https://github.com/csmith-project/creduce)는 주어진 판정 절차를 통과하도록 프로그램을 줄인다. | 후보 생성과 실패 판정을 분리한다. 유효한 입력이며 같은 실패 조건이 재현될 때만 채택한다. 예산 내 축소 결과가 전역 최소라는 보장은 없다. |
| 알고리즘 최적화 | [Jikka의 내부 설계](https://github.com/kmyk-jikka/Jikka/blob/master/docs/internal.md)는 제한된 Python을 중간 언어로 옮겨 최적화하고 C++을 생성한다. | 변환 전후의 수치 의미와 순서, 의존 관계를 확인한다. 정당화할 수 없는 자동 변환은 보류하고 원래 구현을 유지한다. |

## 4. 통합 효과를 가르는 실험

### 실험 A · 같은 버그를 얼마나 빨리 재현하는가

기존 [교차 언어 회귀 테스트](../tests/test_cpp_oracle.py)는 음수만 있는 배열의 최대 부분합을 다룬다. 비어 있지 않은 구간을 선택해야 하는데 잘못된 풀이는 빈 구간의 합 0을 허용한다. 테스트는 시드 32에서 `[-7, -11, -1]`을 `[-1]`로 줄이고 후보 0과 정답 −1을 대조하도록 작성돼 있다. [ccmin의 예제](https://github.com/binxgtl/ccmin)도 같은 결함을 보여 준다. 이 사례는 비교 기준으로 쓴다.

더 판별력 있는 후속 과제는 입력 제약을 **길이 2 이상, 원소 −10 이상 −2 이하**로 바꾸는 것이다. 기존 [배열 축소기](../tools/stress.py)는 길이 하한을 옵션으로 받지만 원소 범위를 모른다. 새 제약에서는 `[-1]`을 반드시 거부해야 한다. `[-2, -2]`라면 유효하며 후보 0과 정답 −2가 갈린다. 이 특정 배열만 정답으로 강제하지 않고, 축소 중 채택한 모든 입력의 유효성과 오답 재현을 검사한다.

### 실험 B · 한 번의 제약 변경이 어디까지 전파되는가

1. 정점 하한을 1에서 0으로 바꾸되 정점 수는 유지한다. 간선 번호와 정점 번호의 수치 범위가 겹치는 입력을 만든다.
2. 입력 파싱, 경계 생성, 정점 재번호화, 트리 연결성, 질의 유효성, 저장소 크기 추정을 대조한다. 같은 개수의 정점을 담을 때 원소 저장량 추정은 같아야 한다.
3. 서로 다른 구현의 출력과 제출본을 비교한다. 정점 이름만 일대일로 바꿨다면 두 정점 사이의 거리는 유지되어야 한다. 이 관계의 검사는 독립 정답과의 비교를 보완한다.
4. 도구별 수동 수정 지점, 유효하지 않은 입력 비율, 최초 실패 발견과 재현까지의 시간, 축소 시도 횟수와 최종 크기, 제출본 재빌드 성공 여부를 기록한다.

비교군은 C++20과 기존 팀노트·테스트 도구, Nim과 Nim-ACL·동일한 외부 판정기, AL과 통합 도구다. 최초 환경 구성과 반복 사용 시간을 분리하고 동일한 알고리즘과 입력 집합을 사용한다. 별도로 생성기 자체를 비교할 때는 시간 예산과 결함 집합을 고정한다. 참가자의 언어 숙련도와 풀이 순서를 기록한다. 지원하지 않는 단계는 미지원으로 남긴다. **도구 조합으로 같은 결과를 더 빨리 얻는다면 해당 단계에서 AL의 생산성 가설은 기각하거나 범위를 좁힌다.**
