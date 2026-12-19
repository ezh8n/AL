# Codex 시작 프롬프트

아래 내용을 프로젝트를 연 Codex의 첫 요청으로 사용한다.

---

이 저장소의 AL(Algorithm Language)을 본격적으로 개발하자. 경쟁 프로그래밍 문제 풀이에 최적화한 독자 언어와 Rust 기반 전용 IDE를 만든다. Windows 우선이며, 기존 C++ 코드·팀노트를 재사용하고 AL/C++를 동일한 테스트 엔진에서 비교할 수 있어야 한다. 장기적으로 실제 C++ JIT 인터프리터도 선택 기능으로 통합한다. 프로그램 실행은 GPT 및 네트워크 연결에 의존하지 않아야 한다.

우선 AGENTS.md와 docs/HANDOFF.md, SPEC.md, ARCHITECTURE.md, ROADMAP.md, CPP_INTEGRATION.md, TEST_REPORT.md, GITHUB.md를 읽어라. 파일과 기존 구현을 조사하여 명세와 실제 지원 범위를 구분해라. GitHub 계정은 ezh8n이며 권장 저장소는 ezh8n/AL(private)이다. 실제 인증/원격 생성 여부를 확인하고, 소유자의 승인 없이 생성·공개·push·강제 변경하지 마라.

먼저 로컬 툴체인과 기준선을 검증하고 기존 테스트를 전부 실행해라. Rust IDE는 현재 소스만 있으며 빌드와 실제 GUI 실행을 검증해야 한다. 이후 M1의 공통 실행/채점 엔진을 설계하고, Rust IDE의 native C++ 실행 모드를 실제 구현 및 테스트하라. AL 실행과 제출용 C++ export 회귀가 없어야 한다. C++ compile/run과 JIT를 구분하고, LLVM은 선택적 후속 기능으로 둬라. 기존 C++ bootstrap compiler는 대체 구현이 동등성 테스트를 통과하기 전 제거하지 마라.

다음으로 함수/재귀/문자열/비트/다차원 배열과 PS용 입력 스키마·반례 축소·자료구조 라이브러리를 단계적으로 구현한다. 각 단계의 구체적인 acceptance test, 독립 oracle, 오류 경로 및 성능 측정을 먼저 정의한다. 한 단계에서 변경 범위를 제한하고, 실제 결과를 docs/HANDOFF.md와 TEST_REPORT.md에 기록한다. 테스트를 수행하지 못했으면 정확한 이유를 남긴다. 구현되지 않은 기능을 완료로 표현하지 마라.

이번 첫 작업은 M0 기준선 고정과 M1의 작은 구현 단위(공통 runner 및 C++ native 모드의 첫 기능)까지다. 설계 결정을 정리한 뒤 실제 코드를 변경하고 검증해라. 다음 단계로 넘어가기 전 변경 사항, 검사 결과, 남은 blocker를 보고해라.

---
