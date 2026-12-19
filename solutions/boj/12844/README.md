# BOJ 12844 · XOR

[문제 원문](https://acmicpc.net/problem/12844) · [입출력과 제한](problem.json) · [예제 입력](tests/sample.in) · [예제 출력](tests/sample.out)

[직접 구현](manual.ez)은 각 노드의 XOR 집계와 자식에 적용하지 않은 마스크를 따로 저장한다. 같은 값 두 개를 XOR하면 0이므로 k를 적용한 원소 수가 홀수일 때만 집계가 바뀐다. 결합과 갱신 합성의 항등원은 모두 0이다.

노드 전체를 갱신하면 길이가 짝수여서 집계가 그대로여도 마스크를 보존한다. 이후 더 짧은 질의가 그중 홀수 개만 읽을 수 있다. 부분 갱신과 부분 질의 양쪽에서 겹치는 원소 수의 홀짝을 확인한다. 이 문제는 0부터 시작하고 오른쪽 끝을 포함하므로 [i,j]를 [i,j+1)로 변환한다.

구축에 O(N), 연산마다 O(log N), 저장에 O(N)이 든다. 예제에서 처음 전체 XOR은 1이다. 세 원소에 9를 적용하므로 두 번째 답은 1 XOR 9인 8이다.

## 로컬 검증

저장소 루트에서 다음과 같이 실행한다.

```sh
build/ezc run solutions/boj/12844/manual.ez --input solutions/boj/12844/tests/sample.in --expected solutions/boj/12844/tests/sample.out
python3 tests/test_intervals.py --ezc build/ezc --cxx g++ --problem 12844 --max
```

[검증기](../../../tests/test_intervals.py)의 seed 1099901로 컴파일러별 29건을 확인했다. 원문 예제 1과 작은 입력은 Debug·Release에 적용하고 [독립 C++20 기준본](reference.cpp)과 비교한다. 별도로 만든 소규모·난수 입력의 기대값은 Python 정수로 원소를 직접 갱신해 구한다. 최대 크기에서는 시작값이 같은 연속 구간을 만들고 그 경계에서만 갱신하도록 입력을 구성해 기대값을 계산했다. 이 경우에는 Release를 검사한다.

N=500,000, 연산 500,000개에서 로컬 시간·메모리가 원문 제한(2초, 512 MB) 이내였다. [GCC 기록](../../../benchmarks/results/ps-interval-test-gcc.json)과 [Clang 기록](../../../benchmarks/results/ps-interval-test-clang.json)은 WSL에서 측정했다. 백준에 제출하지 않았다.
