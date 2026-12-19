# BOJ 1395 · 스위치

[문제 원문](https://acmicpc.net/problem/1395) · [입출력과 제한](problem.json) · [예제 입력](tests/sample.in) · [예제 출력](tests/sample.out)

[직접 구현](manual.ez)은 트리마다 켜진 개수와 반전 여부를 둔다. 반전하지 않은 상태가 항등원이며 같은 스위치를 두 번 반전하면 원래 상태로 돌아온다. 길이 w 구간에 있던 켜진 스위치 수가 c이면 반전 뒤에는 w−c다.

부모의 반전이 자식에 전달되지 않은 채 남아 있을 수 있다. 부분 갱신 뒤에는 자식 둘의 합에 부모의 반전을 적용한다. 부분 질의에서는 구간 전체 길이 대신 질의와 실제로 겹치는 길이를 사용한다. 반전끼리는 순서를 바꿀 수 있어서 자식에 미리 전파할 필요가 없다.

구축에 O(N), 연산마다 O(log N), 저장에 O(N)이 든다. 예제에서 두 구간을 차례대로 반전하면 2번 스위치는 두 번 뒤집힌다. 처음 질의의 답은 1, 다음 질의의 답은 2다.

## 로컬 검증

저장소 루트에서 다음과 같이 실행한다.

```sh
build/ezc run solutions/boj/1395/manual.ez --input solutions/boj/1395/tests/sample.in --expected solutions/boj/1395/tests/sample.out
python3 tests/test_intervals.py --ezc build/ezc --cxx g++ --problem 1395 --max
```

[검증기](../../../tests/test_intervals.py)의 seed 1099901로 컴파일러별 24건을 확인했다. 원문 예제 1과 작은 입력은 Debug·Release에 적용하고 [독립 C++20 기준본](reference.cpp)과 비교한다. 별도로 만든 소규모·난수 입력의 기대값은 Python 정수로 원소를 직접 갱신해 구한다. 최대 크기에서는 시작값이 같은 연속 구간을 만들고 그 경계에서만 갱신하도록 입력을 구성해 기대값을 계산했다. 이 경우에는 Release를 검사한다.

N=100,000, 연산 100,000개에서 로컬 시간·메모리가 원문 제한(1초, 128 MB) 이내였다. [GCC 기록](../../../benchmarks/results/ps-interval-test-gcc.json)과 [Clang 기록](../../../benchmarks/results/ps-interval-test-clang.json)은 WSL에서 측정했다. 백준에 제출하지 않았다.
