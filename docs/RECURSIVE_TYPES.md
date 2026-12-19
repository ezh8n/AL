# 소유권을 갖는 재귀 자료형

`Box<T>`는 비어 있거나 T 한 개를 소유한다. 구조체 필드에서 Box를 지나는 순환은 크기가 정해진다. 값 자체의 직·간접 순환, 인자 타입이 끝없이 늘어나는 전개, 빌린 Slice의 저장은 거부한다. 기존 사용자가 Box라는 구조체를 선언한 경우 그 선언을 우선한다.

```ez
struct Node<T>:
    item: T
    next: Box<Node<T>>

fn total(p: Box<Node<int>>) -> int:
    if empty(p):
        return 0
    return unbox(p).item + total(unbox(p).next)

head = Box(Node(7, Box[Node[int]]()))
print total(head)
```

- `Box[T]()`는 빈 연결이다. `Box(value)`는 새 값의 소유권을 받아 한 노드를 할당한다. `empty`와 `unbox`는 O(1)이다. 빈 연결의 투영은 두 프로필 모두 위치가 있는 실행 오류다.
- 기존 값을 다른 소유자에 복제하려면 `clone`을 쓴다. `front`, `back`, `top`으로 기존 소유값을 투영한 경우에도 `clone(front(v))`처럼 복제를 명시한다. 비용은 재귀적으로 복제하는 원소와 저장 공간에 비례한다. 함수 매개변수는 기본 읽기 전용 대여다. 대여한 하위 값은 소유자 밖으로 유출할 수 없다.
- `swap_boxes(a,b)`는 타입이 같고 독립된 두 소유자의 쓰기 가능한 연결을 O(1)에 교환한다. 자기 자신이나 자손 안으로의 이동은 거부한다. 새 루트의 빈 자식과 이전 루트를 교환해 복제 없는 스택을 만들 수 있다.
- 순환을 끊는 경계는 명시적이다. 기존 Vector나 Optional만 거치는 재귀를 새로 허용하지 않는다. 공유 별칭이나 순환 그래프는 대상에서 제외한다. 일반 재귀 함수 호출 및 깊은 복제는 머신 스택의 제약을 받는다.


## 구현과 검사

[예제](../examples/functions/nodes.ez)는 원본과 복제본의 합 10과 20을 출력한다. 컴파일러는 Box의 대상 타입을 바깥 레이아웃 등록 뒤 해석한다. [C++20 생성기](../compiler/box_cpp.hpp)는 필요한 대상만 전방 선언한다. 각 노드는 unique_ptr 소유이며 해제 중 자식이 같은 종류의 노드를 해제할 때 비어 있는 연결 필드에 다음 해제 대상을 기록한다. 긴 사슬의 해제에 노드 수만큼의 호출 프레임이나 별도 힙 큐를 요구하지 않는다.

[검사](../tests/test_box.py)는 GCC와 Clang, Debug와 Release에서 상호 재귀, 벡터 안의 트리, 무작위 256개 리스트, 노드 25만 개 해제, 실패 진단 19개 및 빈 값의 실행 오류를 확인한다. [측정 프로그램](../benchmarks/ownership.py)으로 30만 개를 넣고 빼며 수기 C++ unique_ptr 리스트와 대조했다. 번갈아 실행한 11쌍의 시간 중앙값 비율은 [GCC](../benchmarks/results/boxes-gcc.json) 1.0133, [Clang](../benchmarks/results/boxes-clang.json) 0.9657이고 최대 RSS 중앙값 비율은 0.9994와 1.0009다. 다른 빌드와 동시 측정해 시간에 편차가 있다. 긴 사슬의 깊은 복제 시간이나 사용자 재귀 호출 비용을 추정하는 자료로 쓰지 않는다.
