# 개발 시작점

**ez 0.8.0 · M7 비용 분석과 인터랙티브 실행**이 현재 기준이다. 언어 소스는 `.ez`만 받는다. 명령은 `ezc`, 앱은 `ez Studio`, GitHub 프로젝트는 `ezh8n/ez`다.

1. [개발 규칙](AGENTS.md), [현재 상태](docs/STATUS.md), [검사 기록](docs/TEST_REPORT.md)을 읽는다. [README](README.md)에서 CLI와 Studio를 빌드하고 샘플 실행, 반례 저장·재생, Release 제출본 생성을 재현한다.
2. 변경 범위에 맞춰 M1 [IR](docs/IR_DESIGN.md), M2 [입력·좌표](docs/PROBLEM_SPEC.md), M3 [채점](docs/EXECUTION.md), M4 [자료구조](docs/STDLIB.md)·[혼합 제출](docs/CPP_INTEGRATION.md), M5 [작업 공간과 취소](docs/adr/0009-studio.md), M6 [계약과 추적](docs/adr/0010-contracts-trace.md), M7 [비용과 대화](docs/adr/0011-m7-cost-interaction.md)의 회귀 기준을 확인한다.
3. 다음 작업은 **M8 선언식과 검증 가능한 최적화**이다. [로드맵](docs/ROADMAP.md)과 [인수인계](docs/HANDOFF.md)에서 선행 조건을 읽고 [검증 설계](docs/VERIFICATION.md)에 따라 참조 전개, 독립 정답기, 경계 사례와 변환의 전제조건을 먼저 정리한다.

원격 작업과 배포는 [저장소 운영 규칙](docs/GITHUB.md)을 확인한다.
