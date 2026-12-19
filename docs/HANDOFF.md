# ez 실전 검증 인계와 M9 준비

## 실전 트랙 인계 · 2026-12-19

최종 검증 대상은 `ff55041`이다. GCC와 Clang에서 갱신된 평가 순서 회귀를 통과했고 Windows·Linux에서 M2 지문 36개와 격자 20,000개가 일치했다. Windows에서 패키지 설치·갱신·제거, Portable 실행, Lite와 CLI 분리, 내장 도구와 Studio 재시작을 검사했다. [검증 보고서](TEST_REPORT.md)와 [배포 결과](../benchmarks/results/ps-distribution.json)를 확인한다.

M8 0.9.0 기준선은 `d54a151`이다. 실전 트랙은 Phase 6의 안정화 단계다. M9의 선택형 JIT는 다음 마일스톤으로 남는다. 기존 Windows 일체형 도구 환경을 유지한다.

| 증거 | 검사 범위 |
|---|---|
| `68cbcca`, `d5cf951` | 고정 문제 선정과 팀 노트 분류 |
| `55ae0b6` | 10999 세 변형과 구간 문제 5개 |
| `a1ad1e3`, `88e471c`, `714baa8` | Bronze, Silver, Gold |
| `5804c90`, `854772a`, `151c031`, `f8ec13e` | Platinum과 Diamond를 포함한 320개 최초 검증 |
| `d0c8e58`, `b626592` | 16모듈과 이중 풀이를 포함한 334개 재빌드 |
| `9a79325`, `44eef09` | 벡터 성장, 문자열 대여, 다항식 및 제곱수 경계 수정 |
| `5bb8ac2`, `11bd652` | Studio 탐색, 최종 생성 코드 334개 대조와 진행률 검사 |

[10개 단위 전체 기록](BOJ_320.md)과 [문제별 JSON](../solutions/progress.json)이 완료 목록이다. 로컬 미해결 0, 공식 채점 미확인 320이다. 최초 병렬 검사에서 시간 경고 10건, 단독 재검사에서 4149와 17104의 재현 가능한 시간 초과를 확인했다. 최적화와 재검사 후 해당 입력에 남은 경고는 0건이다. 18870은 중복 제거 후 정렬된 구간의 길이를 바로잡았다. Windows의 CRLF 비교 실패는 출력 비교 경계에서 정규화했다.

**다음 작업**은 12865의 반복 비용 원인을 분리하는 것이다. 경계 검사와 정수 검사의 생략은 증명을 갖춘 경우에만 허용한다. 이후 [팀 노트 빈 항목](TEAMNOTE_COVERAGE.md)과 [언어 공백](LANGUAGE_GAPS.md)을 해결한다. 새 문제를 더하기 전에 `python -B tools/boj_progress.py --check`와 `python -B tools/boj_exports.py --ezc build/ezc`를 실행한다. [회귀 절차](TEST_REPORT.md)를 참고한다.

[현재 상태](STATUS.md) · [검증 기록](TEST_REPORT.md) · [로드맵](ROADMAP.md) · [배포](DISTRIBUTION.md)

## M8에서 이어받은 후속 과제

ez 0.9.0의 [선언식 DP](DP.md)는 명시적 전략과 참조 전개를 함께 제공한다. `check --explain`과 `profile`의 선택 결과를 일치시키고 추적·계약에 쓰인 좌표도 변환 전에 확인한다. 순서·동률·실패 위치를 보장할 수 없을 때는 전개를 유지한다. 사용자 소스는 `.ez`만 받는다.

1. GCC와 Clang의 별도 빌드 폴더에서 `make test test-cross`를 실행하고 [실제 엔진을 포함한 Studio 검사](IDE_DESIGN.md)를 수행한다. [성능 비교](BENCHMARKS.md)의 원시 입력 해시와 논리 지표를 보존한다.
2. M7 [프로토콜과 재생](INTERACTIVE.md), M6 [추적 v1](TRACE.md), M3 [반례](SHRINKING.md)를 그대로 읽을 수 있어야 한다.
3. [Full 배포판](INSTALLATION.md)을 개발 도구와 네트워크가 없는 새 Windows x64 일반 사용자 환경에서 대화식으로 설치한다. 첫 F5와 C++20, 연결·바로가기, 재설치와 제거, 설정 보존을 확인한다. [격리 설치 시험](../scripts/test-distribution.ps1)의 범위와 구별한다. 공개 릴리스는 별도 승인 후에만 진행한다.

## M9 수용 기준

- [C++ 연동 설계](CPP_INTEGRATION.md)에 따라 Clang-Repl과 Cling을 Windows 배포 용량, 지원 범위, 라이선스, 유지보수 비용으로 비교한다. 별도 프로세스의 세션에서 재시작, STL, 오류와 비정상 종료 복구, 엔진이 없는 경우를 검사한다. Full의 기본 AOT 경로에 선택형 JIT 의존성을 추가하지 않는다.
- [문제 목록](../benchmarks/corpus.csv)을 출발점으로 1,000문제 목표의 층화 표본과 제외 규칙을 고정한다. 문제별 해법·판정·재현 자료, 미검증 항목과 누락을 함께 남긴다. 실전 제출은 별도 권한과 대회 규정을 확인한다.
- JIT 첫 요청과 재사용, AOT의 토큰 비율 0.50 이하와 시간 비율 1.10 이하 목표, 꼬리 지연·메모리·작성 및 디버깅 비용을 분리해 보고한다. 알고리즘이 다른 결과는 언어 오버헤드로 분류하지 않는다.
