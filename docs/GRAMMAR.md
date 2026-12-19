# AL Core 0.2.0 문법

아래 EBNF는 유효한 소스의 구조다. 인용부호는 터미널, 대괄호는 선택, 중괄호는 반복이다. `NL`은 마지막 행의 EOF도 포함한다. 빈 파일은 허용한다. 첫 문장은 열 1에서 시작한다. 공백 들여쓰기의 증가와 기존 수준으로의 복귀가 `INDENT`와 `DEDENT`를 만든다. 한 줄에는 한 문장만 쓴다.

```ebnf
program     = { stmt | function } ;
function    = "fn", id, "(", [ param, { ",", param } ], ")", "->", scalar, suite ;
param       = id, ":", scalar ;
scalar      = "int" | "bool" ;
suite       = ":", NL, INDENT, stmt, { stmt }, DEDENT ;
stmt        = simple, NL
            | "if", expr, suite, [ "else", suite ]
            | "while", expr, suite
            | "repeat", expr, suite
            | "for", id, "in", ( range | "indices", "(", expr, ")" ), suite ;
simple      = "read", id, { ",", id }, ":", "int", [ shape ]
            | "print", expr, { ",", expr }
            | "assert", expr | "return", expr
            | "break" | "continue"
            | ( "maximize" | "minimize" ), expr, ",", expr
            | id, ":", ( "int", [ shape ] | "bool" ), "=", expr
            | expr, assign, expr ;
assign      = "=" | "+=" | "-=" | "*=" | "/=" | "%=" ;
shape       = "[", expr, [ ( "..<" | "..=" ), expr ], "]" ;
range       = expr, ( "..<" | "..=" ), expr ;
expr        = logicalAnd, { ( "or" | "||" ), logicalAnd } ;
logicalAnd  = equality, { ( "and" | "&&" ), equality } ;
equality    = order, { ( "==" | "!=" ), order } ;
order       = term, { ( "<" | "<=" | ">" | ">=" ), term } ;
term        = factor, { ( "+" | "-" ), factor } ;
factor      = unary, { ( "*" | "/" | "%" ), unary } ;
unary       = ( "+" | "-" | "!" | "not" ), unary | postfix ;
postfix     = atom, { "[", expr, "]" } ;
atom        = decimal | "true" | "false" | id | "(", expr, ")"
            | ( builtin | id ), "(", [ expr, { ",", expr } ], ")" ;
builtin     = "sum" | "min" | "max" | "len" | "lo" | "end" | "abs" | "gcd" ;
id          = ( letter | "_" ), { letter | digit | "_" } ;
decimal     = digit, { digit } ;
```

`letter`와 `digit`은 ASCII 영문자와 0–9다. 대소문자를 구분한다. `fn`·`return`을 제외하고 인용된 영문 단어는 예약어다. 긴 연산자를 우선 인식한다. `#` 주석 뒤는 해석하지 않는다. 수 리터럴의 부호는 단항 연산자로 처리하며 최솟값의 예외는 [명세](SPEC.md)에 있다.

- 대입 왼쪽은 변경 가능한 스칼라 위치여야 한다. 단독 이름의 첫 `=`만 암시적 선언이다. 배열 `read`에는 이름이 하나여야 한다. 인수 개수와 타입은 내장 함수별로 검사한다. `indices`는 순회 구문에서만 쓴다.
- 이항 연산은 각 단계에서 왼쪽 결합, 단항은 오른쪽 결합이다. `and`·`or`와 기호형은 단락 평가한다. 수학식 비교 연쇄 문법은 없다. `1 < x < 5`는 두 번째 비교의 왼쪽이 bool이라 실패한다. `1 == 1 == true`는 기존 규칙대로 `(1 == 1) == true`다. 구간은 `1 <= x and x <= 5`로 쓴다.
- `else`는 같은 들여쓰기의 직전 `if`에 속한다. 빈 블록, `elif`, `1..n`, `//`, `^`는 허용되지 않는다.

함수 정의의 `fn`과 반환문의 `return`만 문맥에 따라 구분한다. 이 두 이름은 기존 변수로도 허용한다. 함수 매개변수와 반환 타입은 스칼라로 제한한다.

## 설계 대상 문법 — 아직 미지원

M2 첫 실험은 파일 시작의 `problem:` 한 개와 이어지는 도메인 선언으로 제한한다. 아래는 제안 문법이다. 시간·용량은 상수와 단위를 붙여 쓰며 제약식은 먼저 읽은 필드만 참조한다.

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

문제 필드는 입력값을 바인딩하므로 같은 이름의 `read`를 반복하지 않는다. 일반 `read`와 스키마 자동 소비를 하나의 입력 스트림에서 섞는 규칙은 별도 명세까지 금지하는 안이다. M3 `verify`, M6 계약 및 M8 선언식은 각 단계에서 먼저 모호성·예약어 이행·오류 예제를 결정한다.
