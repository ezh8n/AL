# 수학·동적 계획법·비트 집합·좌표 압축

표준 모듈의 함수 본문은 저장소의 `stdlib/*.ez`로 관리한다. `ezc`에 내장된 소스를 사용하므로 제출 시 모듈 경로를 별도로 설정하지 않아도 된다. 함수에 넘기는 배열은 명목 축이 없는 1차원 `int[]`다. 여러 인수 가운데 하나라도 변경 가능한 배열이면 그 배열을 다른 인수로 함께 넘길 수 없다. 길이가 같은 두 배열의 하한은 달라도 된다.

`assert`로 쓴 사전 조건은 Debug에서 검사한다. Release는 이 검사를 생략하므로 호출자가 조건을 충족해야 한다. 정수 연산의 오버플로, 배열 범위, 0으로 나누기와 잘못된 이동 횟수는 두 프로필에서 검사한다. 명시적 `wrapping_sub`는 64비트 순환 뺄셈이다.

## [ez.math](../stdlib/math.ez)

| 호출 | 결과와 조건 | 시간 |
|---|---|---|
| `gcd(a,b)` | 내장 최대공약수. 부호와 무관하며 두 입력이 0이면 0이다. 최솟값 −2⁶³은 받지 않는다. | O(log(max(2, min(\|a\|,\|b\|)))) |
| `lcm(a,b)` | 한 값이라도 0이면 0이다. 나머지는 gcd로 먼저 나눈 뒤 곱한다. 두 피연산자가 gcd 범위에 들고 결과가 부호 있는 64비트에 들어야 한다. | gcd와 같음 |
| `floor_div(a,b)`, `ceil_div(a,b)` | 음수에서도 각각 내림·올림. 0으로 나누거나 −2⁶³을 −1로 나눌 수 없다. | O(1) |
| `mod_normalize(x,m)` | 양수 m에 대해 0 이상 m 미만의 나머지 | O(1) |
| `mod_pow(x,e,m)` | 음이 아닌 정수 지수 e의 거듭제곱 나머지. 지수 0은 1 mod m이다. | O(log(e+2)) |
| `factorial_mod(n,m)` | n ≥ 0의 n! mod m. n ≥ m이면 즉시 0 | O(n+1) |
| `binomial_prime(n,k,p)` | 소수 p와 0 ≤ n < p가 전제다. 범위 밖 k는 0이다. | O(min(k,n−k) + log p), 유효한 k 기준 |
| `prime_sieve(flag)` | 하한이 0인 배열 전체를 덮어쓴다. i가 소수이면 flag[i]는 1, 나머지는 0이다. 배열 길이 미만의 소수 개수를 반환한다. | 길이 n일 때 O(n log log n) |

거듭제곱·팩토리얼·이항계수 함수는 법을 1 이상 3,037,000,500 이하로 제한한다. 두 나머지의 곱이 64비트에 들어가는 범위다. 이항계수의 법은 2 이상이어야 하며 소수 여부를 호출자가 보장한다. 분모의 역원이 올바른지 검사하는 Debug 단언은 소수 판정 기능이 없다. 체의 출력 배열을 제외하면 각 함수의 추가 공간은 O(1)이다.

## [ez.dp](../stdlib/dp.ez)

| 호출 | 결과와 조건 | 시간 | 보조 공간 |
|---|---|---|---|
| `lis_length(a)` | 엄격 증가 부분 수열의 최대 길이. 같은 값은 길이를 늘리지 않는다. | O(n log(n+1)) | O(n) |
| `lis_restore(a,path)` | 최대 길이 k를 반환하고 path의 첫 k칸에 원래 배열의 논리 인덱스를 쓴다. path의 길이는 n 이상이어야 한다. | O(n log(n+1)) | O(n) |
| `knapsack01(weight,value,W)` | 총 무게 W 이하에서 얻는 최대 가치. 무게와 W는 음이 아니며 빈 선택도 허용한다. 물건은 한 번씩 쓸 수 있다. | O(n(W+1)+W) | O(W+1) |
| `lcs_length(a,b)` | 두 정수 수열의 최장 공통 부분 수열 길이. 짧은 쪽을 한 행으로 둔다. | O((n+1)(m+1)) | O(min(n,m)+1) |
| `kadane(a)` | 비어 있지 않은 수열에서 비어 있지 않은 연속 부분 수열의 최대 합 | O(n) | O(1) |

배낭은 용량을 큰 쪽부터 갱신한다. 무게가 0이어도 한 물건의 가치가 두 번 누적되지 않는다. LIS·LCS는 빈 입력에서 길이 0을 반환한다. `lis_restore`가 고른 정답은 여러 최적 경로 중 하나다. 문자열을 LCS에 쓰는 예제는 영문 입력을 바이트 배열로 바꾸므로 UTF-8의 문자 수와 바이트 수가 다른 입력에는 용도를 확인해야 한다.

## [ez.bit](../stdlib/bit.ez)

`has_bit(mask,i)`, `with_bit(mask,i)`, `without_bit(mask,i)`, `toggle_bit(mask,i)`는 각각 조회·설정·해제·반전을 수행한다. 원래 정수는 변경하지 않는다. 비트 번호는 최하위 0부터 부호 비트 63까지다. `low_mask(n)`는 하위 n개 비트를 켠다. n은 0부터 64까지이고 `low_mask(64)`의 결과는 −1이다.

`next_submask(mask,sub)`는 sub의 모든 비트가 mask에 포함될 때 다음으로 작은 부분 마스크를 반환한다. 순서는 부호 없는 정수 기준이며 0에서는 계속 0을 반환한다. 각 호출은 O(1)이다. 모든 부분 마스크를 방문하려면 0에서 멈춘다.

```ez
import ez.bit
mask = 10
sub = mask
while true:
    print sub
    if sub == 0:
        break
    sub = next_submask(mask,sub)
```

긴 집합은 정수 배열의 모든 비트를 사용한다. 비트 i는 하한부터 i/64번째 칸의 i%64번째 비트다. `bitset_mark(a,i)`, `bitset_clear(a,i)`, `bitset_test(a,i)`는 O(1)이다. `bitset_count(a)`는 전체 원소 수를 센다. `bitset_union(a,b)`, `bitset_intersect(a,b)`, `bitset_xor(a,b)`는 길이가 같은 두 배열의 합집합·교집합·대칭차를 a에 쓴다. 개수와 집합 연산은 정수 칸 수에 비례한다. 사용하지 않는 마지막 칸의 상위 비트는 0으로 유지한다.

## [ez.util](../stdlib/util.ez)

`compress(a,ranks,keys)`는 길이가 같은 세 배열을 받아 서로 다른 값의 개수 k를 반환한다. a를 유지하면서 ranks에 위치별 0 기반 순위를 쓰고 keys의 앞 k칸에 중복 없는 정렬값을 쓴다. 남은 칸은 마지막 정렬값으로 채워 이진 탐색 순서를 보존한다. 빈 입력에서는 0을 반환한다. 크기 n 기준 시간은 O(n log(n+1))이고 두 출력 배열 외의 보조 공간은 O(1)이다.

```ez
from ez.util import compress
read a: int[-2..<3]
rank: int[len(a)] = 0
keys: int[len(a)] = 0
k = compress(a,rank,keys)
print k
for i in indices(rank):
    print rank[i], keys[rank[i]]
```

입력이 `5 5 -2 5 0`이면 k는 3이고 순위는 차례로 2, 2, 0, 2, 1이다.

## 비교 풀이와 재현

| BOJ | 직접 작성한 풀이 | 모듈 사용 |
|---|---|---|
| 11401 | [곱과 거듭제곱](../solutions/boj/11401/manual.ez) | [binomial_prime](../solutions/boj/11401/library.ez) |
| 12015 | [DP 식과 tails 전략](../solutions/boj/12015/manual.ez) | [lis_length](../solutions/boj/12015/library.ez) |
| 12865 | [역순 용량 갱신](../solutions/boj/12865/manual.ez) | [knapsack01](../solutions/boj/12865/library.ez) |
| 9251 | [전체 표](../solutions/boj/9251/manual.ez) | [lcs_length](../solutions/boj/9251/library.ez) |

```sh
python3 tools/embed_stdlib.py --check
python3 tests/test_dp_math.py --ezc build/ezc --cxx g++
python3 tests/test_dp_math.py --ezc build/ezc --cxx clang++
```

[검증 코드](../tests/test_dp_math.py)는 실제 네이티브 프로그램의 Debug·Release 출력과 독립적인 파이썬 계산을 대조한다. 고정 시드로 프로필마다 80개 입력 묶음을 생성한다. LIS 복원은 인덱스 범위, 순서, 값의 엄격 증가와 최적 길이를 따로 판정한다. 잘못된 입력은 Debug 12종과 Release에서 실행 오류가 보장되는 6종을 확인한다. 온라인 제출 결과는 포함하지 않는다.
