# 같은 문제의 풀이와 실행 전략 대조

[검사 프로그램](../tests/test_algorithm_cases.py) · [GCC 13.3 기록](../benchmarks/results/algorithm-cases-gcc.json) · [Clang 18.1 기록](../benchmarks/results/algorithm-cases-clang.json) · [기존 320문제](BOJ_320.md) · [Studio에서 비교](STUDIO.md)

기존 풀이를 보존하고 문제가 요구하는 입출력은 그대로 둔다. 아래의 추가 풀이는 상태 표현, 사전 조건, 자료구조와 참조 전략을 각각 바꿔 볼 수 있는 예제다. 번호는 문제 원문으로, 풀이 이름은 실행 가능한 소스로 연결한다.

## 계산 방법과 전제조건

### [1149](https://acmicpc.net/problem/1149) 인접 색이 다른 최소 비용

[기존 수기 ez](../solutions/boj/1149/manual.ez)는 세 누적 비용을 스칼라로 유지한다. [점화식](../solutions/extra/1149/rolling.ez)에서 `cost[i,c]`는 i번째 집의 색이 c일 때 앞에서부터 드는 최소 비용이다. 직전 집의 색은 (c+1) mod 3 또는 (c+2) mod 3 중 하나다. 두 경우의 비용 중 작은 값에 현재 가격을 더한다. 첫 행은 가격 자체이고 마지막 행 최솟값이 답이다.

- 전체 표와 두 행 재사용 모두 O(N) 시간이다. DP 값의 저장 공간은 각각 O(N), O(1)이다. 점화식 프로그램은 입력 가격표도 보관하므로 전체 공간은 O(N)이다.
- 검사에서는 같은 소스를 `--strategy reference`로 강제하고, 별도 사본에서 `using rolling`을 `using auto`로 바꿔 `--opt`를 적용했다. 계획에 각각 `reference`와 `rolling`이 나오는지도 확인했다.

### [11660](https://acmicpc.net/problem/11660) 직사각형 누적합

[기존 풀이](../solutions/boj/11660/manual.ez)와 [이름 있는 두 축](../solutions/extra/11660/domains.ez)은 모두 왼쪽 위에서 해당 좌표까지의 누적합을 만든다. 행·열 0은 빈 영역으로 두고 겹친 영역을 한 번 더해서 네 꼭짓점으로 합을 얻는다. `row`와 `col`의 수치 범위가 같아도 둘을 바꿔 전달하면 컴파일 오류가 난다. 시간은 O(N²+Q), 공간은 O(N²)이다.

### [1753](https://acmicpc.net/problem/1753) 그래프의 정점과 간선

[수기 힙](../solutions/boj/1753/manual.ez), [그래프 모듈](../solutions/boj/1753/library.ez), [계약이 있는 풀이](../solutions/extra/1753/contracts.ez)를 비교한다. 마지막 풀이는 `vertex`와 `edge`를 별도로 선언하고 정점 입력을 `index`로 확인한다. 모듈에 넘기는 거리 배열은 익명 축이다. 그래프를 다 만든 뒤 `has_nonnegative_weights`로 모든 간선을 검사한다. 이 계약은 Debug에서 O(V+E) 시간이 들며 Release에서는 생략된다. 정점 좌표의 변환 검사는 두 빌드에 남는다.

가중치가 음이 아니면 힙의 최소 미처리 거리가 확정된다. 평행 간선과 미도달 정점도 허용한다. 중복 삽입이 가능한 힙을 쓰므로 시간은 O(V+E log(E+1)), 공간은 O(V+E)이다.

### [1920](https://acmicpc.net/problem/1920) 정렬 증거와 집합 조회

[라이브러리 풀이](../solutions/boj/1920/library.ez)와 [정렬 계약](../solutions/extra/1920/sorted.ez)은 정렬한 뒤 하한 탐색에서 찾은 위치가 끝보다 작은지, 원소가 일치하는지 차례로 확인한다. 정렬 계약은 Debug에서 한 번 검사하며 이후 배열을 변경하지 않는다. 전체 시간은 O(N log N + Q log(N+1))이다. [HashSet 풀이](../solutions/extra/1920/hash.ez)는 중복 수를 보관할 필요가 없다는 점을 이용한다. 평균 O(N+Q) 시간과 O(N) 공간이 들며 충돌이 집중되면 더 느려질 수 있다.

### [15649](https://acmicpc.net/problem/15649) 재귀 분기에서 상태 복구

[반복문](../solutions/boj/15649/manual.ez)은 되돌아갈 때 선택 표식을 직접 지운다. [재귀 풀이](../solutions/extra/15649/restore.ez)의 `with used[x] = 1`은 하위 호출을 마칠 때 이전 표식을 복원한다. 매번 작은 번호부터 시도하므로 사전순이다. Debug에서 모든 표식이 0으로 돌아왔는지 확인한다.

P(N,k)를 길이 k인 순열 수라고 하자. 각 내부 노드는 N개 후보를 확인하므로 시간은 O(N·Σ₀≤ₖ<ₘ P(N,k) + M·P(N,M))이다. 함수 안에서 출력할 수 없어 완성된 경로를 저장한다. 전체 공간은 O(N+M·P(N,M))이며 최대 8!개 경로의 각 8개 원소가 필요하다. 기존 반복문 풀이는 경로 완성 즉시 출력한다.

### [1912](https://acmicpc.net/problem/1912) 비어 있지 않은 최대 연속합

[참조 명세](../solutions/extra/1912/reference.ez)는 모든 l에 대해 r>l인 구간 합을 누적합 차로 계산한다. 시간 O(N²), 공간 O(N)이므로 작은 입력 대조용이다. [누적 최솟값](../solutions/extra/1912/prefix.ez)은 오른쪽 끝 r에서 **그 이전** 누적합의 최솟값을 뺀다. 답을 갱신한 후에 현재 누적합을 후보에 넣어 빈 구간이 선택되는 일을 막는다. [기존 풀이](../solutions/boj/1912/manual.ez)는 현재 자리에서 끝나는 최대 합을 유지한다. 두 최적화 풀이는 O(N) 시간과 O(1) 공간을 쓴다. 모든 값이 음수여도 가장 큰 원소가 답이다.

### [2042](https://acmicpc.net/problem/2042)와 [2268](https://acmicpc.net/problem/2268) 점 대입과 구간 합

| 문제 | 수기 ez | 기존 라이브러리 | 선언형 |
|---|---|---|---|
| 2042 | [반복 세그먼트 트리](../solutions/boj/2042/manual.ez) | [래핑 병합](../solutions/boj/2042/library.ez) | [Ledger](../solutions/extra/2042/auto.ez) |
| 2268 | [Fenwick](../solutions/extra/2268/manual.ez) | [세그먼트 트리](../solutions/boj/2268/library.ez) | [Ledger](../solutions/extra/2268/auto.ez) |

두 문제는 대입과 합 연산을 공유한다. 2042는 초기 배열을 읽고 2268은 0으로 시작하며 양 끝 입력이 뒤집힌 경우도 처리한다. `auto`에서 `Fenwick`을 선택하면 대입을 이전 값과의 차로 처리한다. `SegmentTree`를 명시하면 잎을 교체하고 부모 합을 갱신한다. 두 방식 모두 O(N) 초기화와 공간, 연산당 O(log N) 시간이다. `Direct`는 대입 O(1), 구간 합 최악 O(N)이다.

2042에서는 일부 내부 합이 부호 있는 64비트 범위를 넘을 수 있다. 선언형의 `wrapping`은 합을 2⁶⁴로 나눈 나머지로 해석한다. 실제 출력은 문제에서 보장하는 부호 있는 범위에 있어야 한다. 2268의 수기와 기존 라이브러리 풀이는 문제 값 범위에서 일반 정수 합을 사용한다.

검사기는 원본의 `using auto`, 같은 소스와 `--strategy reference`, 임시 사본의 `using SegmentTree`와 `--opt`를 각각 계획하고 내보낸다. 로그 시간 질의 선언에는 `Fenwick`과 `SegmentTree`가 `PROVEN_WITHIN_BOUND`, `Direct`가 `PROVEN_VIOLATION`이다. 입력값과 출력 비교는 이 비용 판정과 별도로 수행한다.

## 전수 범위와 결과

WSL Linux에서 GCC 13.3과 Clang 18.1로 각각 30개 빌드 변형을 실행했다. 각 도구가 검사한 입력 704건은 작은 집합 전수 536건, 난수 160건, 별도 경계 8건이다. 각 문제의 모든 변형에 그 문제의 모든 입력을 적용했다. 도구마다 출력 2,652건과 음성 진단 3건을 확인했다. 양쪽의 입력·기대값 묶음, 생성 C++과 출력 해시가 일치했다.

| 문제 | 전수 범위와 독립 정답기 | 전수 | 별도 경계 | 난수 | 변형 | 출력 대조 |
|---|---|---:|---:|---:|---:|---:|
| 1149 | 두 집의 여섯 가격이 각각 1 또는 2. 전체 배색 열거 | 64 | 1 | 20 | 4 | 340 |
| 11660 | 1×1, 2×2 각 칸이 1 또는 2. 모든 직사각형의 원소를 직접 합산 | 18 | 1 | 20 | 2 | 78 |
| 1753 | 정점 3개, 가중치 1의 서로 다른 방향 간선이 하나 이상인 모든 단순 그래프와 출발점. 단순 경로 열거 | 189 | 1 | 20 | 4 | 840 |
| 1920 | 길이 1~3의 −1, 0, 1 수열. −2부터 2까지 각 값을 순차 탐색 | 39 | 1 | 20 | 4 | 240 |
| 15649 | 가능한 N,M 조합 전체. Python 순열 생성기와 줄 순서까지 대조 | 36 | 0 | 20 | 3 | 168 |
| 1912 | 길이 1~4의 −1, 0, 1 수열. 모든 비어 있지 않은 구간을 직접 합산 | 120 | 2 | 20 | 3 | 426 |
| 2042 | 두 칸의 초기값과 대입값이 −1, 0, 1 중 하나. 각 갱신 전후 모든 구간을 직접 합산 | 54 | 1 | 20 | 5 | 375 |
| 2268 | 두 칸에 1 또는 2를 두 번 대입하는 모든 순서. 매 단계 네 가지 순서쌍 질의 | 16 | 1 | 20 | 5 | 185 |

난수 시드는 19042에 문제 번호를 더한다. 15649의 난수 검사는 전수 집합에서 재추출한다. 1753·1920·15649의 새 계약 또는 복원 예제는 Debug와 Release를 모두 센다. 나머지 출력 대조에는 Release를 사용했다. 음성 검사는 11660의 축 뒤바꿈, 1753의 출발점에서 닿지 않는 음수 간선, 1920의 정렬 누락이다. 깨진 변형은 임시 폴더에만 만든다.

```sh
python3 -B tests/test_algorithm_cases.py --ezc build/ezc --cxx g++ --out build/cases-gcc.json
python3 -B tests/test_algorithm_cases.py --ezc build/ezc --cxx clang++ --out build/cases-clang.json
```

`--out`은 선택 사항이며 기존 파일을 덮어쓰지 않는다. 기록의 `source_sha256`은 원본, `input_source_sha256`은 임시 치환까지 적용한 ez 소스다. 이 검사는 로컬 기능 회귀를 위한 것이다. 8문제 전부에 대한 수기 C++ 성능 비교나 온라인 제출은 수행하지 않았다. 1912의 이차 시간 참조 구현을 최대 입력으로 실행하지 않는다.

## Windows에서 기존 320문제 다시 실행하기

[실제 검사 기록](../benchmarks/results/boj-windows.json)에서 Windows 11 AMD64로 320문제, 독립 실행 파일 334개, 출력 대조 1,187회가 통과했다. Windows 개발판과 최종 배포판 `ezc`로 각각 내보내고, 줄 끝을 정규화한 334개 모두의 C++ 해시가 기존 Linux GCC·Clang 검증 기록과 일치함을 확인했다. 최종 배포판 해시의 앞 12자리는 `990c7908be23`이다. C++ 빌드에는 WSL의 Windows 대상 GCC 13-posix를 사용했고 실제 프로그램은 Windows에서 실행했다. 이 검사로 번들 Clang 빌드, 최대 입력의 시간·메모리 한도나 온라인 판정까지 확인한 것은 아니다.

| 입력 종류 | 문제별 사례 합계 | 각 풀이 변형을 실행한 횟수 |
|---|---:|---:|
| 공식 예제 | 502 | 521 |
| 경계 | 318 | 332 |
| 난수 | 318 | 332 |
| 고정 출력 | 2 | 2 |
| 합계 | 1,140 | 1,187 |

[Windows 검사기](../tools/boj_windows.py)는 각 풀이를 독립된 C++20 파일로 내보내고, Windows 실행 파일을 하나씩 만든 뒤 Windows에서 입력별로 새 프로세스를 실행한다. [전체 부하 검사](../tools/boj_test.py)와 같은 일반 판정기와 문제별 특수 판정기를 사용한다. 여섯 구간 문제에는 [구간 검사기](../tests/test_intervals.py)의 입력 생성기와 정답기를 사용한다. 실행 단계는 실제 프로그램을 구동하므로 직접 관리하는 전용 폴더만 `--work`로 지정한다.

입력은 보유한 공식 예제 전체, 문제별 첫 경계 입력과 첫 난수 입력이다. 입력을 받지 않는 2557·25083 두 문제는 고정 출력을 대조한다. 각 문제의 모든 변형에 같은 입력을 사용한다. 생성 C++과 실제 출력 해시는 CRLF를 LF로 바꾼 후 계산한다. 실행 파일 해시는 원본 바이트를 기준으로 한다. 보고서에는 문제·변형별 케이스 수와 해시를 남기며 개인 경로, 예제 원문, 프로그램 출력은 저장하지 않는다.

### 재현 절차

1. Windows에서 저장소 밖의 새 작업 폴더를 지정한다. 예를 들어 `$stage`에 그 절대 경로를, `$samples`에 320문제의 예제 JSON 파일 경로를 둔다. 예제 파일의 각 키는 문자열 문제 번호이고 값은 입력·기대 출력 문자열 쌍의 목록이다. 이 비공개 파일은 저장소에 포함하지 않는다.

    ```powershell
    python -B tools/boj_windows.py export --work $stage --ezc build/ezc.exe --jobs 4
    ```

2. WSL에서 같은 폴더의 Linux 경로를 `$stage`에 지정한다. 예를 들어 Windows 경로가 `C:\temp\ez-runs`라면 Linux 경로는 `/mnt/c/temp/ez-runs`다. 컴파일러는 미리 준비한 Windows 대상 MinGW-w64 GCC다. 각 파일을 `-std=c++20 -O2 -static`으로 컴파일한다. 중단한 빌드를 이어갈 때 생성 C++·도구 버전·대상·옵션·바이너리 해시가 맞는 개별 파일을 재사용한다.

    ```sh
    python3 -B tools/boj_windows.py build --work "$stage" --cxx x86_64-w64-mingw32-g++-posix --jobs 4
    ```

3. 다시 Windows에서 예제와 생성 입력을 검사한다. 출력 JSON은 새 파일이어야 한다. `--follow`를 추가하면 빌드 도중에도 완성된 실행 파일부터 검사할 수 있다. 모든 빌드가 끝나고 최종 파일 목록과 실제 실행한 파일의 해시가 일치해야 결과를 쓴다.

    ```powershell
    python -B tools/boj_windows.py run --work $stage --samples $samples --jobs 2 --timeout 600 --out "$stage/results.json"
    ```

배포판 컴파일러가 준비되기 전에 내보낸 C++을 쓴 경우 아래와 같이 다시 검사한다. `recheck`는 배포판으로 모든 소스를 새로 변환한다. 기존 두 도구의 최신 보고서 및 작업 폴더에 등록된 334개 해시와 하나라도 달라지면 실패한다. 같으면 같은 바이너리의 실행 결과를 배포판에 연결할 수 있다.

```powershell
python -B tools/boj_windows.py recheck --work $stage --ezc $release --out "$stage/verified.json"
python -B tools/boj_windows.py run --work $stage --samples $samples --ezc $release --verified "$stage/verified.json" --jobs 2 --timeout 600 --out "$stage/release-results.json"
```
