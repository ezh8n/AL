# AL 벤치마크 설계와 초기 문제 목록

비교 단위는 **한 문제를 구현하고 검증하여 제출 파일을 만드는 과정**이다. [초기 목록](../benchmarks/corpus.csv)은 공개 문제 26개와 검사 방법을 지정한다. 두 문제의 입력 형식으로 만든 로컬 사례 5건을 먼저 실행했다. 온라인 채점과 언어별 성능 비교는 아직 진행하지 않았다. 실행 증거는 [STATUS](STATUS.md)와 [TEST_REPORT](TEST_REPORT.md)에 둔다.

## 표본 구성

일괄 채점 24개는 출처별 6개, 난도별 8개다. 기초는 한 가지 연산이나 단순 순회, 중급은 표준 기법이나 둘 이상의 조건 결합, 고급은 전문 자료구조·수학 또는 여러 기법의 결합을 기준으로 분류했다. 난도는 이 프로젝트 내부 기준이다. 대화형 2개는 입출력 대기 비용과 판정 방식이 달라 별도로 평가한다.

| 출처 | 기초 | 중급 | 고급 |
|---|---|---|---|
| 백준 | [최솟값·최댓값](https://acmicpc.net/problem/10818), [누적합](https://acmicpc.net/problem/11659) | [최대 연속합](https://acmicpc.net/problem/1912), [최단경로](https://acmicpc.net/problem/1753) | [구간 반전](https://acmicpc.net/problem/1395), [접미사 배열](https://acmicpc.net/problem/9248) |
| Codeforces | [등수 경계](https://codeforces.com/problemset/problem/158/A), [문자열](https://codeforces.com/problemset/problem/71/A) | [소수 제곱](https://codeforces.com/problemset/problem/230/B), [트리 경로](https://codeforces.com/problemset/problem/580/C) | [오프라인 구간 질의](https://codeforces.com/problemset/problem/86/D), [부분 트리 집계](https://codeforces.com/problemset/problem/600/E) |
| AtCoder | [홀짝](https://atcoder.jp/contests/abc086/tasks/abc086_a?lang=en), [그리디](https://atcoder.jp/contests/abc088/tasks/abc088_b?lang=en) | [정렬·이분 탐색](https://atcoder.jp/contests/abc077/tasks/arc084_a?lang=en), [배낭 DP](https://atcoder.jp/contests/dp/tasks/dp_d?lang=en) | [최대 유량](https://atcoder.jp/contests/practice2/tasks/practice2_d?lang=en), [합성곱](https://atcoder.jp/contests/practice2/tasks/practice2_f?lang=en) |
| ICPC | [PNW B 승하차](https://pnw.na.icpc.global/wp-content/uploads/2025/01/2024_problems-D2_all.pdf#page=5), [PNW C 배수](https://pnw.na.icpc.global/wp-content/uploads/2025/01/2024_problems-D2_all.pdf#page=7) | [PNW L 짝짓기](https://pnw.na.icpc.global/wp-content/uploads/2025/01/2024_problems-D2_all.pdf#page=25), [PNW M 병합 탐색](https://pnw.na.icpc.global/wp-content/uploads/2025/01/2024_problems-D2_all.pdf#page=27) | [WF C 확률·기하](https://icpc.global/worldfinals/problems/2023-ICPC-World-Finals/icpc2023.pdf#page=5), [WF F 격자·순열](https://icpc.global/worldfinals/problems/2023-ICPC-World-Finals/icpc2023.pdf#page=11) |

ICPC는 Pacific Northwest 2024 Division 2와 World Finals 2023을 쓴다. CSV 키는 `(platform, id)`다. `probe`는 필수 경계 사례, `small_oracle`은 작은 입력에서 대조할 독립 판정 방법이다. `tier`와 `topic`을 고정하고 결과를 보기 전에 명단을 버전 관리한다. 같은 문제의 다른 사이트 사본은 중복 집계하지 않는다. 초기에는 구간 연산과 정수 문제가 많으므로 확장 시 실수 오차, 문자열 자동자, 네트워크 최적화, 동적 트리 및 다른 지역 대회를 우선 보강한다. 미지원 문제도 분모에 남긴다.

## 두 문제의 로컬 재현

`python benchmarks/pilot.py --alc build/alc.exe`는 기본 예제 6개의 Release C++ 파일 크기를 측정하고 아래 두 예제를 별도 컴파일해 직접 만든 입력을 검사한다. Linux에서는 실행 파일의 `.exe`를 뺀다. 원본 0.1.0과 M1 개발판 모두 5건을 통과했다. 아래의 시간·메모리 비교와는 별도 검사다.

- [BOJ 11659](https://acmicpc.net/problem/11659)는 [prefix.al](../examples/prefix.al)의 1부터 시작하는 입력과 0번 누적합 칸을 함께 점검한다. 직접 만든 입력으로 수열 `2 7 1 8`의 구간 `[1,1]`, `[4,4]`, `[1,4]`, `[2,3]`의 기댓값은 차례로 `2 8 18 8`이다. 작은 입력은 구간 직접 합산으로 검증한다. 원문 범위를 벗어나는 음수 부하 시험은 언어 회귀군에 따로 둔다.
- [BOJ 1912](https://acmicpc.net/problem/1912)는 [kadane.al](../examples/kadane.al)의 빈 구간 선택 오류를 잡는다. `-4 -2 -7`에서 기댓값은 `-2`다. [기존 C++ 대조 풀이](../examples/stress_demo/oracle.cpp)는 길이 1,000 이하만 받고 모든 구간을 검사한다. 성능 대조군에는 같은 선형 알고리즘을 쓴 별도 C++20 풀이가 필요하다.

## 검사 방법과 대화형 실험

`tokens`는 공백으로 분리한 전체 토큰을 비교한다. 출력 형식이 중요하면 줄 구조도 검사한다. `matching`은 [AtCoder practice2 D](https://atcoder.jp/contests/practice2/tasks/practice2_d?lang=en)의 격자 크기, 장애물 보존, 상호 대응하는 화살표 쌍, 중복 점유, 선언 개수와 독립적으로 계산한 최댓값을 검사한다. `abs1e-6`은 [WF C](https://icpc.global/worldfinals/problems/2023-ICPC-World-Finals/icpc2023.pdf#page=5)의 두 실수 각각에 절대오차 10⁻⁶ 이하를 적용하며 NaN·무한대·여분 출력은 실패다. 정상 해와 의도적 오류 해를 모두 판정기에 통과시켜 오탐·누락을 먼저 검사한다.

M7에서 `protocol`은 실제 대회 규칙에 맞춘 로컬 인터랙터로 검증한다. 아직 실행 결과는 없다.

| 문제 | 정상 경로 | 의도적으로 실패시킬 경로 |
|---|---|---|
| [CF 1167B Lost Numbers](https://codeforces.com/problemset/problem/1167/B) | 고정 순열 720개에 각각 새 프로세스. 같은 위치 두 번 선택을 허용하고 최대 4회 질의 후 최종 순열 검사 | 5번째 질의와 범위 밖 질의에 0을 반환. 이후 추가 출력이나 종료 지연 탐지 |
| [ICPC WF 2023 A Riddle of the Sphinx](https://icpc.global/worldfinals/problems/2023-ICPC-World-Finals/icpc2023.pdf#page=1) | 정확히 5회 질문 후 최종 세 값 검사. 작은 숨은 값 각 0~3, 전부 참인 경우와 1~5번째 중 한 번만 다른 답을 주는 경우를 분리. 잘못된 답은 허용 범위 안에서 선택 | 계수 범위 0~10 이탈, 조기 종료, 마지막 답 뒤 출력. 작은 범위에서 실패하는 거짓 응답 위치와 값을 탐색 |

양방향 원시 바이트, 메시지 경계, 경과 시간, 질의 수, 숨은 상태, 전략과 시드를 기록한다. 재생 시 첫 불일치 단계와 양쪽 출력을 노출한다. 출력 버퍼 미전송은 대기 시간 초과만으로 단정할 수 없다. 명시적 flush 계측과 실제 파이프 도착 시간을 구분한다. [ICPC 심판 노트](https://docs.icpc.global/wp-content/uploads/2024/08/2024-JudgingNotes.pdf#page=2)도 대기와 버퍼링의 관계를 설명한다.

## 공정한 비교 절차

1. **입력을 고정한다.** 문제별로 직접 작성한 경계값, 작은 완전 탐색, 고정 시드 난수, 크기별 최악 패턴을 나눈다. 첫 난수 시드는 `20261219`로 하고 생성기 버전, 다음 시드 선택법과 입력 바이트를 함께 보존한다. 크기는 명세 상한까지 기하급수적으로 늘린다. 구간 질의의 경우 입력 길이와 질의 수를 독립적으로 바꾼다. 원문과 배포 허가 없는 테스트 데이터는 저장소에 복제하지 않는다.
2. **세 풀이를 맞춘다.** AL, 손으로 작성한 C++20, Nim에서 같은 알고리즘·정수 폭·입출력·자료 배치를 사용한 비교군과 각 언어의 관용적 풀이를 분리한다. 독립 전수 풀이 또는 판정기는 정확성만 검사한다. 서로 다른 출력이 모두 허용되면 판정 결과를 비교한다. 자체 팀노트 허용 여부와 라이브러리 버전을 고정한다.
3. **빌드와 실행을 분리한다.** AL은 `alc emit solution.al --release -o solution.cpp` 후 C++ 대조군과 같은 컴파일러의 `-std=c++20 -O2`로 빌드한다. Nim은 `nim cpp -d:release`의 실제 하위 컴파일 명령과 검사 옵션까지 기록한다. 생성·컴파일·링크·실행을 분리하고 JIT, Debug, Trace는 별도 실험으로 둔다.
4. **실행 순서를 섞는다.** 동일 호스트에서 백그라운드 부하와 전원 정책을 기록하고 언어별 3회 준비 후 같은 입력으로 21회씩 순서를 섞어 교대로 실행한다. 프로세스 시작부터 종료까지 입출력을 포함한다. 짧은 작업은 기동 비용을 함께 보고하고 해상도 이하 측정치를 비율에서 제외한다. 첫 실행도 별도로 보존한다.
5. **누락을 공개한다.** 각 문제·크기에서 중앙값과 p95를 낸 뒤 같은 입력에 대한 중앙값의 비율을 구한다. 큰 입력군의 비율을 문제별로 먼저 요약해 문제마다 같은 가중치를 준다. 플랫폼·난도·분야별 분포, 최악 사례, 제외 이유, 성공 수/전체 수를 함께 보고한다. 실패한 문제를 제외하고 전체 목표 달성을 선언하지 않는다.

## 목표와 측정 단위

아래는 장기 목표다. 시간과 토큰의 대표값에는 문제별 AL/C++ 비율의 중앙값을 사용하고, 목표 이내인 문제의 비중 및 Nim 대비 비율도 별도로 표시한다.

| 지표 | 목표 | 측정 방법 |
|---|---|---|
| 작성 토큰 | C++의 50% 이하 | 언어별 버전 고정 렉서로 공백·주석·가상 들여쓰기 토큰을 제외한다. 연산자·구분자·import·include는 포함하고 매크로 확장 전을 센다. 검증 코드 포함/제외, 팀노트 본문, 생성된 제출 파일 크기를 따로 보고한다. |
| 실행 시간 | 같은 C++20 풀이의 통상 1.10배 이내 | 입력 크기별 벽시계 시간과 CPU 시간을 기록하고 벽시계 비율을 대표값으로 쓴다. |
| 최대 메모리 | C++에 근접 | Windows 최대 작업 집합 또는 Linux 최대 RSS를 바이트로 환산해 동일 OS 내 절대 차와 비율을 병기한다. 할당 누계는 별도 지표다. 근접성의 수치 기준은 실험 전에 정한다. |
| 풀이 작성 시간 | 유의미한 단축 | 동일한 알고리즘 설명을 제공한 시점부터 첫 실행 가능한 빌드까지의 분을 잰다. 문제 열람부터 최종 검증까지의 시간도 기록한다. |
| 디버깅 시간 | 유의미한 단축 | 동일 유형의 결함을 심은 별도 과제에서 첫 실패 노출부터 숨은 회귀군 통과까지의 분, 재실행 수, 첫 반례와 축소 완료 시각을 기록한다. |
| 정답 일치율 | 검증 데이터에서 100% | 유효한 판정 기준이 있는 예정 사례 중 성공 건수를 센다. 컴파일 실패·오답·시간 초과·실행 오류는 실패로 집계한다. 판정기 오류는 미결로 공개하고 해결 전 통과를 보류한다. |
| GPT 의존성 | 0 | API 키와 모델 없이 편집·진단·빌드·검증·내보내기 및 제출 파일 실행을 재현한다. 필수 호출 수를 기록한다. |
| 인터넷 의존성 | 핵심 동작에서 0 | 도구 설치 후 네트워크가 차단된 환경에서 같은 절차를 새 작업 공간으로 반복한다. 연결 시도와 필수 네트워크 요청을 구분하고 설치 의존성은 따로 기록한다. |

작성·디버깅 실험에서는 숙련도와 언어 학습 시간을 기록하고 난도·분야가 비슷한 서로 다른 문제를 참가자별로 교차 배정한다. 언어 순서를 균형화하고 동일 문제 기억 효과를 피한다. 표본 수, 실질적인 최소 단축 폭, 시간 제한과 미완료 처리법을 사전에 정한다. 참가자별 짝 차이와 95% 신뢰구간, 완료율을 함께 보고하며 소수의 자체 시연으로 생산성 개선을 단정하지 않는다.

최소 결과 레코드는 커밋, OS·CPU·RAM, 도구 버전과 플래그, 문제 키, 언어, 입력 해시·시드·크기, 빌드 및 실행 순서, 원시 시간·메모리와 측정 방법, 판정기 버전, 결과·제외 사유를 남긴다. 측정하지 못한 값은 `unknown`으로 기록한다. 기능별 회귀 결과와 대회 벤치마크는 별도로 보관한다.
