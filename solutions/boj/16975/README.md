# BOJ 16975 · 수열과 쿼리 21

[문제 원문](https://acmicpc.net/problem/16975) · [입출력과 제한](problem.json) · [예제 입력](tests/sample.in) · [예제 출력](tests/sample.out)

[직접 구현](manual.ez)과 [라이브러리 구현](library.ez)은 원래 값을 유지하고 변화량의 차분만 Fenwick Tree에 모은다. 닫힌 구간 [l,r]에 k를 더하려면 차분의 l에 k를, r+1에 −k를 더한다. r이 마지막 좌표이면 뒤쪽 갱신은 생략한다. 원래 값에 해당 좌표까지의 차분 합을 더한 결과가 현재 값이다.

직접 구현은 양수 x의 가장 낮은 1비트를 `(bit_xor(x,x-1)+1)/2`로 얻는다. 라이브러리의 `prefix(change,l+1)`은 좌표 l을 포함한다. 최악의 경우에도 갱신값의 절댓값 합은 10¹¹ 이하여서 64비트 정수로 충분하다.

구축에 O(N), 연산마다 O(log N), 저장에 O(N)이 든다. 예제에서는 세 번째 값이 3에서 9로, 다시 7로 바뀐다. 양수와 음수 갱신 및 끝점 처리를 함께 확인할 수 있다.

## 로컬 검증

저장소 루트에서 다음과 같이 실행한다.

```sh
build/ezc run solutions/boj/16975/manual.ez --input solutions/boj/16975/tests/sample.in --expected solutions/boj/16975/tests/sample.out
python3 tests/test_intervals.py --ezc build/ezc --cxx g++ --problem 16975 --max
```

[검증기](../../../tests/test_intervals.py)의 seed 1099901로 컴파일러별 29건을 확인했다. 원문 예제 1과 작은 입력은 Debug·Release에 적용하고 [독립 C++20 기준본](reference.cpp)과 비교한다. 별도로 만든 소규모·난수 입력의 기대값은 Python 정수로 원소를 직접 갱신해 구한다. 최대 크기에서는 시작값이 같은 연속 구간을 만들고 그 경계에서만 갱신하도록 입력을 구성해 기대값을 계산했다. 이 경우에는 Release를 검사한다.

N=100,000, 연산 100,000개에서 로컬 시간·메모리가 원문 제한(2초, 512 MB) 이내였다. [GCC 기록](../../../benchmarks/results/ps-interval-test-gcc.json)과 [Clang 기록](../../../benchmarks/results/ps-interval-test-clang.json)은 WSL에서 측정했다. 백준에 제출하지 않았다.
