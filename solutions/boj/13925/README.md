# BOJ 13925 · 수열과 쿼리 13

[문제 원문](https://acmicpc.net/problem/13925) · [입출력과 제한](problem.json) · [예제 입력](tests/sample.in) · [예제 출력](tests/sample.out)

[직접 구현](manual.ez)은 각 노드에서 합과 지연된 아핀 변환 `x ↦ a·x+b`를 관리한다. 덧셈은 (1,v), 곱셈은 (v,0), 대입은 (0,v), 항등원은 (1,0)이다. 길이 w, 합 s에 새 연산 (p,q)를 적용하면 합은 p·s+w·q, 새 태그는 (p·a,p·b+q)다.

합성 순서가 바뀌면 답이 달라진다. 부분 접근 전에 부모에 남은 연산을 양쪽 자식의 기존 연산 **뒤에** 합성한 후 부모 태그를 초기화한다. 각 단계에서 1,000,000,007로 나눈 나머지를 사용한다. 두 잉여의 곱에 최대 길이와 잉여의 곱을 더해도 1.001×10¹⁸보다 작으므로 `int` 범위에 들어간다.

구축에 O(N), 연산마다 O(log N), 저장에 O(N)이 든다. 예제의 질의 결과는 10, 69다. 별도 검사에서 대입으로 이전 갱신을 지우는 경우와 1,000,000,000을 곱한 뒤 부분 구간을 조회하는 경우를 대조했다.

## 로컬 검증

저장소 루트에서 다음과 같이 실행한다.

```sh
build/ezc run solutions/boj/13925/manual.ez --input solutions/boj/13925/tests/sample.in --expected solutions/boj/13925/tests/sample.out
python3 tests/test_intervals.py --ezc build/ezc --cxx g++ --problem 13925 --max
```

[검증기](../../../tests/test_intervals.py)의 seed 1099901로 컴파일러별 30건을 확인했다. 원문 예제 1과 작은 입력은 Debug·Release에 적용하고 [독립 C++20 기준본](reference.cpp)과 비교한다. 별도로 만든 소규모·난수 입력의 기대값은 Python 정수로 원소를 직접 갱신해 구한다. 최대 크기에서는 시작값이 같은 연속 구간을 만들고 그 경계에서만 갱신하도록 입력을 구성해 기대값을 계산했다. 이 경우에는 Release를 검사한다.

N=100,000, 연산 100,000개에서 로컬 시간·메모리가 원문 제한(2초, 512 MB) 이내였다. [GCC 기록](../../../benchmarks/results/ps-interval-test-gcc.json)과 [Clang 기록](../../../benchmarks/results/ps-interval-test-clang.json)은 WSL에서 측정했다. 백준에 제출하지 않았다.
