# BOJ 320문제 선정 기록

2026년 12월 19일에 [선정 목록](../../solutions/manifest.json)의 문제 번호와 대표 분야를 확정했다. 각 번호를 한 번만 집계한다. 언어 기능이 부족한 문제도 목록에 남기고 해결 상태와 개선 과제를 따로 관리한다. 등급은 아래의 보관본 기준으로 고정했다. 선정 수와 검증 완료 수는 별도 지표다.

|대표 분야|Bronze|Silver|Gold|Platinum|Diamond|합계|
|---|---:|---:|---:|---:|---:|---:|
|입출력·구현·시뮬레이션|30|0|0|0|0|30|
|정렬·탐색·누적합·투 포인터|3|14|8|0|0|25|
|그리디·이분 탐색|0|11|9|0|0|20|
|완전탐색·백트래킹|3|10|7|0|0|20|
|기본 자료구조|1|12|7|0|0|20|
|고급 자료구조·구간 질의|0|0|11|19|5|35|
|그래프|0|12|20|3|0|35|
|트리|0|5|11|4|5|25|
|동적 계획법 및 최적화|0|17|14|2|2|35|
|수학·정수론·조합론|11|5|4|2|3|25|
|문자열|0|11|4|5|0|20|
|계산기하|2|3|4|6|0|15|
|고급 알고리즘 및 복합 문제|0|0|1|9|5|15|
|합계|50|100|100|50|20|320|

## 자료와 해석

- 문제 번호, 제목, 등급 수치와 보조 태그는 [Hiyabye의 solved.ac API 보관본](https://github.com/Hiyabye/solvedac/tree/4c67dbc6dcec323dd3af0c03d639077aabb66389/data)과 대조했다. [마지막 자료 변경](https://github.com/Hiyabye/solvedac/commit/4a30c689b054276ae9119e26a15930106c12c013)은 2026년 4월 12일이며 번호 구간별 수집 시점은 다를 수 있다. 조사일의 실시간 등급은 확인하지 못했다. `titleKo`가 영문인 경우 원제 그대로 적었다. 등급 수치는 1부터 Bronze V로 시작하고 다섯 단계마다 상위 등급의 V가 된다.
- [BOJ 10999](https://acmicpc.net/problem/10999)와 같이 각 항목의 `url`에서 제공한 공개 문제 정보를 확인했다. `time_ms`는 표 상단의 초 단위를 밀리초로 바꾼 수치이며 `memory_mb`는 표의 MB 수치다. `time_note`가 있는 경우 언어별 예외나 추가 시간 규칙을 원문에서 확인해야 한다. 이 제한을 실제 측정값으로 사용하지 않는다.
- `input`, `output`, `constraints`는 자료의 형식과 주요 제약을 직접 요약한 것이다. `summary_status=key_facts`는 대표 조건을 확인했다는 뜻이다. 세부 줄바꿈, 오차 기준, 특수 채점, 부분 점수와 부가 조건은 풀이별로 원문과 다시 대조한다. 저장소에는 문제 본문을 담지 않는다.
- `category`는 이번 검증에서 중점적으로 다룰 분야다. 예컨대 [10999](https://acmicpc.net/problem/10999), [1395](https://acmicpc.net/problem/1395), [13925](https://acmicpc.net/problem/13925), [16975](https://acmicpc.net/problem/16975), [12844](https://acmicpc.net/problem/12844), [2042](https://acmicpc.net/problem/2042)는 변경 연산, 합성 순서, 인덱스 기준의 차이를 점검하기 위해 구간 질의에 배정했다. `tags`는 여러 개일 수 있다.

## 재현

저장소 루트에서 `python tools/select_boj.py`를 실행하면 네트워크 없이 고정 번호, 중복, 분야별 합계, 등급과 기본 필드를 검사한다. 번호를 바꾸지 않고 보관본의 자료를 다시 확인하려면 [해당 버전 ZIP](https://codeload.github.com/Hiyabye/solvedac/zip/4c67dbc6dcec323dd3af0c03d639077aabb66389)을 저장소 밖에 두고 실행한다.

```sh
python tools/select_boj.py --snapshot /path/to/solved.zip
python tools/select_boj.py --snapshot /path/to/solved.zip --output /path/to/rebuilt.json
```

[선정 도구](../../tools/select_boj.py)는 보관본의 SHA-256을 대조하고 제목·등급·태그와 고정 분야를 다시 생성한다. BOJ에서 직접 확인한 시간·메모리와 요약은 기존 목록에서 유지한다. `--output`은 새 파일에만 기록한다. 오프라인 검사는 공식 채점 결과를 만들지 않는다.
