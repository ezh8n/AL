# 여러 선행 행이 필요한 점화식

[예제](../examples/functions/window_dp.ez)는 같은 열에서 한 행을 진행해 1점을 얻거나, 오른쪽 열에서 세 행을 건너와 4점을 얻는다. 0행은 열 번호가 점수다.

```ez
problem:
    h: int in 1..=1000
    w: int in 1..=10000
dp best[i: h, j: w] = j then when(i>=3 and j+1<w,max(best[i-1,j]+1,best[i-3,j+1]+4),best[i-1,j]+1) using auto
print best[h-1,0]
```

`check --explain`의 `dp`에서 `selected`는 `ring`이고 `reason`에는 `max_lag=3, ring_rows=3`이 나온다. `ring`은 결과에 기록하는 구현 이름이다. 소스에서는 `using auto`로 추론을 요청한다.

## 어떤 행을 재사용하는가

행 전이식은 자기 표의 `best[i-k,c]`만 읽을 수 있다. i는 해당 선언의 행 변수다. 이 문서는 k가 양의 정수 리터럴인 경우를 설명한다. [입력으로 거리를 정하는 전이](DYNAMIC_DP.md)는 양수성과 변경 여부까지 검사한다. 열 식 c의 내부도 검사한다. 초기식의 자기 참조와 현재 행·미래 행·거리 미확인 참조는 컴파일 오류다. 전이식은 1행부터 실행하므로 k보다 이른 행에서 읽지 않도록 `when`으로 보호할 수 있다.

- 모든 분기와 열 식에서 가장 큰 거리 D를 구한다. D가 1이면 [기존 직전 행 전략](DP_STRATEGIES.md)을 따른다.
- D가 2 이상이면 행 i를 `i % R`에 저장한다. `R=D`일 때 새 행과 같은 칸을 쓰는 선행 행은 i−D뿐이다. 열 j를 계산하는 시점에는 0부터 j 미만까지 새 값이 들어 있고 j부터는 이전 값이 남아 있다. 가장 오래된 행의 모든 접근이 j, j+c 또는 c+j이고 c가 음이 아닌 정수 리터럴이면 `auto`는 D행만 쓴다. 더 최근 행에는 이런 열 제약이 필요 없다.
- 가장 오래된 행의 열을 증명하지 못하거나 `using rolling`으로 별도 목적지를 요청하면 `R=D+1`로 잡는다. 원래 순서로 모든 셀을 계산하면서 행 전체를 주기적으로 덮는 이 규칙에 한정한 선택이다. 경로별로 도달 불가능한 식을 제거하거나 열의 순서를 바꿔 공간을 더 줄이지는 않는다.
- `using reference`, 전략 생략, `--strategy reference`, 다중 선행 행에 맞지 않는 `in_place`·`descending` 요청은 전체 표를 사용한다. 전체 표의 비음수 크기와 바이트 수를 증명하지 못하거나 D가 높이 상계 이상일 때도 전체 표를 유지한다. 계산 뒤에는 마지막 행 접근만 허용해야 축약할 수 있다. 과거 행, 표 전체, 좌표를 알 수 없는 관측은 계약·추적·실행되지 않는 분기까지 검사한다.

실제 저장 행 수는 `min(h,R)`이고 나머지 연산의 제수는 항상 R이다. 전이식에서 `i-k ≥ 1-D > -R`이므로 음수 행은 부호 있는 나머지 연산 뒤에도 같은 음수다. 초기 구간의 잘못된 접근은 그대로 실패한다. 열 검사, 산술 검사, 조건식의 지연 평가와 순회 순서도 유지한다. 셀당 일정한 비용인 식이라면 시간은 O(hw), 표의 공간은 O(min(h,R)·w)다.

## 대조 결과

[회귀 검사](../tests/test_window_dp.py)는 153가지 높이·폭에서 점화식 다섯 개의 최종 행 전체를 독립 Python 표와 대조한다. 두 프로필과 세 전략, IR 실행 표본, 할당량과 상계, 추적, 음수 행·잘못된 열·오버플로의 위치를 확인한다.

[측정기](../benchmarks/window_dp.py)의 입력은 1,000행과 10,000열이다. 세 행 이동은 한 행 이동 세 번보다 점수가 1 높고 출발 열도 1 커진다. 이동 횟수의 상한을 달성할 수 있으므로 정답은 `h-1 + 2*min((h-1)//3,w-1)`인 1,665다. 각 실행의 출력과 추가 크기 여섯 개를 이 식으로 검증한다.

| 전략 | 표의 칸 수 | [GCC 13.3](../benchmarks/results/window-dp-gcc.json) | [Clang 18.1](../benchmarks/results/window-dp-clang.json) |
|---|---:|---:|---:|
| `auto` 3행 | 30,000 | 23.57 ± 0.52 ms · 3.50 MiB | 31.23 ± 0.29 ms · 3.65 MiB |
| `rolling` 4행 | 40,000 | 23.00 ± 0.21 ms · 3.58 MiB | 30.80 ± 0.73 ms · 3.64 MiB |
| `reference` | 10,000,000 | 36.05 ± 0.52 ms · 79.47 MiB | 41.61 ± 1.29 ms · 79.51 MiB |

WSL Linux x86-64에서 `--release --opt` 및 C++20 `-O2`로 빌드했다. 전략별 예열 2회 뒤 순서를 교대한 6회의 경과 시간 중앙값 ± 중앙절대편차와 최대 RSS 중앙값이다. 실행 시작·입출력·다른 작업의 부하가 포함된다. 이번에는 두 도구 모두 4행의 시간이 가장 짧았고 3행의 논리적 저장 공간이 가장 작았다.

```sh
build/ezc check examples/functions/window_dp.ez --explain
python3 -B tests/test_window_dp.py --ezc build/ezc --cxx g++
python3 -B tests/test_window_dp.py --ezc build/ezc --cxx clang++
python3 -B benchmarks/window_dp.py --ezc build/ezc --cxx g++ --out build/window-gcc.json
python3 -B benchmarks/window_dp.py --ezc build/ezc --cxx clang++ --out build/window-clang.json
```
