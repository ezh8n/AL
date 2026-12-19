# ez Core 0.9.0 개발 명세

## 알고리즘 중심 개발판의 추가 규칙

구체적인 문법과 거부 조건은 [함수 타입·상수 인자](STATIC_FUNCTIONS.md), [값 캡처](CAPTURES.md), [재귀 자료형](RECURSIVE_TYPES.md), [선택값·결과값](OUTCOMES.md), [연산 선언](STRATEGY.md), [상태 버전](STATE_MANAGEMENT.md), [정렬 근거](CONTRACTS.md), [점화식](DP_STRATEGIES.md)에 정의한다.

```ez
algorithm Totals:
    state a: int[] wrapping
    update set(i, x)
    query sum(l, r)
    cost query log
    verify reference Direct

strategy Fast for Totals:
    implement using Fenwick

a: int[4] = 2
collection t = Totals(a) using Fast
set(t, 2, 8)
print sum(t, 0, 4)
```

위 결과는 14다. 최상위 선언은 상태 하나, 선택적인 갱신 하나, 필수 조회 하나와 선택적 비용·검증 조건을 갖는다. `collection`은 원본 배열을 한 번 읽어 독립적인 소유 상태를 구축한다. 위와 같은 `update`·`query` 서명은 등록된 연산을 지정하며 인수 이름은 자리 표시자다.

[연산 본문](ALGORITHM_BODIES.md)을 쓰면 매개변수와 현재 원소를 직접 결합한다. 예를 들어 위 명세의 서명 두 줄을 다음 두 본문으로 바꾸면 같은 `Fast` 전략을 사용할 수 있다.

```ez
    operation set(i, x):
        a[i] = x
    operation sum(l, r):
        return sum(a[l..<r])
```

구간 갱신은 `forall i in l..<r:` 아래에서 해당 칸만 갱신한다. 조회는 한 정수식을 반환한다. 본문에서는 상태에 `wrapping`을 생략하면 산술 범위를 검사한다. 동등한 구현을 확인하지 못하면 `auto`는 본문을 순서대로 평가하는 `Direct`를 고른다. 호환되지 않는 전략을 명시하면 진단한다. 같은 명세에 서명과 본문을 섞을 수 없다. `versions`는 기존 `set`·`sum` 서명에서만 사용한다.

## 실행 가능한 의사코드 개발판

이 절과 연결된 문서가 아래의 M8 규칙을 확장한다. 입력 타입과 블록 들여쓰기는 필수다. 산술 평가와 진단의 순서를 유지한다.

| 표기 | 의미 |
|---|---|
| `fn f<T: Integer>(x: T) -> T` | [함수·구조체 특수화](GENERICS.md)와 입력 타입 추론 |
| `Map<int,Vector<i32>>` | [소유 컨테이너](CONTAINERS.md), [폭별 수와 변환](TYPE_SYSTEM.md) |
| `0 <= x < n`, `when(p,x,y)` | 중간 항 1회, 선택 분기만 평가 |
| `sum(x*x for x in a where x>0)` | [원소와 인덱스의 순회](EXECUTABLE_PSEUDOCODE.md), 중간 배열 없이 순서대로 더함 |
| `collect(i for (i,x) in a where x>0)` | [수열](SEQUENCES.md)의 순서와 중복 유지, distinct는 순서 집합 생성 |
| `x, y = y, x` | 우변을 모두 평가한 뒤 서로 다른 스칼라에 대입 |
| `with a[i] = 1:`, `with rollback(d):` | [값과 자료구조 복원](STATE_MANAGEMENT.md) |
| `contract id, predicate`, `assume id, predicate` | [실행 검사와 사용자 가정](CONTRACTS.md) 분리 |
| `for i in 0..<len(s) strategy prefix:` | [변환의 증명 조건](OPTIMIZATION.md) 검사. 쓸 수 없는 명시 전략은 진단한다. |

집계에는 `sum`, `product`, `count`, `min`, `max`, `any`, `all`을 쓸 수 있다. 범위 규약은 [도메인](DOMAINS.md)을 따른다. 출력은 스칼라와 문자열에 정의한다. 컬렉션은 길이·원소·집계로 관찰한다.

## 실전 트랙 추가 규칙

함수에서 `int[]`는 읽기 전용이고 `mut int[]`는 원소를 변경할 수 있다. 정수 필드 구조체의 대입은 값 복사다. 소유 컨테이너나 `Box<T>`를 포함하는 구조체를 기존 값에서 복제할 때는 `clone`을 명시한다. 자기 자신을 필드 값으로 직접 포함할 수 없다. `Box`를 지나는 재귀 연결은 허용한다. [모듈](MODULE_SYSTEM.md), [특수화](GENERICS.md), [저장 규칙](MEMORY_MODEL.md)을 함께 적용한다.

`read s: string`은 공백으로 구분한 토큰, `read s: line`은 현재 위치에서 줄 끝까지를 읽는다. `read a: string[n]`은 n개 토큰을 읽는다. `eof()`는 공백을 건너뛴 뒤 검사하므로 보존해야 하는 선행 공백 앞에서 호출하지 않는다. `write`는 구분자와 줄바꿈을 추가하지 않는다. `print`는 공백 구분과 줄바꿈을 추가한다. 바이트 위치는 0부터 세며 `slice(s,l,r)`은 반열린 구간이다. `byte(s,i)`와 `chr(x)`의 값 범위는 0~255다. 길이와 사전순 비교 모두 바이트 기준이다.

`ratio(a,b)`와 `real(i)`만 명시적인 정수 변환을 한다. `sqrt`는 정수 또는 실수, 두 실수 사이에는 덧셈·뺄셈·곱셈·나눗셈과 비교가 가능하다. `round`는 중간값을 0에서 멀어지게, `trunc`는 0 방향으로 정수화한다. 실수 출력은 유효 숫자 최대 18자리다. 잘못된 제곱근, 0으로 나누기, 유한 범위 이탈 및 잘못된 정수 변환을 진단한다. 허용 오차를 적용하는 것은 문제별 판정기의 책임이다.

비트 함수 `bit_and`, `bit_or`, `bit_xor`, `bit_not`, `popcount`, `bit_width`, `countl_zero`, `countr_zero`, `lowbit`는 64비트 표현에 작용한다. `shl`과 `shr`는 0~63만 허용하며 오른쪽은 0을 채운다. `wrapping_add/sub/mul`은 각 호출에서 하위 64비트만 사용한다. `mul_le(a,b,c,d)`는 두 정수의 곱을 각각 부호 있는 128비트 중간값으로 비교한다.

ez 소스와 ProblemSpec 파일의 확장자는 `.ez`다. 명령 이름은 `ezc`다. 이전 확장자는 열거나 실행하지 않는다. M4의 언어 의미론과 판정 규칙을 유지한다. 아래 언어 규칙과 [M3 실행 및 판정 규칙](EXECUTION.md)이 현재 규범이다. `verify`·`stress`·`replay`는 CLI 명령이며 ez 구문에 예약어를 추가하지 않는다. 실제 구현·검증 여부는 [STATUS](STATUS.md), 문법은 [GRAMMAR](GRAMMAR.md), 타입 규칙은 [TYPE_SYSTEM](TYPE_SYSTEM.md)을 따른다.

진단 형식은 `ez:행:열: 이유`다. 행과 UTF-8 바이트 열은 1부터 센다. 탭은 한 바이트다. 내부 위치는 단일 파일 ID 0과 0부터 시작하는 반열림 바이트 구간이다. CRLF는 두 바이트, 한 줄바꿈이다. 줄 끝에 토큰이 없으면 줄 끝 또는 주석 시작의 빈 구간을 가리킨다. 소스는 바이너리로 읽고 UTF-8 주석을 허용한다. 비ASCII 토큰 오류는 잘린 문자를 출력하지 않는다. 편집기에서 문자·UTF-16 열로 바꿀 때는 해당 행의 UTF-8 접두사를 디코딩한다.

들여쓰기 중 세로 탭, 폼 피드, 단독 CR은 잘못된 공백이다. Release에서 동일한 도메인의 읽기 전용 반복 인덱스는 소속 범위가 구조적으로 보장될 때만 중복 접근 검사를 생략한다.

## 알고리즘 계약과 관측

[계약 명세](CONTRACTS.md)의 검사 시점과 근거 규칙, [추적 v1](TRACE.md)의 관측·복원·비교 규칙을 적용한다. 계약과 추적 지시문은 모든 프로필에서 구문·타입 검사를 받는다. `check --contracts`는 정적 판단과 미실행 목록을 JSON으로 표시한다. `run --debug`는 계약을 실행한다. `trace`는 추가로 상태 변경과 관측점을 기록한다. `emit --trace`는 비용 측정에 쓰는 독립 계측 C++20을 만든다. `--contracts`와 `--trace`는 `--release`와 함께 쓸 수 없다. `export`는 추적 프로필을 허용하지 않는다.

`track object, key, value`는 논리 셀의 현재 값을 설정한다. `observe point, key, value`는 풀이 사이에 대응하는 관측점을 기록한다. 이름은 식별자, 키는 정수, 값은 정수 또는 불리언이다. 같은 관측점의 이전 값은 마지막 키와 무관하게 직전 관측값이다. 기록이 잘리거나 실행이 중단되면 그 이후에 대해 동등성을 주장할 수 없다.

## 함수와 반환

```text
fn fact(n: int) -> int:
    if n <= 1:
        return 1
    return n * fact(n-1)
print fact(6)
```

이름이 있는 ez 함수는 최상위에서 선언한다. 이름과 매개변수 타입, 반환 타입이 필수다. 매개변수와 지역 변수는 같은 블록에 속한다. 스칼라 매개변수는 읽기 전용이며 변경 가능한 대여에는 `mut`를 적는다. 인수 0개도 가능하다. 오버로드와 중첩 함수 선언은 금지한다. 함수와 값의 이름 공간은 별개다. 전체 함수 서명을 수집한 뒤 본문을 검사하므로 선언 전 호출과 직접·상호 재귀가 가능하다. 함수는 진입점의 변수를 직접 참조하거나 입출력을 수행할 수 없다. 지역 배열과 지역 변경, 다른 함수 호출과 단언을 허용한다. 재귀 종료와 스택 한도는 프로그래머 책임이다.

`add: fn(int) -> int = lambda[bias: int](x: int) -> int: x+bias`는 선언 시점의 `bias` 값을 묶는다. 캡처 초기식은 바깥 범위에서 왼쪽부터 한 번씩 평가하며 이후 읽기 전용이다. 캡처한 소유 값을 복제하려면 `clone`을 적는다. 정적으로 대상이 정해지는 고차 함수에 전달할 수 있다. 암시적 캡처와 가변 참조 캡처, 함수 값 반환·컨테이너 저장은 허용하지 않는다.

반환식은 선언 타입과 일치해야 한다. 값 반환 함수는 모든 경로가 값을 반환해야 한다. `return` 또는 양쪽이 모두 반환하는 `if/else`를 인정한다. 루프는 0회 가능성을 보수적으로 남긴다. 최상위 `return`은 거부한다. 일반 함수와 Release 단언은 실행 여부와 무관하게 검사한다. 제네릭·고차 함수의 타입 조합은 특수화할 때 검사한다.

문장, 인수, 이항 피연산자와 배열의 하한·끝·초기값은 왼쪽부터 평가한다. 단락 연산의 오른쪽은 필요한 경우에만 평가한다. 저장 위치는 우변보다 먼저 한 번만 평가한다. print는 값마다 순서대로 계산해 출력한다. 같은 식 안의 첫 실패가 관측되어야 한다.

## 소스와 값

UTF-8 텍스트에서 식별자와 연산자는 ASCII다. 큰따옴표로 둘러싼 문자열은 바이트열이다. 문자열 밖에서 `#`부터 행 끝까지는 주석이다. 빈 줄과 주석 전용 행을 무시한다. 들여쓰기는 공백 수로 비교한다. 탭 들여쓰기는 오류다. 같은 블록의 들여쓰기는 일치해야 하며 새 블록에는 하나 이상의 문장이 필요하다. LF와 CRLF를 받는다. 세미콜론, 줄 연속, BOM은 지원하지 않는다.

`int`는 부호 있는 64비트, `bool`은 참·거짓이다. 소스의 정수 리터럴은 선행 0과 관계없이 10진수다. 크기 2⁶³은 **직접** 단항 `-` 뒤에 올 때에만 허용한다. 따라서 `-09223372036854775808`은 최솟값이다. `-(9223372036854775808)`의 괄호 안 양수는 범위 오류다. [수치 타입](TYPE_SYSTEM.md) 사이의 변환은 명시한다. 정수 나눗셈은 0 방향으로 절삭한다. `-7 / 3`은 -2, `-7 % 3`은 -1이다. 여러 오류가 가능하면 앞서 정의한 평가 순서에서 처음 발생하는 오류를 보고한다.

## 선언과 순회

`x = 3`은 보이는 이름이 없으면 현 블록에서 타입을 추론해 선언한다. 이름이 있으면 갱신한다. `x: int = 3`과 `read x: int`는 명시적 선언이다. 한 블록에서 중복 선언할 수 없고 안쪽 블록의 명시적 선언은 바깥 이름을 가릴 수 있다. 초기화식은 선언 직전의 환경을 사용한다. 반복 변수는 읽기 전용이다.

`a: int[n] = 7`은 [0,n), `int[L..<R]`은 [L,R), `int[L..=R]`은 [L,R]이다. 선언 시 논리 경계를 고정하고 초기값을 한 번 계산하여 모든 원소를 채운다. 닫힌 끝은 검사된 `R+1`로 정규화한다. 이 값이 int를 벗어나면 실패한다. 정규화한 끝이 시작과 같으면 빈 배열, 작으면 오류다. 길이 표현 또는 할당 실패도 진단한다. 음수 인덱스는 논리 좌표다. `indices(a)`는 논리 인덱스를 오름차순으로 순회한다.

`if`와 `while`의 조건은 bool이다. `for`의 범위와 `repeat` 횟수는 진입 시 한 번만 평가한다. 닫힌 끝 변환은 배열과 같다. 정규화한 끝이 시작 이하이거나 반복 횟수가 음수이면 0회다. `break`와 `continue`는 가장 가까운 반복문에만 작용한다. 복합 대입과 `maximize`, `minimize`는 변경 위치를 한 번 구한다. 배열 전체 대입·복사·출력은 금지한다.

## 선언형 동적 계획법

M8은 [DP 명세](DP.md)의 두 형태를 지원한다. `dp`는 현재 블록에 읽기 전용 정수 배열을 선언하고 그 자리에서 계산한다. 결과 이름을 생략하면 `dp`가 배열 이름이다. 함수 내부에서도 사용할 수 있다.

- `dp d[i: indices(a)] = max(d[j]+1 where j in lo(a)..<i and a[j]<a[i] default 1) choice p`는 각 i에서 이전 좌표를 오름차순으로 검사한다. 조건이 참일 때만 후보를 평가한다. `min`도 같은 순서다. 동률이면 첫 후보가 이기며 `p[i]`에 그 좌표를 남긴다. 후보가 없을 때만 기본식을 평가하고 `p[i]`에는 i를 남긴다.
- `dp g[i: r, j: c] = j then g[i-1,j]+1`은 0부터 시작하는 r행 c열 표를 행 우선으로 계산한다. 첫 행은 초기식만, 나머지 행은 전이식만 실행한다. 자체 표는 전이식에서 바로 앞 행만 읽을 수 있다.

[행·선형 점화식](DP_STRATEGIES.md)에는 내림차순 갱신과 행렬 거듭제곱이 추가된다. [의존 구조별 DP](DP_EXPANSION.md)는 DAG·자식에서 부모로 향하는 트리, 닫힌 구간, 부분집합을 지원한다. 각 선언의 자기 참조는 허용된 선행 좌표로 제한한다. 그래프의 끝점과 순환 여부는 실행 시 초기식 평가 전에 검사한다.

전략을 생략하면 `using reference`다. `using auto`와 이름 있는 DP 전략은 [변환 전제](OPTIMIZATION.md)를 만족할 때만 다른 구현을 선택한다. 문법·타입·의존성 오류와 알 수 없는 전략은 거부한다. 올바른 점화식이 변환 전제에 맞지 않으면 기준 구현을 사용한다. `--opt`의 상수 접기와 독립적이다.

## 문제 명세와 배열 축

선택적 [ProblemSpec v1](PROBLEM_SPEC.md)은 일반 함수·실행문 앞의 `problem:` 블록 한 개다. `import cpp`, `cpp { ... }`와 `extern cpp fn`은 이 블록 앞에도 올 수 있다. 필드마다 정수 값 구간 또는 배열 축을 지정한다. `each(a) in L..=R`은 앞서 선언한 배열의 원소 범위를 지정한다. 경계의 자유 변수는 해당 필드보다 먼저 선언한 스칼라만 가능하다. 값 구간은 비어 있으면 오류다. `time`·`memory`는 예산 메타데이터다. 필드는 입력 순서로 바인딩되며 일반 변수처럼 본문에서 변경할 수 있다. 본문에서 추가 `read`를 허용하지 않는다.

스키마가 있으면 두 프로필 모두 풀이에 진입하기 전에 한 사례의 입력을 검증하고 공백 뒤 EOF를 확인한다. 값 구간, 각 축의 하한과 끝, 길이·크기, 원소 순으로 검사한다. 배열 입력 순서는 마지막 축이 가장 빠르게 변하는 행 우선 순서다. 잘못된 정수와 제약 위반은 실행 오류다. 스키마가 없는 소스는 아래 명시적 `read` 규칙을 사용한다.

`domain row = 1..=n`은 선언 때 경계가 고정되는 명목 도메인이다. `for r in row:`의 r과 `index(row,x)` 결과는 해당 선언에 속하는 좌표다. `index`에서 x의 소속 범위는 실행 시 검사한다. 단순 대입으로 새 변수를 추론하면 좌표 타입이 유지된다. 명시적 int 선언, 정수 산술, 스칼라 함수 반환은 일반 int를 만든다. 서로 다른 도메인의 두 좌표를 이항 연산이나 이항 내장 함수에 직접 전달할 수 없다.

`a: int[row, -1..=m] = 0`은 두 축의 배열이다. `a[r,j]`처럼 축마다 한 좌표가 있어야 한다. 명목 축에는 선언 ID가 일치해야 하며 익명 축은 int 좌표를 받는다. 모든 인덱스 식을 왼쪽부터 한 번씩 평가한 뒤 축별 소속을 검사한다. 배열 생성의 모든 축 길이는 i64에 들어가야 한다. 역전은 오류이며 빈 축이 하나라도 있으면 저장 원소는 0개다. 전체 길이와 저장 한계는 할당 전에 검사한다. `len`은 총 원소 수, `sum`·`min`·`max`는 전체 원소를 대상으로 한다. `lo`·`end`·`indices`는 1차원 배열만 받는다. [타입과 비용](TYPE_SYSTEM.md)에 예를 정리했다.

## 입출력

`read`는 공백으로 분리된 정수 토큰을 요청한 수만큼 순서대로 읽는다. 한 토큰은 선택 부호 하나와 1개 이상의 ASCII 십진 숫자이며 int 범위 안에 있어야 한다. 공백은 ASCII 공백, 탭, LF, CR, VT, FF다. EOF는 마지막 숫자 바로 뒤에도 올 수 있다. `12x`, `1-2`, 빈 입력, 범위 초과는 두 프로필 모두 해당 read 행에서 실패한다. 요청한 토큰 뒤 공백으로 분리된 추가 입력은 소비를 강제하지 않는다. 배열은 논리 인덱스 증가 순으로 읽는다.

`print x, y`는 공백 한 칸으로 구분한 값과 줄바꿈을 출력한다. bool은 1 또는 0이다. 대화형 flush를 보장하지 않는다.

```text
read n, q: int
read a: int[1..=n]
p: int[0..=n] = 0
for i in indices(a):
    p[i] = p[i-1] + a[i]
repeat q:
    read l, r: int
    assert 1 <= l and l <= r and r <= n
    print p[r]-p[l-1]
```

## 내장 함수

|표현|결과와 전제|시간|
|---|---|---|
|`lo(a)`, `end(a)`, `len(a)`|시작, 배타 끝, 길이|O(1)|
|`sum(a)`|왼쪽부터 합산, 빈 합 0. 중간 합도 int 범위|O(n)|
|`min(a)`, `max(a)`|최소·최대, 빈 배열이면 오류|O(n)|
|`min(x,y)`, `max(x,y)`, `abs(x)`|int 반환. 최솟값의 절댓값은 표현 불가|O(1)|
|`gcd(x,y)`|음수가 아닌 최대공약수, (0,0)은 0, int 최솟값 인수는 오류|두 인수 모두 0이 아니면 O(log(min(∣x∣,∣y∣)+1)), 그 외 O(1)|

## 프로필과 제출

- Debug는 배열 접근, 덧셈·뺄셈·곱셈·부호 변경, 0 나눗셈·나머지, 최솟값을 -1로 나누거나 나머지를 구하는 경우와 `assert`를 검사한다. 진단은 표준 오류에 ez 행과 이유를 적고 종료 코드 2를 반환한다.
- Release는 `assert`를 타입 검사하되 조건과 진단을 출력 코드에서 제외한다. 0.2부터 배열 범위 위반·정수 오버플로·유효하지 않은 나눗셈은 두 프로필 모두 연산 전에 차단하고 종료 2로 처리한다. Release 진단은 간략할 수 있다. 입력·닫힌 끝·배열 생성·빈 배열 극값·gcd 인수 검사도 유지한다.
- 모든 전제와 단언을 만족하는 정상 실행에서 두 프로필의 관측 출력이 같아야 한다. 제출본은 실제 사용한 연산과 그 의존성만 담은 독립 C++20 번역 단위다. GCC/Clang 계열의 `__int128`과 `__builtin_{add,sub,mul}_overflow` 확장을 사용한다. MSVC 백엔드는 미지원이다.

## 자료구조와 C++ 연동

[자료구조 규칙](STDLIB.md)은 축, 초기화, 대표 선택, 갱신, 반열린 질의, 항등원과 중간 연산의 실패 조건을 정의한다. `unite`·`add`·`set`은 값을 만들지 않으며 호출문으로만 허용한다. 사용자 결합 함수의 도달성은 자료구조 선언부터 계산한다. 빈 범위와 축 끝을 별도로 검사한다. Release에서도 저장 범위와 정수 연산의 검사를 유지한다.

[연동 규칙](CPP_INTEGRATION.md)에 따라 최상위에서 헤더와 C++ 블록을 제공한다. `extern cpp fn`으로 공개한 전역 함수만 ez에서 호출한다. 스칼라와 원소를 빌려 쓰는 1차원 뷰를 허용한다. 값 반환 함수는 순수해야 하고, 가변 뷰는 `void` 호출문에 한정한다. 배열 뷰·저장소의 수명과 외부 코드의 안전성은 작성자가 보장한다. 함수 인자와 단락의 기존 평가 순서는 유지한다.

## 대화형 출력과 분석

`query cf1167b i, j`와 `answer cf1167b a, b, c, d, e, f`는 각각 `? `와 `! `를 먼저 쓴다. `query sphinx a, b, c`와 `answer sphinx x, y, z`에는 접두사가 없다. 모두 정수 인수를 왼쪽부터 평가해 공백으로 나누고 줄바꿈과 flush를 수행한다. 함수 안에서는 금지한다. 응답은 명시적 `read`로 받는다. 이 입출력 효과는 Release와 단일 C++20 제출본에도 남는다.

[비용 프로필](COST.md)은 Release의 동일한 IR로 상계와 한 입력의 횟수를 보고한다. `--static`에서는 네이티브 코드를 만들거나 실행하지 않는다. [대화 재생](INTERACTIVE.md)은 현재 풀이가 같은 바이트를 보냈을 때만 저장한 응답을 돌려준다. 두 채널 모두 자체 v1 규약을 사용한다. M6의 추적 형식과 계약 검사는 유지한다.

## CLI 계약

```text
ezc --version
ezc doctor [--json] [--cxx PATH]
ezc check FILE [--cxx PATH] [--debug|--release] [--opt] [--contracts|--explain]
ezc validate FILE [--count N] [--stats]
ezc generate FILE [--count N] [--seed S] [--boundary]
ezc plan FILE.ez [--json] [--strategy reference]
ezc analyze FILE.ez [--json] [--strategy reference]
ezc explain FILE.ez [--json] [--strategy reference]
ezc compare FILE.ez [--input IN] [--cxx PATH] [--json]
ezc emit FILE [--cxx PATH] [-o FILE] [--debug|--release|--trace] [--opt] [--strategy reference]
ezc export FILE [--cxx PATH] [--target cpp] [-o FILE] [--debug|--release] [--opt] [--strategy reference]
ezc build FILE [-o PROGRAM]
ezc run FILE [--input IN] [--expected OUT]
ezc profile FILE.ez [--static | --input IN] [--opt] [--cxx PATH] [--json]
ezc interact FILE --protocol cf1167b|sphinx [--seed S] [--hidden CSV] [--lie-at N --lie-value V]
                  [--delay-ms N] [--idle-ms N] [--record PATH | --sweep]
ezc interact FILE --replay PATH [--idle-ms N]
ezc trace FILE [--input IN] [--trace-limit N] [--cxx PATH] [--opt] [--json]
ezc verify FILE [--input IN] (--against REF | --expected OUT | --checker PROGRAM)
ezc stress FILE (--against REF | --checker PROGRAM) [--trials N] [--seed S] [--boundary]
ezc replay FILE --case DIR (--against REF | --expected OUT | --checker PROGRAM)
```

`build`부터 `replay`까지는 [실행 명세](EXECUTION.md)의 한도·프로필·조합·실패 규칙을 따른다. `--checker`에는 별도의 참조도 줄 수 있다. `--json`은 한 명령에 결과 객체 하나를 출력한다. CLI와 ez2cpp의 방출 버전은 모두 0.9.0이다.

`check FILE.ez --explain`은 [DP 선택 기록](DP.md)을 JSON으로 출력한다. `--contracts`와 동시에 쓸 수 없다. `profile`은 같은 결정을 `profile.dp`로 보고한다. [도구 진단](TOOLCHAIN.md) 명령 `doctor`는 프로젝트 없이 C++20 컴파일·링크·실행을 검사한다. 성공은 0, 실패는 2다.

`validate`는 입력을 검사하고 `--stats`에서 사례별 토큰·배열·예산 정보를 JSON 한 줄로 쓴다. `generate`는 스키마로 한 줄에 한 사례를 생성한다. 둘 다 컴파일 단계에서 전체 소스를 확인하고 풀이 본문을 실행하지 않는다. 실패는 종료 1이다. 기본 시드와 사례 수는 1이다. [지원 옵션·생성 예산·재현 규칙](PROBLEM_SPEC.md)을 따른다.

`.cpp`·`.cc`·`.cxx`와 혼합 프로그램의 `check`는 네이티브 컴파일러로 구문과 타입까지 확인한다. 정의 누락 등 링크 오류는 실제 빌드 또는 제출본 생성에서 확인한다. 이들 소스의 `emit`과 `export`는 헤더를 펼친 뒤 임시 디렉터리에서 링크를 검증하고 출력한다. `--cxx`로 지정한 경로, Windows 내장 도구, 시스템 컴파일러 순으로 선택한다. 순수 ez의 검사는 네이티브 도구 없이도 가능하다.

`export`는 `emit`과 동일한 C++20 백엔드를 사용한다. 대상 기본값은 `cpp`이며 다른 타깃은 거부한다. `--opt`는 안전한 정수 상수 접기를 추가한다. 함수 도달성 분석은 항상 적용한다. `check`는 구문·타입을 검사하며 출력 파일을 만들지 않는다. `emit`의 기본 프로필은 Release이며 프로필을 반복하면 마지막 선택을 쓴다. `-o`가 없으면 표준 출력이다. 소스 오류는 `ez:<행>:<열>: <이유>`로 표시한다. 명령·파일·컴파일 오류는 종료 1, 성공은 0이다. 출력 파일을 열기 전에 번역을 마치고 입력과 같은 파일을 가리키는 별칭(상대 경로와 하드 링크 포함)을 거부한다. 파일을 동시에 교체하는 다른 프로세스가 없다고 가정한다. 잘못된 프로그램으로 기존 출력물을 덮어쓰지 않는다. 쓰는 도중 발생한 장치 오류의 원자적 복구는 보장하지 않는다.

소스의 절대 경로나 시각에 의존하지 않는다. 동일한 컴파일러·소스·프로필에서 같은 플랫폼의 생성 파일은 바이트 단위로 일치해야 한다. `// ez:<행>`은 행 힌트이며 완전한 소스맵은 아니다.

### 이후 버전과의 경계

알고리즘 안의 `verify reference Direct`는 기준 구현을 지정한다. 소스 안에서 임의 함수 쌍의 검사 절차를 정의하는 `verify` 블록과 `require`는 제안이다. 문자열 집계, 구간 연산과 점화식의 변환은 등록된 규칙을 따른다. 임의 함수에서 대수 법칙을 추론해 최적화 코드를 합성하는 기능은 지원하지 않는다.
