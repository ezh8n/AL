# 재귀 구조체에서 실행 계획까지

이 개발판은 [기존 320문제](BOJ_320.md)를 고정하고 명세와 실행 계획을 연결하는 범위를 늘렸다. 아래 명령은 저장소 루트에서 실행한다. Windows 배포본에서는 ezc 대신 .\ezc.exe를 쓸 수 있다.

## 1. 소유권과 캡처

[연결 목록](../examples/functions/nodes.ez)에서 `Box<Node<T>>`는 다음 노드가 없거나 하나인 연결이다. 재귀 크기를 결정할 수 없는 구조체는 컴파일 단계에서 거부한다. 함수 인자는 기본적으로 읽기만 하고, 기존 노드를 독립적으로 보관할 때는 `clone`으로 복사 비용을 드러낸다. 기존 컨테이너의 원소를 `front`, `back`, `top`으로 꺼내도 같은 규칙을 쓴다. 긴 사슬은 반복해서 해제한다. 사용자 함수의 재귀 및 복제에는 여전히 호출 스택 한계가 있다.

~~~ez
bias = 3
add: fn(int) -> int = lambda[bias: int](x: int) -> int: x + bias
bias = 9
print add(4)
~~~

출력은 7이다. 초기식은 바인딩할 때 한 번 평가한다. [값 캡처](CAPTURES.md)는 정적 함수와 추가 인자로 전개한다. 외부 콜백의 환경을 암묵적으로 가져올 수 없다. [재귀 타입](RECURSIVE_TYPES.md)과 캡처 모두 공유 순환, 임의 참조 수명, 탈출하는 동적 클로저는 지원하지 않는다.

## 2. 사용자 정의 본문

~~~sh
ezc plan examples/bodies/range.ez --json
echo "3 1 1 1 2 3 1 1 2 7 2 1 3" | ezc compare examples/bodies/range.ez --json --release
echo "1 2 3" | ezc run examples/bodies/energy.ez
~~~

첫 입력의 배열 [1, 2, 3]에서 앞 두 칸에 7을 더하면 전체 합은 20이다. [원소별 연산](ALGORITHM_BODIES.md)의 상태는 정수 배열 하나다. 조회 하나와 선택적 갱신 하나를 정의한다. 연산 이름을 바꾸어도 계획기는 식과 산술 모드를 검사한다. 순차 합의 중간 오버플로를 관찰해야 하면 합을 재결합하지 않는다. 좌표와 제곱을 쓰는 두 번째 예제는 Direct로 실행하며 결과는 26이다.

## 3. 비용을 읽는 방법

~~~sh
ezc analyze examples/cost/blocked.ez
echo 128 | ezc profile examples/cost/blocked.ez --json
~~~

정적 결과의 시간 상계는 O(N²), 추가 공간은 O(N)이다. 128행을 처리하는 동안 16,384셀을 만들지만 동시에 필요한 지역 배열은 최대 128셀이다. [추론 규칙](COST_INFERENCE.md)은 호출 수, 최대 깊이, 누적 생성량, 동시 생존량을 구분한다. O(N²) 상계만으로 O(N) 목표의 위반을 확정할 수 없다. 상각·기대 비용은 개별 컨테이너 연산의 조건과 함께 표시한다.

## 4. 의존성에 따른 자동 전개

~~~sh
ezc plan examples/m15/critical_path.ez --json
ezc compare examples/m15/critical_path.ez --release --json < examples/m15/critical_path.in
ezc export examples/m15/critical_path.ez --target cpp --release -o answer.cpp
~~~

위 명령의 입력 리디렉션은 Bash 형식이다. PowerShell에서는 `Get-Content -Raw .\examples\m15\critical_path.in | .\ezc.exe compare .\examples\m15\critical_path.ez --release --json`으로 대조한다. 정점 순서의 결과는 12, 21, 13, 3, 7이다.

| 점화식 | 계획 및 확인할 조건 | 실행 결과 |
|---|---|---|
| [작업 순서](../examples/m15/critical_path.ez) | 위상 순회 전에 모든 성분의 순환을 검사하고 유입 간선 순서를 보존한다. | 12 21 13 3 7 |
| [부분 트리](../examples/m15/subtrees.ez) | 자식에서 부모 방향으로 간선을 둔다. 중복 부모를 거부한다. | 1 3 1 2 1 6 |
| [인접 파일 병합](../examples/m15/adjacent_merge.ez) | 길이가 짧은 순으로 계산하고 상삼각 셀만 관찰될 때 압축한다. | 300 |
| [배정](../examples/m15/assignment.ez) | 낮은 비트부터 방문한다. 선택한 비트를 하나 지운 선행 상태만 읽는다. | 9 |

`using auto`의 대응 범위와 전제는 [DP 전개](DP_EXPANSION.md)를 따른다. 시간과 메모리를 동시에 줄일 수 없는 경우가 있다. 구간 표 압축은 공간 절약을 우선한다. `--strategy reference`로 원래 표를 지정할 수 있다.

## 5. 검증 경계

- [전체 회귀 기록](../benchmarks/results/follow-regression.json)은 컴파일러 지문, 검사기 지문, 입력과 두 언어 소스의 대조 지문을 단계마다 보관한다. GCC와 Clang 한 쌍의 컴파일러 바이너리와 검사기 지문은 각각 같아야 한다. 검사 스크립트나 캐시 처리 방식이 다른 단계는 별도로 표시한다.
- [네이티브 생성물 재검사](../tools/check_followup.py)는 기능 측정에 쓴 13개 C++ 출력과 4개 비용 모델을 다시 확인한다. 측정용 컴파일러와 호환되는 생성물인지 확인하는 절차다. 과거 측정값을 현재 빌드의 새 실행 시간으로 바꾸지 않는다.
- 334개 전체 계획에서 시간 상계를 얻은 경우는 51개, 추가 공간 상계를 얻은 경우는 140개다. 나머지는 각각 283개, 194개다. 미확인 원인은 여러 입력 크기, 외부 함수, 추론 대상 밖의 연산 등이다. 전략 자체의 비용과 전체 프로그램의 비용은 별도로 취급한다.
- [검사 기록](TEST_REPORT.md), [상태](STATUS.md), [인계](HANDOFF.md)에서 코드와 배포본의 검증 범위 및 다음 작업을 확인할 수 있다.
