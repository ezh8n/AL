# BOJ 2042 · 구간 합 구하기

[문제 원문](https://acmicpc.net/problem/2042) · [입출력과 제한](problem.json) · [예제 입력](tests/sample.in) · [예제 출력](tests/sample.out)

[직접 구현](manual.ez)은 잎을 배열 뒤쪽 N칸에 놓는다. 구간을 반열림으로 바꾼 뒤 양 끝의 홀수 인덱스에 해당하는 조각을 합산하고 부모로 올라간다. 한 점을 바꿀 때도 그 잎의 조상만 다시 계산한다. [라이브러리 구현](library.ez)은 `segtree[1..=n] using merge, 0`에 원소를 넣고 `set`과 `query`를 쓴다.

점 대입은 이전 값과의 차를 구하지 않는다. 입력과 출력이 부호 있는 64비트여도 내부 노드의 합은 그 범위를 벗어날 수 있어 두 구현 모두 `wrapping_add`로 2⁶⁴에 대한 잉여를 보관한다. 덧셈은 이 연산에서도 결합법칙을 만족하고 항등원이 0이다. 정답의 범위 보장 덕분에 최종 비트열은 정확한 부호 있는 답을 나타낸다.

구축에 O(N), 연산마다 O(log N), 저장에 O(N)이 든다. 예제에서는 세 번째 값을 6으로 바꾼 뒤 합이 17, 다섯 번째 값을 2로 바꾼 뒤 합이 12다. 별도 경계 입력에서 양수 두 개의 부분합이 64비트 범위를 초과하고 다른 음수로 상쇄되는 경우를 검사했다.

## 로컬 검증

저장소 루트에서 다음과 같이 실행한다.

```sh
build/ezc run solutions/boj/2042/manual.ez --input solutions/boj/2042/tests/sample.in --expected solutions/boj/2042/tests/sample.out
python3 tests/test_intervals.py --ezc build/ezc --cxx g++ --problem 2042 --max
```

[검증기](../../../tests/test_intervals.py)의 seed 1099901로 컴파일러별 30건을 확인했다. 원문 예제 1과 작은 입력은 Debug·Release에 적용하고 [독립 C++20 기준본](reference.cpp)과 비교한다. 별도로 만든 소규모·난수 입력의 기대값은 Python 정수로 원소를 직접 갱신해 구한다. 최대 크기에서는 시작값이 같은 연속 구간을 만들고 그 경계에서만 갱신하도록 입력을 구성해 기대값을 계산했다. 이 경우에는 Release를 검사한다.

N=1,000,000, 연산 20,000개에서 로컬 시간·메모리가 원문 제한(2초, 256 MB) 이내였다. [GCC 기록](../../../benchmarks/results/ps-interval-test-gcc.json)과 [Clang 기록](../../../benchmarks/results/ps-interval-test-clang.json)은 WSL에서 측정했다. 백준에 제출하지 않았다.
