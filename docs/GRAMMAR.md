# ez Core 0.9.0 문법

## 실전 트랙 추가 생성 규칙

아래 M8 표에 다음 형태를 합친다. 중괄호와 대괄호 표기는 기존 EBNF 규칙을 따른다.

```ebnf
modulePath  = id, { ".", id } ;
use         = "import", modulePath, NL
            | "from", modulePath, "import", binding, { ",", binding }, NL ;
binding     = id, [ "as", id ] ;
record      = "struct", id, ":", NL, INDENT, field, { field }, DEDENT ;
field       = id, ":", "int", NL ;
parameters  = "<", id, { ",", id }, ">" ;
borrow      = [ "mut" ], "int", "[", "]" ;
special     = id, "[", actual, { ",", actual }, "]", "(", [ arguments ], ")" ;
actual      = id | "int" | "bool" ;
arguments   = expr, { ",", expr } ;
```

가져오기는 선두에 둔다. `fn`의 이름 뒤에 선택적으로 `parameters`를 둔다. 함수 인자는 기존 스칼라 외에 읽기 전용 문자열, 구조체, 정수 배열 대여를 허용한다. 호출은 `pick[int,less](x,y)`와 같다. `p.x`와 `a[i].x`는 필드 선택이다. `v = vector()`는 지역 소유 벡터를 도입한다. `write`의 인수는 `print`와 같다. 문자열·실수·비트 규칙은 [명세](SPEC.md)에 있다.

아래 EBNF는 유효한 소스의 구조다. 인용부호는 터미널, 대괄호는 선택, 중괄호는 반복이다. `NL`은 마지막 행의 EOF도 포함한다. 빈 파일은 허용한다. 첫 문장은 열 1에서 시작한다. 공백 들여쓰기의 증가와 기존 수준으로의 복귀가 `INDENT`와 `DEDENT`를 만든다. 한 줄에는 한 문장만 쓴다.

```ebnf
program     = { foreign | external }, [ problem ], { stmt | function | external | foreign } ;
foreign     = "import", "cpp", quotedPath, NL | "cpp", "{", cppSource, "}", NL ;
external    = "extern", "cpp", "fn", id, "(", [ cparam, { ",", cparam } ], ")",
              "->", ( scalar | "void" ), NL ;
cparam      = id, ":", ( scalar | [ "mut" ], "int", "[", "]" ) ;
problem     = "problem", ":", NL, INDENT, field, { field }, DEDENT ;
field       = id, ":", "int", ( "in", limits | pshape ), NL
            | "each", "(", id, ")", "in", limits, NL
            | ( "time" | "memory" ), "=", decimal, unit, NL ;
unit        = "ns" | "us" | "ms" | "s" | "B" | "KiB" | "MiB" | "GiB" ;
pshape      = "[", paxis, { ",", paxis }, "]" ;
paxis       = bound, [ ( "..<" | "..=" ), bound ] ;
limits      = bound, ( "..<" | "..=" ), bound ;
bound       = product, { ( "+" | "-" ), product } ;
product     = signed, { "*", signed } ;
signed      = ( "+" | "-" ), signed | decimal | id | "(", bound, ")" ;
function    = "fn", id, "(", [ param, { ",", param } ], ")", "->", scalar, suite ;
param       = id, ":", scalar ;
scalar      = "int" | "bool" ;
suite       = ":", NL, INDENT, stmt, { stmt }, DEDENT ;
stmt        = simple, NL
            | "if", expr, suite, [ "else", suite ]
            | "while", expr, suite
            | "repeat", expr, suite
            | "for", id, "in", ( range | id | "indices", "(", expr, ")" ), suite ;
simple      = "domain", id, "=", range
            | recurrence
            | "read", id, { ",", id }, ":", "int", [ shape ]
            | "print", expr, { ",", expr }
            | "query", "cf1167b", expr, ",", expr
            | "answer", "cf1167b", expr, ",", expr, ",", expr, ",", expr, ",", expr, ",", expr
            | ( "query" | "answer" ), "sphinx", expr, ",", expr, ",", expr
            | "assert", expr | "return", expr
            | ( "contract" | "invariant" | "ensures" ), id, ",", expr, { ",", expr }
            | ( "decreases" | "sorted" | "monotone" | "nonnegative" ), id, ",", expr
            | "topological", id, ",", expr, ",", expr, ",", expr
            | "monoid", id, ",", id, ",", expr, ",", expr
            | ( "track" | "observe" ), id, ",", expr, ",", expr
            | "break" | "continue"
            | ( "maximize" | "minimize" ), expr, ",", expr
            | id, ":", ( "int", [ shape ] | "bool" ), "=", expr
            | id, ":", structure
            | id, "(", [ expr, { ",", expr } ], ")"
            | expr, assign, expr ;
recurrence  = "dp", [ id ], "[", id, ":", ( reduction | rows ), [ "using", strategy ] ;
reduction   = ( range | "indices", "(", expr, ")" ), "]", "=",
              ( "max" | "min" ), "(", expr, "where", id, "in", expr, "..<", equality,
              "and", expr, "default", expr, ")", [ "choice", id ] ;
rows        = expr, ",", id, ":", expr, "]", "=", expr, "then", expr ;
strategy    = "reference" | "tails" | "rolling" | "auto" ;
structure   = "dsu", "[", axis, "]"
            | "fenwick", "[", axis, "]", [ "=", expr ]
            | "segtree", "[", axis, "]", [ "using", id, ",", [ "-" ], decimal ], [ "=", expr ] ;
assign      = "=" | "+=" | "-=" | "*=" | "/=" | "%=" ;
shape       = "[", axis, { ",", axis }, "]" ;
axis        = expr, [ ( "..<" | "..=" ), expr ] ;
range       = expr, ( "..<" | "..=" ), expr ;
expr        = logicalAnd, { ( "or" | "||" ), logicalAnd } ;
logicalAnd  = equality, { ( "and" | "&&" ), equality } ;
equality    = order, { ( "==" | "!=" ), order } ;
order       = term, { ( "<" | "<=" | ">" | ">=" ), term } ;
term        = factor, { ( "+" | "-" ), factor } ;
factor      = unary, { ( "*" | "/" | "%" ), unary } ;
unary       = ( "+" | "-" | "!" | "not" ), unary | postfix ;
postfix     = atom, { "[", expr, { ",", expr }, "]" } ;
atom        = decimal | "true" | "false" | id | "(", expr, ")"
            | ( builtin | id ), "(", [ expr, { ",", expr } ], ")" ;
builtin     = "sum" | "min" | "max" | "len" | "lo" | "end" | "abs" | "gcd" ;
id          = ( letter | "_" ), { letter | digit | "_" } ;
decimal     = digit, { digit } ;
```

`letter`와 `digit`은 ASCII 영문자와 0–9다. 대소문자를 구분한다. `fn`, `return`, `problem`, `domain`, `each`, `time`, `memory`, 단위와 `index`는 해당 문맥에서만 특별하다. 기존 예약어 집합은 [파서](../compiler/parser.hpp)의 `reserved`에 있다. 긴 연산자를 우선 인식한다. `#` 주석 뒤는 해석하지 않는다. 수 리터럴의 부호는 단항 연산자로 처리하며 최솟값의 예외는 [명세](SPEC.md)에 있다.

- 대입 왼쪽은 변경 가능한 스칼라 위치여야 한다. 단독 이름의 첫 `=`만 암시적 선언이다. 배열 `read`에는 이름이 하나여야 한다. 인수 개수와 타입은 내장 함수별로 검사한다. `indices`는 `for` 순회와 1차원 `dp` 선언에서 쓴다.
- 이항 연산은 각 단계에서 왼쪽 결합, 단항은 오른쪽 결합이다. `and`·`or`와 기호형은 단락 평가한다. 수학식 비교 연쇄 문법은 없다. `1 < x < 5`는 두 번째 비교의 왼쪽이 bool이라 실패한다. `1 == 1 == true`는 기존 규칙대로 `(1 == 1) == true`다. 구간은 `1 <= x and x <= 5`로 쓴다.
- `else`는 같은 들여쓰기의 직전 `if`에 속한다. 빈 블록, `elif`, `1..n`, `//`, `^`는 허용되지 않는다.

`fn` 함수의 매개변수와 반환 타입은 스칼라다. `extern cpp fn`은 [외부 서명](CPP_INTEGRATION.md)에 한해 1차원 뷰 매개변수와 `void` 반환을 허용한다. 단독 호출문은 결과가 `void`여야 한다. [자료구조](STDLIB.md)의 `axis`는 하나이며 초기식은 배열 이름 또는 이를 감싼 괄호다.

`quotedPath`는 큰따옴표로 감싼 로컬 경로다. `cppSource`는 주석과 리터럴을 구분하며 중괄호가 균형을 이루는 C++20 원문이다. `foreign`은 들여쓰기 없는 최상위에서 먼저 추출한다. 따라서 `problem` 앞에도 올 수 있다. `extern cpp fn`도 입력을 소비하지 않으므로 `problem` 앞과 뒤에 둘 수 있다. C++ 안의 `#`은 전처리 지시문에 쓸 수 있다.

## 입력 명세와 명목 좌표

`problem` 안에 정수 또는 배열 필드가 하나 이상 필요하다. 단위는 예산 종류와 일치해야 한다. `bound`의 이름은 선행 정수 필드만 가리킨다. 일반 배열의 `axis`가 도메인 이름이면 그 선언의 범위를 쓴다. `for`의 단독 id는 도메인이다. `index(d,x)`는 d가 도메인일 때 명시적인 좌표 검사다. 다차원 배열은 한 쌍의 대괄호 안에서 모든 축을 지정한다.

```text
problem:
    n: int in 1..=200000
    a: int[1..=n]
    each(a) in -1000000000..=1000000000
    time = 2s
    memory = 512MiB
domain vertex = 1..=n
domain weight = -1000..=1000
dist: int[vertex] = 0
for v in vertex:
    print dist[v]
```

문제 필드는 입력값을 바인딩하므로 같은 이름의 `read`를 반복하지 않는다. 일반 `read`와 스키마 자동 소비는 함께 쓸 수 없다. 세부 사항은 [ProblemSpec](PROBLEM_SPEC.md)을 따른다.

## 문맥에 따라 해석하는 지시문

문장 시작의 `dp` 뒤에 이름 또는 `[이름:`이 오면 [점화식 선언](DP.md)이다. `dp[i: 1..=n] = ...`은 `dp dp[i: 1..=n] = ...`과 같다. `dp = 3`, `dp[i] = 3`은 대입 구문을 유지한다. `where`, `and`, `default`는 1차원 축약에서 필수이며 구분자 `and`를 `&&`로 바꿀 수 없다. 후보 범위는 선언한 하한부터 현재 좌표 직전까지로 고정한다. `choice`는 1차원에서만 `using` 앞에 쓴다. 2차원은 두 길이와 `then`이 필요하다. 점화식 전체를 한 줄에 쓴다.

계약과 관측 지시문은 문장 시작에 해당 단어와 식별자가 연속해서 올 때만 인식한다. `track = 1`처럼 기존 변수 이름은 유지한다. `invariant`·`decreases`·`ensures`는 루프 본문 시작에 연속해서 나타나야 한다. 불리언 검사에 붙이는 증거는 8개 이하다. [계약](CONTRACTS.md)과 [관측 지시문](TRACE.md)의 제약을 따른다.

`query`와 `answer`는 문장 시작에서 `cf1167b` 또는 `sphinx`가 뒤따를 때만 [대화형 출력](INTERACTIVE.md)으로 해석한다. 기존 `query(tree, l, r)`와 `query = 4`는 그대로 동작한다.
