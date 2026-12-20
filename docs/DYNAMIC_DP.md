# 입력 거리로 순환 행 수 정하기

어떤 입력에서는 직전 일곱 행이 필요하고 다른 입력에서는 네 행이면 충분할 수 있다. [두 종류의 점프](../examples/functions/dynamic_dp.ez)는 같은 실행 파일에서 입력 k와 p로 거리를 정한다.

```ez
problem:
    h: int in 1..=1000
    w: int in 1..=10000
    k: int in 1..=h
    p: int in 1..=h
dp best[i: h, j: w] = j then max(max(best[i-1,j]+1,when(i>=k and j+1<w,best[i-k,j+1]+k+1,0)),when(i>=p and j>0,best[i-p,j-1]+p+2,0)) using auto
print best[h-1,0]
```

`build/ezc check examples/functions/dynamic_dp.ez --explain`의 `dp` 항목에서 `selected`는 `ring`이며 `reason`에 `ring_rows=max(1,k,p+1)`과 `ring_rows_upper=1001`이 나온다. 실제 할당 행 수는 `min(h,R)`이다. h=1,000일 때 k=7·p=3이면 R=7, k=3·p=7이면 R=8, 둘 다 3이면 R=4다. 예제는 표를 읽기 전 `when`으로 초기 행과 양쪽 가장자리를 처리한다.

## 조건과 대체 경로

- 행 전이식은 같은 행 변수 i에서 양의 정수 리터럴 또는 변경되지 않는 양의 정수 입력을 뺀 좌표만 허용한다. 입력의 `problem:` 하한은 양의 정수 리터럴이어야 한다. 상한은 앞에서 읽은 h로 정해도 된다. 입력의 값은 실제로 검사한다.
- [의미 검사](../compiler/sema.hpp)에서 행 식의 형태를 확인하고 [행 계획기](../compiler/dp.hpp)에서 입력의 심벌과 수정 여부를 확인한다. `k += 0`, 병렬 대입, `with`, 실행되지 않는 분기나 선언 뒤의 대입도 수정으로 본다. 입력과 이름이 같은 반복 변수, 일반 `read`, 0을 허용하는 입력, 임의의 식은 양의 거리로 인정하지 않는다. 이 경우 기준 모드에서도 의존성 오류가 난다.
- 거리 자체는 안전해도 표 크기의 상계 또는 계산 후 마지막 행만 관측한다는 조건을 입증하지 못하면 전체 표를 유지한다. 과거 행을 계약·추적에서만 관측해도 마찬가지다. `k+1`의 안전성은 리터럴 상한이나 범위가 확인된 앞선 필드의 상한으로 판정한다. i64를 넘을 수 있으면 전체 표로 돌아간다.
- 전략을 생략하거나 `using reference` 또는 `--strategy reference`를 지정하면 기준 전개를 쓴다. 동적 거리에 `in_place`·`descending`을 명시해도 기준 전개를 쓴다. [고정 거리](WINDOW_DP.md)만 사용하는 표의 기존 선택은 그대로다.

## 가장 오래된 행을 덮어써도 되는 이유

거리 d의 셀은 R이 d보다 크면 쓰기 행과 다른 위치에 있다. R=d일 때는 같은 행을 덮어쓰므로 열이 중요하다. 열 j의 결과를 쓰기 직전에는 j 미만만 갱신된 상태다. 읽는 열이 j, j+c 또는 c+j이고 c가 음이 아닌 정수 리터럴이면 R≥d로 충분하다. 다른 열 식에는 R≥d+1을 요구한다. `auto`는 같은 거리의 모든 조건과 열 식 내부의 추가 읽기까지 포함해 요구량의 최댓값을 구한다. 따라서 여러 입력의 거리 순서가 바뀌거나 같은 거리의 조건이 겹쳐도 안전하다. `using rolling`은 모든 거리에 1을 더해 쓰기 행을 분리한다.

행 수 R을 한 번 계산하고, 각 행에서 같은 거리의 물리 행 번호를 하나만 계산한다. 저장 길이가 더 짧아도 나머지 연산에는 R을 쓴다. 전이식에서 i≥1이고 1≤d≤R이므로 음수 좌표는 −R보다 크다. 따라서 부호 있는 `(i-d)%R`은 잘못된 좌표를 그대로 남긴다. 첫 행에서 행 번호를 미리 계산할 때도 i−d는 i64 범위 안이다. 셀 읽기·열 식·분기·산술 검사는 원래 평가 지점에 남는다.

서로 다른 거리의 개수가 q인 고정된 점화식에서 행 번호 계산은 행당 O(q), 임시 스칼라는 O(q), 표는 `min(h,R)·w`칸이다. 표 전체를 행 순서대로 방문하는 횟수는 그대로다. `profile`의 `array_cells`는 선언 입력의 상계와 해당 실행에서 실제 사용한 칸 수를 구분한다. 예제는 상계 10,000,000칸, `1000 10000 7 3` 입력에서는 70,000칸이다.

## 검증과 실측

[회귀 검사](../tests/test_dynamic_dp.py)는 거리 쌍을 모두 바꿔 가며 109가지 크기·거리 조합에서 점화식 다섯 개의 마지막 행 전체를 독립 Python 표와 대조한다. Debug·Release와 세 전략, IR 실행 표본, 셀 상계·관측값, 추적, 음수 행·잘못된 열·오버플로·잘못된 입력의 실패 위치도 검사한다.

[측정기](../benchmarks/dynamic_dp.py)는 점화식과 다른 방법으로 정답을 구한다. 열 0에 도착하기까지 왼쪽으로 u번, 오른쪽으로 v번 점프하면 시작 열은 u−v다. 폭이 2 이상이면 시작 열부터 0까지 왼쪽으로 간 뒤 오른쪽·왼쪽 점프를 묶어서 나머지 이동을 할 수 있다. `0 ≤ u−v < w`, `ku+pv ≤ h−1`을 만족하는 횟수 중 `h−1+2u+v`의 최댓값을 구한다. 폭이 1일 때는 점프가 불가능하다. `1000 10000 7 3`은 u=100, v=99로 1,298점이다.

| 전략 | 실제 표 크기 | [GCC 13.3](../benchmarks/results/dynamic-dp-gcc.json) | [Clang 18.1](../benchmarks/results/dynamic-dp-clang.json) |
|---|---:|---:|---:|
| `auto` 7행 | 70,000칸 | 60.57 ± 0.52 ms · 3.59 MiB | 86.91 ± 3.72 ms · 3.54 MiB |
| `rolling` 8행 | 80,000칸 | 60.45 ± 0.59 ms · 3.65 MiB | 83.49 ± 1.73 ms · 3.61 MiB |
| `reference` 1,000행 | 10,000,000칸 | 90.84 ± 3.68 ms · 79.51 MiB | 100.60 ± 3.45 ms · 79.44 MiB |

WSL Linux x86-64에서 `--release --opt` 및 C++20 `-O2`로 빌드했다. 예열 2회 뒤 세 전략의 여섯 순열을 한 번씩 실행했다. 표에는 경과 시간의 중앙값 ± 중앙절대편차와 실행별 최대 RSS 중앙값을 적었다. 프로세스 시작과 입출력을 포함하며 호스트의 다른 작업과 부하를 공유했다. 이번 측정에서 `auto`는 가장 적은 칸을 사용했고 두 도구 모두 `rolling`의 시간 중앙값이 조금 낮았다. JSON에는 순서별 원자료와 입력·출력·소스·생성 C++·도구의 SHA-256을 남겼다.

```sh
python3 -B tests/test_dynamic_dp.py --ezc build/ezc --cxx g++
python3 -B tests/test_dynamic_dp.py --ezc build/ezc --cxx clang++
python3 -B benchmarks/dynamic_dp.py --ezc build/ezc --cxx g++ --out build/dynamic-gcc.json
python3 -B benchmarks/dynamic_dp.py --ezc build/ezc --cxx clang++ --out build/dynamic-clang.json
```
