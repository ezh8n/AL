# M4 구현 계약

[ADR 0008](adr/0008-mixed-ps.md)의 수용 기준이다. 실제 검증 범위는 [검사 기록](TEST_REPORT.md)을 따른다.

## 독립 실행과 상호운용

`ezc check file.cpp [--cxx PATH]`는 C++20 문법과 타입을 검사한다. `ezc build`·`run`·`verify`·`stress`는 M3의 공통 실행기를 사용한다. 확장자는 `.cpp`·`.cc`·`.cxx`다. `ezc export FILE --target cpp`는 단일 제출본을 만든다. 네이티브 검사에 실패하면 기존 출력물을 보존한다. 정상적인 독립 C++ 파일의 빌드·실행에는 로컬 include를 원본 폴더 기준으로 찾는다.

```text
import cpp "team.hpp"
cpp {
    std::int64_t twice(std::int64_t x) { return 2*x; }
}
extern cpp fn twice(x: int) -> int
extern cpp fn order(a: mut int[]) -> void
extern cpp fn lookup(a: int[], x: int) -> int
```

파일 최상위의 C++ 선언과 정의를 하나의 번역 단위에 넣는다. `int`와 `bool`은 각각 `std::int64_t`와 `bool`이다. `int[]`와 `mut int[]`은 `ez::IntView`·`ez::MutIntView`로 받는다. `.values`는 `std::span`, `.lo`는 논리 하한이다. 저장소는 ez가 소유한다. 콜백에서 포인터나 뷰를 보관·재할당하지 않는다. `void` 호출은 문장으로만 쓴다. 반환값이 있는 C++ 함수는 순수해야 한다. 사용자 C++ 내부의 정수 연산, 예외와 STL 전제는 래퍼 작성자가 책임진다.

## 자료구조

모든 선언은 명목 도메인 `D`나 정수 길이·구간으로 논리 축 하나를 지정한다. 점 연산에는 해당 좌표, 구간 경계에는 일반 정수 또는 해당 좌표를 사용한다. 반열린 구간의 오른쪽 끝은 축의 배타 끝까지 허용한다. 복사 대입은 거부한다.

|선언|호출문|식|
|---|---|---|
|`d: dsu[D]`|`unite(d,u,v)`|`find(d,u)`, `same(d,u,v)`, `size(d,u)`|
|`f: fenwick[D]`|`add(f,i,delta)`|`prefix(f,r)`, `query(f,l,r)`|
|`t: segtree[D]`|`set(t,i,x)`|`query(t,l,r)`|

Fenwick과 세그먼트 트리는 기본적으로 합을 구하며 `= a`로 같은 크기의 1차원 배열에서 선형 구축할 수 있다. `t: segtree[D] using merge, 0`은 두 정수를 받아 정수를 반환하는 결합 함수와 정수 항등원을 지정한다. 구간은 [l,r)이며 빈 구간은 항등원이다. 범위 위반·저장 크기 초과·ez 정수 오버플로는 Release에서도 실패해야 한다.
