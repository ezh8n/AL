# 사용자 정의 노드와 갱신 합성

[ez.aggregation](../stdlib/aggregation.ez)은 일반 제네릭과 [정적 함수 인자](STATIC_FUNCTIONS.md)로 작성한 순수 ez 모듈이다. 다음 여덟 풀이가 같은 모듈을 사용한다. 새 노드나 갱신에 맞춰 컴파일러를 변경할 필요가 없다. 기존 [자료구조](STDLIB.md)와 [BOJ 320](BOJ_320.md) 풀이는 유지했다.

## 갱신 순서를 직접 지정하는 예

```ez
import ez.aggregation

struct Change:
    mul: int
    inc: int

fn merge(a: int, b: int) -> int:
    return a+b

fn apply(total: int, f: Change, width: int) -> int:
    return total*f.mul+width*f.inc

fn compose(old: Change, new: Change) -> Change:
    return Change(old.mul*new.mul,old.inc*new.mul+new.inc)

tree = lazy_tree(4,0,Change(1,0))
range_apply(tree,0,4,Change(0,3),merge,apply,compose)
range_apply(tree,1,4,Change(2,1),merge,apply,compose)
print range_query(tree,0,4,merge,apply)
```

첫 갱신은 네 칸을 3으로 대입한다. 두 번째는 뒤의 세 칸에 각각 `2x+1`을 적용한다. 결과는 `3+7+7+7 = 24`다. 순서를 바꾸면 결과가 12가 된다. **`compose(old,new)`는 old를 먼저, new를 나중에 적용한다.** 대입을 표현하는 곱셈 계수 0과 아무것도 하지 않는 1을 구별해야 한다.

## 저장소와 함수

모든 인덱스는 0부터이고 구간은 `[l,r)`다. T는 노드, A는 갱신이며 스칼라·문자열·소유 컨테이너가 없는 사용자 구조체 등 복사 가능한 값으로 정한다. 연산은 `merge(T,T) -> T`, `apply(T,A,int) -> T`, `compose(A,A) -> A`다. 세 번째 apply 인자는 실제로 집계한 원소 수다. 같은 트리에는 처음부터 끝까지 같은 의미의 연산과 항등원을 전달한다. 함수 시그니처는 컴파일 시 확인되지만, 호출자가 같은 타입의 다른 의미를 가진 함수를 중간에 넘기는 것까지 막지는 않는다.

P는 1 이상이면서 n 이상인 최소 2의 거듭제곱이다. 비용은 원소와 연산의 비용이 상수일 때의 상한이다. 문자열 연결 등은 각 연산의 실제 길이 비용을 더한다.

| 호출 | 동작과 전제 | 비용 |
|---|---|---|
| `segment_tree(n,id)` | 일반 트리 `Tuple<int,Vector<T>,int>`를 만든다. n, 노드, P를 저장한다. | 시간·공간 O(P), 노드 2P칸 |
| `lazy_tree(n,id,idle)` | 지연 트리 `Tuple<int,Vector<T>,Vector<A>>`를 만든다. 마지막 벡터는 태그다. | 시간·공간 O(P), 노드 2P칸과 태그 P칸 |
| `segment_valid(t,l,r)` | `0 <= l <= r <= n`인지 반환한다. | O(1) |
| `segment_seed(t,i,value)` | 초기화 중 한 잎을 채운다. 건너뛴 잎은 id다. | O(1) |
| `segment_build(t,merge)` | 잎을 채운 뒤 한 번 호출해 부모를 만든다. 모든 잎이 id이면 생략 가능하다. | O(P) |
| `segment_set(t,i,value,merge)` | 일반 트리에서 한 칸을 대입하고 부모를 재계산한다. | O(log P), 추가 공간 O(1) |
| `segment_query(t,l,r,merge)` | 왼쪽 결과에는 뒤로, 오른쪽 결과에는 앞으로 병합한다. | O(log P), 추가 공간 O(1) |
| `range_apply(t,l,r,f,merge,apply,compose)` | 지연 트리의 각 원소에 f를 적용한다. | O(log P), 스택 O(log P) |
| `range_query(t,l,r,merge,apply)` | 지연 트리를 변경하지 않고 집계한다. | O(log P), 스택 O(log P) |

두 트리 타입은 구분된다. n은 음수가 아니고 점 인덱스는 `0 <= i < n`이어야 한다. 빈 구간의 결과는 id이고, 빈 구간 갱신은 효과가 없다. 내부 슬롯 0을 항등원으로 사용한다. 튜플 필드를 직접 고치거나 갱신 이후 다시 seed·build하지 않는다. 인덱스 전제는 Debug의 `assert`로 검사한다. Release에서도 외부 입력이 불확실하면 `segment_valid` 등을 사용해 먼저 검증한다.

지연 트리의 각 노드는 자기 태그까지 반영한 집계를 저장한다. 자식은 부모의 태그를 아직 받지 않았을 수 있다. 갱신할 때 일부만 겹치면 자식에 부모 태그를 먼저 전달하고 부모 태그를 idle로 되돌린다. 읽을 때는 자식 결과를 묶고 반환 경로에서 해당 교집합 길이만큼 부모 태그를 적용한다. 따라서 노드에 남은 태그는 자식 태그보다 나중에 작용한다. 갱신할 때 항등 태그도 전달할 수 있으므로 `apply(x,idle,w)=x`가 필요하다.

## 연산의 재사용과 조건

- `prefix_build(out,values,id,merge)`는 길이 n+1의 접두 집계를 `out: Vector<T>`에 쓴다. O(n) 시간과 저장소가 든다. `prefix_query(out,l,r,merge,inverse)`는 `merge(inverse(out[l]),out[r])`를 계산한다. 군이라면 교환법칙 없이도 O(1)에 구간값을 얻는다. 역원이 없는 병합은 접두값 조회만 가능하다.
- `sparse_build(out,values,merge)`는 n·bit_width(n)칸의 표를 채운다. `sparse_query(out,n,l,r,merge)`는 같은 n, 비어 있지 않은 유효 구간에서 두 블록을 겹쳐 읽는다. 결합법칙과 멱등성이 필요하다. 구축 O(n log n), 쿼리 O(1)이다. 두 build에서 out과 values는 별개의 벡터여야 한다.
- 순서가 있는 이항 연산은 `fn(T,T) -> T`로 전달한다. 결합법칙을 만족하는 반군, 항등원을 갖춘 모노이드, 역원을 갖춘 군을 호출 전제로 구분한다. `associative_on(xs,merge,eq)`, `commutative_on(xs,merge,eq)`, `idempotent_on(xs,merge,eq)`는 각각 O(s³), O(s²), O(s)에 표본 s개의 조합을 확인한다. `monoid_on(xs,id,merge,eq)`, `group_on(xs,id,merge,inverse,eq)`는 양쪽 항등원과 양쪽 역원을 단계적으로 확인한다. 두 함수 모두 O(s³)이다.
- `action_on(nodes,tags,idle,merge,apply,compose,eq_node,eq_tag)`는 태그 모노이드, 무효과 갱신, 갱신 순서와 연속 적용의 일치, 길이 1인 두 노드를 병합한 뒤 적용한 결과와 각 노드에 적용한 뒤 병합한 결과의 일치를 확인한다. 노드 s개, 태그 h개에 O(h³+s·h²+s²·h+s)이다. 노드 집계의 법칙은 별도로 확인한다.

**표본은 반례를 찾는 용도다.** 유한 검사로 모든 값의 닫힘·결합법칙·동등성이나 모든 길이의 분배법칙을 증명할 수 없다. 검사 결과로 전략을 자동 전환하지 않는다. 예를 들어 정수의 중간 합이 범위를 벗어나면 괄호에 따라 실패할 수 있고 부동소수점 덧셈은 반올림 때문에 결합법칙이 깨질 수 있다. 사용자 연산 자체의 경계·오버플로 조건을 따로 검토해야 한다.

## 여덟 적용 사례와 재사용량

각 문제 번호는 공개 문제 페이지로, 연산 이름은 순수 ez 풀이로 연결된다. 2042와 10999는 입력과 출력이 i64라도 중간 합이 범위를 넘을 수 있어 2⁶⁴ 잔여값으로 더한다. 최종 답이 i64 범위에 있다는 문제 조건에 따라 원래 답을 복원한다. 11505와 13925는 1,000,000,007로 나머지를 취해 곱과 합이 i64에 들어간다. 16993은 길이 0으로 빈 노드를 구분하므로 전부 음수여도 반드시 하나 이상을 선택한다.

| 문제 | 교체한 연산 | 공용 행 | 작성 행 | 연산·타입 행 | 콜백 / 사용자 타입 | 작성 토큰 |
|---|---|---:|---:|---:|---:|---:|
| [2042](https://acmicpc.net/problem/2042) | [합·점 대입](../solutions/extra/2042/aggregation.ez) | 42 | 15 | 2 | 1 / 0 | 111 |
| [10868](https://acmicpc.net/problem/10868) | [최솟값](../solutions/extra/10868/aggregation.ez) | 35 | 12 | 2 | 1 / 0 | 86 |
| [11505](https://acmicpc.net/problem/11505) | [나머지 곱](../solutions/extra/11505/aggregation.ez) | 42 | 15 | 2 | 1 / 0 | 110 |
| [10999](https://acmicpc.net/problem/10999) | [구간 덧셈·합](../solutions/extra/10999/aggregation.ez) | 61 | 18 | 4 | 2 / 0 | 155 |
| [1395](https://acmicpc.net/problem/1395) | [켜진 수·반전](../solutions/extra/1395/aggregation.ez) | 53 | 15 | 6 | 3 / 0 | 141 |
| [12844](https://acmicpc.net/problem/12844) | [길이 홀짝과 XOR](../solutions/extra/12844/aggregation.ez) | 61 | 19 | 4 | 2 / 0 | 159 |
| [13925](https://acmicpc.net/problem/13925) | [덧셈·곱셈·대입의 합성](../solutions/extra/13925/aggregation.ez) | 61 | 31 | 11 | 3 / 1 | 255 |
| [16993](https://acmicpc.net/problem/16993) | [최대 연속합 노드](../solutions/extra/16993/aggregation.ez) | 35 | 26 | 15 | 1 / 1 | 221 |

[측정 코드](../benchmarks/aggregation.py)는 빈 줄·주석을 빼고 호출 이름으로 도달 가능한 모듈 함수의 소스 행을 센다. 검사 전용 호출도 포함한다. 작성 행은 각 풀이 전체이고 연산·타입 행은 import를 제외한 첫 입력 전 선언이다. 여덟 풀이의 공용 행 비중은 **390/(390+151) = 72.09%**다. 공용 함수의 합집합을 한 번만 저장하면 87행이므로, 각 풀이에 공용 구현을 복사했을 경우보다 303/541 = 56.01% 적다. 작성 코드에서 대괄호 첨자는 0회였으며 입력 끝점 보정은 남아 있다. 2042에서 11505로 바꾸는 데는 병합 본문과 항등원 두 행이 바뀐다. 이 지표는 텍스트 공유량이고 런타임 절감률과는 독립적이다.

## 검증과 10999 실측

[테스트](../tests/test_aggregation.py)는 기존 [정수 직접 모형](../tests/test_intervals.py)에 최소·곱·연속합 독립 정답을 추가한다. 문제별 무작위 64건과 최대 규모 1건을 포함해 총 559건이다. 작은 연속합은 모든 비어 있지 않은 부분 배열을 검사한다. 추가 8건에서는 대입·합, 덧셈·최대, 접두 합, 희소표 최소, 비가환 문자열, 빈 구간과 잘못된 합성·길이 계산 반례를 확인한다. [GCC](../benchmarks/results/aggregation-tests-gcc.json)와 [Clang](../benchmarks/results/aggregation-tests-clang.json)의 Debug 및 Release에서 567건씩 총 2,268건이 일치했다. 타입 거부 6건과 Debug 범위 오류도 두 도구에서 확인했다. 모두 로컬 생성 입력이며 온라인 채점 결과는 없다.

[수기 C++](../solutions/boj/10999/reference.cpp), [템플릿 C++](../solutions/extra/10999/aggregation.cpp), [직접 ez](../solutions/boj/10999/manual.ez), [기존 ez.ds](../solutions/boj/10999/library.ez), [합성 ez](../solutions/extra/10999/aggregation.ez), [자동 ez](../solutions/extra/10999/auto.ez)를 비교했다. 입력 n=1,000,000에 갱신과 질의 각 10,000회다. 시간은 프로세스 시작·입출력을 포함한 중앙값(MAD) ms, 메모리는 측정 중 가장 높은 RSS MiB다.

| 구현 | GCC 시간 | Clang 시간 | RSS GCC / Clang | 원본 토큰 | 생성 C++ B | 실행 파일 B GCC / Clang | 빌드 ms GCC / Clang |
|---|---:|---:|---:|---:|---:|---:|---:|
| 수기 C++ | 151.16 (13.22) | 94.17 (6.55) | 71.91 / 71.84 | 753 | 해당 없음 | 21488 / 17288 | 1136 / 2131 |
| 템플릿 C++ | 135.87 (17.07) | 77.33 (5.29) | 27.24 / 27.19 | 970 | 해당 없음 | 21472 / 17336 | 1191 / 2336 |
| 직접 ez | 89.70 (5.41) | 54.51 (1.76) | 71.90 / 71.89 | 568 | 6480 | 17744 / 17968 | 1506 / 2432 |
| 기존 ez.ds | 102.72 (17.74) | 57.69 (1.57) | 71.91 / 71.91 | 130 | 6858 | 21816 / 17944 | 1157 / 2798 |
| 합성 ez | 73.24 (4.95) | 42.08 (1.35) | 27.23 / 27.20 | 155 | 12098 | 22216 / 22424 | 1188 / 2720 |
| 자동 ez | 57.02 (4.69) | 35.77 (2.20) | 26.06 / 26.04 | 117 | 3896 | 17808 / 18152 | 1083 / 2245 |

수기 C++ 대비 합성 ez의 시간 비율은 GCC 0.485, Clang 0.447이고 최대 RSS 비율은 모두 0.379다. n=32,768에서는 시간 0.843 / 0.736, 메모리 0.718 / 0.720이었다. 두 입력 모두 목표 1.20 안에 들었다. 템플릿 C++와 합성 ez는 2P칸의 노드와 P칸의 태그를 쓰고 입력을 잎에 직접 넣는다. 수기 C++는 입력과 4n+4칸짜리 배열 두 개를 보관한다. 자동 전략은 TwoFenwick이다. 입출력 구현과 메모리 배치, 호스트의 동시 작업이 달라 시간 차이를 순수한 콜백 비용으로 귀속할 수 없다. 합성 ez는 생성 C++ 및 실행 파일이 여섯 구현 중 큰 편이다. Release에서 정적 호출과 트리 참조 전달, 디버그 계측 문자열 부재를 확인했다. 모든 임시 객체 및 동적 할당의 소멸을 증명하지는 않았다.

[원자료 GCC 13.3](../benchmarks/results/aggregation-gcc.json)와 [Clang 18.1](../benchmarks/results/aggregation-clang.json)은 WSL2 Linux, Core Ultra 5 125H, C++20 `-O2` 기준이다. 빌드 3회의 중앙값에 ez 내보내기를 포함했다. [토큰 근사와 실행 도우미](../benchmarks/intervals.py)를 재사용해 실행 순서를 섞고 다음 회차에 역순으로 배치했다. 예열 2회와 측정 12회 모두 결과를 검증했다. 경과 시간과 RSS는 [Linux 측정기](../benchmarks/measure.cpp)로 수집했다.

```sh
python3 -B tools/embed_stdlib.py --check
for c in g++ clang++; do
    python3 -B tests/test_aggregation.py --ezc build/ezc --cxx "$c"
    python3 -B benchmarks/aggregation.py --ezc build/ezc --cxx "$c" --out "local-agg-$c.json"
done
```
