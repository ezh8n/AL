# Studio에서 함수 조합과 구현 찾기

Windows ez Studio의 **Library**를 열거나 편집기에서 **Ctrl+Space**를 누른다. 단축키를 쓰면 커서 직전의 이름이 검색창에 들어간다. 빈 검색을 원하면 Library 버튼을 쓴다. 방향키로 후보를 고르고 **Enter**로 이름을 완성한다. **Go to L번호**를 누르면 현재 파일의 해당 줄로 이동한다. 이동만 하면 편집 내용과 저장한 실행 계획은 바뀌지 않는다.

## 예제에서 역할별로 이동하기

1. 빈 `.ez` 탭에서 Library에 `maze transitions`를 입력한다. **Load in empty editor**로 [미로 예제](../solutions/extra/2178/traversal.ez)를 연다.
2. Library를 다시 열고 `flood.step`을 검색한다. `Stage` 행에 전이 함수 `next_cell`의 서명, 호출 위치와 정의 위치가 표시된다. 같은 호출에 들어간 다른 콜백도 함께 표시된다.
3. **Go to L번호**를 누르면 `next_cell`의 정의로 이동한다. `flood.allow`와 `flood.goal`은 각각 `valid`와 `finish`로 연결된다. 함수 이름을 완성하려면 원하는 위치에서 **Ctrl+Space**를 다시 누른다.

표시하는 정보는 다음과 같다. 실제 화면에는 현재 선언의 줄 번호도 붙는다.

```text
flood
  key     → node_id[Maze]          fn(C,S) -> int
  degree  → four_moves[Maze,int]   fn(C,S) -> int
  step    → next_cell              fn(C,S,int) -> S
  allow   → valid                  fn(C,S) -> bool
  goal    → finish                 fn(C,S) -> bool
```

`affine actions`로 [지연 트리 예제](../solutions/extra/13925/aggregation.ez)를 열면 `range_apply.merge`, `range_apply.apply`, `range_apply.compose`를 검색할 수 있다. 위치별 인자의 이름과 타입은 선언된 함수 서명에서 읽는다. 이 예제에서 갱신 순서와 항등원이 만족해야 할 성질은 [집계 문서](AGGREGATION.md)에서 확인한다.

## 검색어와 표시 범위

| 검색어 | 찾는 내용 |
|---|---|
| `trait`, `impl`, `Combine::combine` | [트레이트](../examples/functions/traits.ez) 선언과 구현을 따로 표시한다. 구현에 대입한 파일 내 함수의 서명과 줄도 볼 수 있다. |
| `Fixed`, `const`, `Matrix.data` | [길이가 고정된 배열](../examples/m9/matrix.ez), 상수 타입 인자와 중첩된 필드 선언을 찾는다. |
| `enum`, `match`, `Command::Put` | [열거형](../examples/functions/commands.ez)과 각 생성자의 인자, 패턴에 묶인 이름을 찾는다. `Command::Put`은 검색용 이름이다. 삽입되는 이름은 `Put`이다. |
| `composition`, `partial`, `lambda`, `pipeline` | [조합 예제](../examples/functions/composition.ez)의 정적 콜백 선언, 입력·출력 타입과 식을 찾는다. `score`를 선택하면 함께 쓰인 함수의 선언을 최대 네 개 보여 준다. |
| `>>`, `\|>`, `=>`, `::` | 연산자 이름을 검색해 커서 위치에 넣는다. 기호는 자동 검색어에 포함되지 않으므로 검색창에 직접 쓴다. |
| `collect`, `distinct`, `Sequence` | [시퀀스 예제](../examples/m10/sequences.ez)에서 필터 조건과 인덱스·값 바인딩을 확인한다. |
| `ez.traversal`, `ez.aggregation`, `lazy_tree` | 모듈 공개 함수의 선언과 원본을 표시한다. **Complete & import**로 이름과 필요한 import를 삽입한다. |

[빌드 스크립트](../studio/build.rs)는 표준 모듈의 `.ez` 파일을 빌드 시 포함한다. [라이브러리 창](../studio/src/library.rs)은 줄 맨 앞에서 시작하는 공개 함수의 이름과 서명을 읽고 밑줄로 시작하는 비공개 함수는 개별 완성 후보에서 제외한다. 모듈을 추가한 뒤에는 Studio를 다시 빌드한다. 시간·공간 비용과 검증 상태는 카탈로그에 대응 항목이 있을 때만 표시한다.

## 한계와 확인 방법

[현재 파일 색인](../studio/src/composition_index.rs)은 창을 열 때 편집 중인 텍스트에서 만든다. 후보는 최대 1,024개이며 1,024바이트를 초과한 줄은 건너뛴다. 중첩된 괄호와 제네릭의 쉼표, 함수 반환 화살표, 문자열 안의 `#`를 구분한다. 같은 이름의 일반 변수는 처음 나타난 바인딩을 우선한다.

역할 연결은 현재 파일의 최상위 함수와 `import ez.모듈명`에서 확인한 한 줄짜리 서명 및 직접 호출을 대상으로 한다. 현재 파일에 선언한 이름 있는 콜백에 대해 이동 행이 생긴다. 가져온 콜백은 같은 호출의 역할 목록에서 확인하고 원본은 Library에서 찾는다. 선택적 import, 별칭, 메서드로 바꿔 쓴 호출, 복잡한 중첩식이나 미완성 선언은 일부 연결이 빠질 수 있다. 같은 이름의 다른 스코프나 문자열 안의 이름을 잘못 연결할 수도 있다. 타입 변수는 선언된 표기를 유지한다. 실제 타입 추론, 적법한 구현 선택, 소유권과 대수 법칙 확인은 별도 컴파일 및 검증이 필요하다.

```powershell
cargo test --offline --locked -p ez-studio library::
```

[회귀 검사](../studio/src/completion.rs)는 현재 버퍼의 선언 줄, 중첩 제네릭·콜백 인자, 한글 주석 뒤 이름 삽입, 조합 단계, 트레이트와 구현의 구분, 표준 모듈의 공개·비공개 판별과 import 중복 방지를 점검한다. 네이티브 컴파일러로 포함된 예제를 모두 검사하려면 `EZ_M5_EZC`에 최신 실행 파일을 지정한 뒤 `cargo test --offline --locked -p ez-studio native_language_examples -- --ignored`를 별도로 실행한다. 실제 창의 키보드 탐색과 성능 검사는 [Studio 설계](IDE_DESIGN.md)를 따른다.
