# 팀 노트 15쪽 대조표

[목록 데이터](../stdlib/catalog.json)를 고친 뒤 `python tools/algorithm_coverage.py --write`로 세 문서를 갱신한다. `--check`는 문서와 데이터의 차이, 등록한 문제 번호와 로컬 보고서의 소스 해시를 검사한다.

15쪽의 세 단을 순서대로 읽고 굵은 글꼴의 번호 절 115개를 다시 추출해 시작 쪽과 대조했다. 번호 없는 기본 템플릿은 `template`으로 관리한다. 한 절에 여러 정리나 별도 구현이 있으면 행을 나눴다. 다음 쪽까지 이어지는 항목도 구현률에서는 한 번만 센다. 페이지별 절 수에는 이어지는 절을 포함한다.

참조 자료에는 코드별 저작권자와 재배포를 허가하는 통일된 라이선스를 확인할 근거가 없었다. 원문·코드·개인 식별 정보는 싣지 않았다. 1.5와 1.5.1은 서지 목록으로만 남기고 전체 분모에 포함한다. [기능별 원리와 의존성](ALGORITHM_CATALOG.md)과 [직접 구현 목표](MANUAL_IMPLEMENTATION.md)는 별도 표에서 볼 수 있다.

| 범위 | 항목 | 직접 | 순수 API | 일부 | 전략 | 대조 | 실전 검증 | 측정 |
|---|---|---|---|---|---|---|---|---|
| 팀 노트 | 139 | 61 | 137 | 0 | 0 | 137 | 18 | 137 |

## 6단계 판정

각 행에는 가장 높은 한 단계만 부여한다. 아래 표의 합은 139다. 직접 풀이와 기존 내장 기능은 별도 근거로 보존한다. 지역 실행 결과로 공식 AC나 모든 입력의 정확성을 추정하지 않는다.

| 상태 | 항목 수 | 기준 |
|---|---|---|
| NOT_STARTED | 2 | 서지 정보만 남겼으며 구현 작업을 시작하지 않았다. |
| DESIGNED | 0 | 원리와 적용 조건을 정리했지만 실행 가능한 구현이 등록되지 않았다. |
| PARTIAL | 0 | 문제별 직접 풀이, 내장 기능, 전략 또는 제한된 부분 API까지 있다. |
| IMPLEMENTED | 0 | 명시한 범위의 순수 ez 공개 함수와 사용 예제가 있다. 새 두 컴파일러 대조는 미등록이다. |
| TESTED | 119 | 공개 함수를 쓰는 경계·난수 입력에 독립 정답이나 증명서를 대조했다. GCC와 Clang에서 Debug·Release가 일치했다. |
| VERIFIED | 18 | TESTED 조건과 함께 이 API를 쓴 문제 풀이의 예제·난수·한계 검사가 양쪽에서 성공했다. 한계 실행 시간과 최대 RSS도 기록했다. |

순수 API는 IMPLEMENTED 이상, 대조는 TESTED 이상이다. 실전 검증은 VERIFIED다. 측정에는 [여러 함수를 함께 실행한 배치](M14_LIBRARY.md#measurements)가 포함된다. 일부는 API 범위가 제한된 행을 가리킨다. 개별 성능 목표 충족률과 구별한다.

직접 작성한 예제의 비율은 61/139 (43.9%), 범위를 갖춘 순수 ez 라이브러리 항목은 137/139 (98.6%)다. 기본 연산과 확장 연산을 따로 센다. 조회·점 갱신이 있다고 순위 검색까지 인정하지 않는다.

## 페이지별 범위

| 쪽 | 포함 절 범위 | 절 수 | 해당 쪽에 있는 항목 수 |
|---|---|---|---|
| 1 | template – 1.2.3 | 12 | 16 |
| 2 | 1.2.3 – 1.7 | 14 | 18 |
| 3 | 1.7 – 2A.5 | 10 | 10 |
| 4 | 2A.5 – 2B.8 | 14 | 14 |
| 5 | 2B.8 – 3.3.1 | 7 | 8 |
| 6 | 3.3.1 – 3.4.3 | 5 | 5 |
| 7 | 3.4.3 – 3.5 | 4 | 4 |
| 8 | 3.5 – 3.5.2 | 3 | 3 |
| 9 | 3.5.2 – 4.1 | 7 | 7 |
| 10 | 4.1 – 4.6 | 10 | 10 |
| 11 | 4.6 – 4.9.1 | 7 | 12 |
| 12 | 4.9.1 – 5.4 | 11 | 13 |
| 13 | 5.4 – 6.5 | 10 | 13 |
| 14 | 6.5 – 7.5 | 11 | 14 |
| 15 | 7.5 – 7.7 | 5 | 5 |

## 구현별 대조

직접과 제공 기능은 실제 소스에 연결한다. 일부는 지원 범위가 제한적이다. 전략은 컴파일러가 조건을 검사하는 변환이다. —는 증거를 등록하지 않았다는 뜻이다. 검사 칸은 대표 예제의 로컬 보고서 또는 API 시험을 가리킨다. 직접 구현의 세부 범위와 예제별 근거는 카탈로그에서 확인한다. BOJ 번호는 응용 후보다. 추가 풀이 링크에는 실제 적용 소스가 있다. 기존 320개 선택 목록과 온라인 정답 판정에 가산하지 않는다.

### template 기본 템플릿

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 기본 · 1 | [정수·실수·인덱스](ALGORITHM_CATALOG.md#types) | TESTED | ez.toolbox | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |

### 0 유틸리티

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 0.1 · 1 | [균등 정수·셔플](ALGORITHM_CATALOG.md#random) | TESTED | ez.toolbox | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 0.2 · 1 | [좌표 압축](ALGORITHM_CATALOG.md#compression) | VERIFIED | ez.util | [직접](../solutions/boj/18870/library.ez) | [ez 모듈](../stdlib/util.ez) [예제](../examples/m14/sequence.ez) | [독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) | [18870](https://www.acmicpc.net/problem/18870) [13547 추가 풀이](../solutions/extra/13547/library.ez) |
| 0.3 · 1 | [파라메트릭 서치](ALGORITHM_CATALOG.md#parametric_search) | TESTED | ez.optimization | [직접](../solutions/boj/1654/manual.ez) | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) | [1654](https://www.acmicpc.net/problem/1654) [2805](https://www.acmicpc.net/problem/2805) |
| 0.4 · 1 | [SWAR 정수 입력](ALGORITHM_CATALOG.md#fast_input) | TESTED | ez.toolbox | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) | [15552](https://www.acmicpc.net/problem/15552) |
| 0.5 · 1 | [대화형 입출력](ALGORITHM_CATALOG.md#interactive) | TESTED | ez.dialog | — | [ez 모듈](../stdlib/dialog.ez) [예제](../examples/m14/sphinx.ez) | [독립 대조](../tests/m14/dialog.py) | [측정](../benchmarks/results/m7-gcc.json) | 미정 |

### 1 수학

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 1.0 · 1 | [나머지 정규화](ALGORITHM_CATALOG.md#mod_normalize) | VERIFIED | ez.math | — | [ez 모듈](../stdlib/math.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | [10430](https://www.acmicpc.net/problem/10430) [2086 추가 풀이](../solutions/extra/2086/library.ez) |
| 1.1 · 1 | [모듈러 거듭제곱](ALGORITHM_CATALOG.md#mod_pow) | TESTED | ez.math | [직접](../solutions/boj/1629/manual.ez) | [ez 모듈](../stdlib/math.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | [1629](https://www.acmicpc.net/problem/1629) |
| 1.2 · 1 | [소수 법 원소와 사칙연산](ALGORITHM_CATALOG.md#mod_field) | VERIFIED | ez.residues | — | [ez 모듈](../stdlib/residues.ez) [예제](../examples/m14/residues.ez) | [독립 대조](../tests/m14/residues.py) | [묶음](M14_LIBRARY.md#measurements) | [11401](https://www.acmicpc.net/problem/11401) [13172 추가 풀이](../solutions/extra/13172/library.ez) |
| 1.2.1 · 1 | [팩토리얼·이항계수](ALGORITHM_CATALOG.md#binomial) | TESTED | ez.comb | [직접](../solutions/boj/13977/manual.ez) | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | [11401](https://www.acmicpc.net/problem/11401) [13977](https://www.acmicpc.net/problem/13977) |
| 1.2.2 · 1 | [뤼카 정리](ALGORITHM_CATALOG.md#lucas) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | [11402](https://www.acmicpc.net/problem/11402) |
| 1.2.3 · 1 | [카탈랑 수](ALGORITHM_CATALOG.md#catalan) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | [10422](https://www.acmicpc.net/problem/10422) |
| 1.2.3 · 1 | [투표 경로](ALGORITHM_CATALOG.md#ballot) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.2.3 · 1 | [완전 순열](ALGORITHM_CATALOG.md#derangement) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | [1947](https://www.acmicpc.net/problem/1947) |
| 1.2.3 · 1 | [대합 순열](ALGORITHM_CATALOG.md#involution) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.2.3 · 1 | [제2종 스털링 수와 벨 수](ALGORITHM_CATALOG.md#stirling2) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.2.3 · 2 | [제1종 스털링 수](ALGORITHM_CATALOG.md#stirling1) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.2.3 · 2 | [방데르몽드·하키 스틱·이항 제곱합](ALGORITHM_CATALOG.md#binomial_sums) | TESTED | ez.comb | — | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.2.4 · 2 | [피보나치 빠른 배가](ALGORITHM_CATALOG.md#fibonacci) | TESTED | ez.comb | [직접](../solutions/boj/11444/manual.ez) | [ez 모듈](../stdlib/comb.ez) [예제](../examples/m14/counting.ez) | [독립 대조](../tests/m14/counting.py) | [묶음](M14_LIBRARY.md#measurements) | [11444](https://www.acmicpc.net/problem/11444) |
| 1.2.5 · 2 | [피보나치 합·제곱합·최대공약수·피사노 주기](ALGORITHM_CATALOG.md#fibonacci_identities) | VERIFIED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | [2086](https://www.acmicpc.net/problem/2086) [9471](https://www.acmicpc.net/problem/9471) [2086 추가 풀이](../solutions/extra/2086/library.ez) |
| 1.3 · 2 | [확장 유클리드](ALGORITHM_CATALOG.md#extended_gcd) | TESTED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | [14565](https://www.acmicpc.net/problem/14565) |
| 1.3.1 · 2 | [일반 법 역원](ALGORITHM_CATALOG.md#mod_inverse) | TESTED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | [14565](https://www.acmicpc.net/problem/14565) |
| 1.3.2 · 2 | [일반화 중국인의 나머지 정리](ALGORITHM_CATALOG.md#crt) | VERIFIED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | [6064](https://www.acmicpc.net/problem/6064) [6064 추가 풀이](../solutions/extra/6064/library.ez) |
| 1.3.3 · 2 | [일차식 내림 합](ALGORITHM_CATALOG.md#floor_sum) | TESTED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.4 · 2 | [선형 체와 최소 소인수·φ·μ 표](ALGORITHM_CATALOG.md#linear_sieve) | TESTED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | [1929](https://www.acmicpc.net/problem/1929) |
| 1.4.1 · 2 | [뫼비우스 반전과 디리클레 합성곱](ALGORITHM_CATALOG.md#mobius) | TESTED | ez.countmore | [직접](../solutions/boj/8464/manual.ez) | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | [8464](https://www.acmicpc.net/problem/8464) |
| 1.4.1 · 2 | [서로소 쌍의 수](ALGORITHM_CATALOG.md#coprime_pairs) | TESTED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.4.1 · 2 | [몫 구간 분할](ALGORITHM_CATALOG.md#quotient_blocks) | TESTED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.4.1 · 2 | [두자오 체](ALGORITHM_CATALOG.md#dujiao) | TESTED | ez.countmore | — | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.5 · 2 | [밀러–라빈 소수 판정](ALGORITHM_CATALOG.md#miller_rabin) | NOT_STARTED | ez.math | — | — | — | — | 미정 |
| 1.5.1 · 2 | [폴라드 로](ALGORITHM_CATALOG.md#pollard_rho) | NOT_STARTED | ez.math | — | — | — | — | 미정 |
| 1.5.2 · 2 | [오일러 φ 단일값](ALGORITHM_CATALOG.md#totient_single) | TESTED | ez.countmore | [직접](../solutions/boj/11689/manual.ez) | [ez 모듈](../stdlib/countmore.ez) [예제](../examples/m14/countmore.ez) | [독립 대조](../tests/m14/countmore.py) | [묶음](M14_LIBRARY.md#measurements) | [11689](https://www.acmicpc.net/problem/11689) |
| 1.6 · 2 | [정방행렬 거듭제곱](ALGORITHM_CATALOG.md#matrix_power) | TESTED | ez.matrix | [직접](../solutions/boj/10830/manual.ez) | [ez 모듈](../stdlib/matrix.ez) [예제](../examples/m14/optimal.ez) | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) | [10830](https://www.acmicpc.net/problem/10830) |
| 1.7 · 2–3 | [정수론적 변환](ALGORITHM_CATALOG.md#ntt) | TESTED | ez.poly | [직접](../solutions/boj/1067/manual.ez) | [ez 모듈](../stdlib/poly.ez) [예제](../solutions/boj/11385/library.ez) | [독립 대조](../tests/m14/residues.py) | [묶음](M14_LIBRARY.md#measurements) | [11385](https://www.acmicpc.net/problem/11385) [1067](https://www.acmicpc.net/problem/1067) |
| 1.7.1 · 3 | [NTT 다항식 곱](ALGORITHM_CATALOG.md#poly_ntt) | VERIFIED | ez.poly | [직접](../solutions/boj/1067/manual.ez) | [ez 모듈](../stdlib/poly.ez) [예제](../solutions/boj/17104/library.ez) | [독립 대조](../tests/m14/residues.py) | [묶음](M14_LIBRARY.md#measurements) | [11385](https://www.acmicpc.net/problem/11385) [1067](https://www.acmicpc.net/problem/1067) [10531](https://www.acmicpc.net/problem/10531) [17104](https://www.acmicpc.net/problem/17104) |
| 1.7.2 · 3 | [세 법을 이용한 임의 법 곱](ALGORITHM_CATALOG.md#poly_garner) | TESTED | ez.residues | — | [ez 모듈](../stdlib/residues.ez) [예제](../examples/m14/residues.ez) | [독립 대조](../tests/m14/residues.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 1.8 · 3 | [복소 FFT](ALGORITHM_CATALOG.md#fft) | TESTED | ez.spectrum | — | [ez 모듈](../stdlib/spectrum.ez) [예제](../examples/m14/spectrum.ez) | [독립 대조](../tests/m14/spectrum.py) | [묶음](M14_LIBRARY.md#measurements) | [1067](https://www.acmicpc.net/problem/1067) |
| 1.8.1 · 3 | [FFT 정수 다항식 곱](ALGORITHM_CATALOG.md#poly_fft) | TESTED | ez.spectrum | — | [ez 모듈](../stdlib/spectrum.ez) [예제](../examples/m14/spectrum.ez) | [독립 대조](../tests/m14/spectrum.py) | [묶음](M14_LIBRARY.md#measurements) | [1067](https://www.acmicpc.net/problem/1067) [13277](https://www.acmicpc.net/problem/13277) |

### 2A 정수 기하

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 2A.1 · 3 | [정수 점·벡터·내적·외적·CCW](ALGORITHM_CATALOG.md#point_int) | TESTED | ez.geometry | [직접](../solutions/boj/11758/manual.ez) | [ez 모듈](../stdlib/geometry.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [11758](https://www.acmicpc.net/problem/11758) |
| 2A.2 · 3 | [정수 선분 교차](ALGORITHM_CATALOG.md#segment_int) | TESTED | ez.geometry | [직접](../solutions/boj/17387/manual.ez) | [ez 모듈](../stdlib/geometry.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [17387](https://www.acmicpc.net/problem/17387) |
| 2A.3 · 3 | [직선 교점의 유리 매개변수](ALGORITHM_CATALOG.md#line_int) | TESTED | ez.polygon | [직접](../solutions/boj/20149/manual.ez) | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [20149](https://www.acmicpc.net/problem/20149) |
| 2A.4 · 3 | [정수 극각 정렬](ALGORITHM_CATALOG.md#angle_int) | TESTED | ez.polygon | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 2A.5 · 3–4 | [정수 볼록 껍질](ALGORITHM_CATALOG.md#hull_int) | VERIFIED | ez.geometry | [직접](../solutions/boj/1708/manual.ez) | [ez 모듈](../stdlib/geometry.ez) [예제](../solutions/boj/1708/library.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [1708](https://www.acmicpc.net/problem/1708) |
| 2A.6 · 4 | [정수 신발끈 넓이](ALGORITHM_CATALOG.md#area_int) | TESTED | ez.polygon | [직접](../solutions/boj/2166/manual.ez) | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [2166](https://www.acmicpc.net/problem/2166) |
| 2A.6.1 · 4 | [픽의 정리](ALGORITHM_CATALOG.md#pick) | TESTED | ez.polygon | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 2A.7 · 4 | [정수 다각형 포함](ALGORITHM_CATALOG.md#polygon_int) | TESTED | ez.polygon | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [1688](https://www.acmicpc.net/problem/1688) |
| 2A.7.1 · 4 | [볼록 다각형 포함](ALGORITHM_CATALOG.md#convex_contains) | TESTED | ez.polygon | — | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [20670](https://www.acmicpc.net/problem/20670) |
| 2A.8 · 4 | [회전하는 캘리퍼스·지름](ALGORITHM_CATALOG.md#calipers) | TESTED | ez.polygon | [직접](../solutions/boj/10254/manual.ez) | [ez 모듈](../stdlib/polygon.ez) [예제](../examples/m14/polygon.ez) | [독립 대조](../tests/m14/polygon.py) | [묶음](M14_LIBRARY.md#measurements) | [10254](https://www.acmicpc.net/problem/10254) |

### 2B 실수 기하

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 2B.1 · 4 | [실수 점·벡터·내적·외적·CCW](ALGORITHM_CATALOG.md#point_real) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | [11758](https://www.acmicpc.net/problem/11758) |
| 2B.2 · 4 | [실수 선분 교차](ALGORITHM_CATALOG.md#segment_real) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | [17387](https://www.acmicpc.net/problem/17387) |
| 2B.3 · 4 | [실수 직선 교점](ALGORITHM_CATALOG.md#line_real) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | [20149](https://www.acmicpc.net/problem/20149) |
| 2B.4 · 4 | [실수 극각 정렬](ALGORITHM_CATALOG.md#angle_real) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 2B.5 · 4 | [실수 볼록 껍질](ALGORITHM_CATALOG.md#hull_real) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | [1708](https://www.acmicpc.net/problem/1708) |
| 2B.6 · 4 | [실수 다각형 넓이](ALGORITHM_CATALOG.md#area_real) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | [2166](https://www.acmicpc.net/problem/2166) |
| 2B.7 · 4 | [볼록 다각형 자르기](ALGORITHM_CATALOG.md#polygon_cut) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 2B.8 · 4–5 | [반평면 교집합](ALGORITHM_CATALOG.md#half_plane) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 2B.9 · 5 | [최소 외접원](ALGORITHM_CATALOG.md#min_circle) | TESTED | ez.plane | — | [ez 모듈](../stdlib/plane.ez) [예제](../examples/m14/plane.ez) | [독립 대조](../tests/m14/plane.py) | [묶음](M14_LIBRARY.md#measurements) | [13708](https://www.acmicpc.net/problem/13708) |

### 3 자료구조

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 3.1 · 5 | [DSU](ALGORITHM_CATALOG.md#dsu) | TESTED | ez.connect | [직접](../solutions/boj/1717/manual.ez) | [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [측정](../benchmarks/results/m4-paired-gcc.json) | [1717](https://www.acmicpc.net/problem/1717) |
| 3.1.1 · 5 | [롤백 DSU](ALGORITHM_CATALOG.md#rollback_dsu) | TESTED | ez.connect | [직접](../solutions/boj/16911/library.ez) | [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) | [16911](https://www.acmicpc.net/problem/16911) |
| 3.2 · 5 | [희소 테이블](ALGORITHM_CATALOG.md#sparse_table) | TESTED | ez.ranges | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) | [10868](https://www.acmicpc.net/problem/10868) |
| 3.3 · 5 | [Fenwick Tree](ALGORITHM_CATALOG.md#fenwick) | TESTED | ez.ranges | [직접](../solutions/boj/16975/manual.ez) | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [측정](../benchmarks/results/m4-paired-gcc.json) | [2042](https://www.acmicpc.net/problem/2042) [16975](https://www.acmicpc.net/problem/16975) |
| 3.3 · 5 | [Fenwick 누적 순위 탐색](ALGORITHM_CATALOG.md#fenwick_kth) | TESTED | ez.ranges | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) | [2243](https://www.acmicpc.net/problem/2243) |
| 3.3.1 · 5–6 | [오프라인 2D Fenwick](ALGORITHM_CATALOG.md#fenwick_2d) | VERIFIED | ez.data | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) | [11658](https://www.acmicpc.net/problem/11658) [11658 추가 풀이](../solutions/extra/11658/library.ez) |
| 3.4 · 6 | [반복형 세그먼트 트리](ALGORITHM_CATALOG.md#segment_tree) | TESTED | ez.ranges | [직접](../solutions/boj/2042/manual.ez) | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [측정](../benchmarks/results/m4-paired-gcc.json) | [2042](https://www.acmicpc.net/problem/2042) [10868](https://www.acmicpc.net/problem/10868) |
| 3.4.1 · 6 | [지연 전파 세그먼트 트리](ALGORITHM_CATALOG.md#lazy_segment_tree) | TESTED | ez.ds | [직접](../solutions/boj/10999/manual.ez) | [ez 모듈](../stdlib/ds.ez) [예제](../solutions/boj/10999/library.ez) | [독립 대조](../tests/m14/ranges.py) | [측정](../benchmarks/results/ps-interval-bench-gcc.json) | [10999](https://www.acmicpc.net/problem/10999) [16975](https://www.acmicpc.net/problem/16975) |
| 3.4.2 · 6 | [머지 소트 트리](ALGORITHM_CATALOG.md#merge_sort_tree) | TESTED | ez.ranges | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) | [13537](https://www.acmicpc.net/problem/13537) |
| 3.4.3 · 6–7 | [Segment Tree Beats](ALGORITHM_CATALOG.md#segment_beats) | VERIFIED | ez.advanced | [직접](../solutions/boj/17474/manual.ez) | [ez 모듈](../stdlib/advanced.ez) [예제](../examples/m14/advanced.ez) | [독립 대조](../tests/m14/advanced.py) | [묶음](M14_LIBRARY.md#measurements) | [17474](https://www.acmicpc.net/problem/17474) [17474 추가 풀이](../solutions/extra/17474/library.ez) |
| 3.4.4 · 7 | [영속 세그먼트 트리](ALGORITHM_CATALOG.md#persistent_segment_tree) | VERIFIED | ez.data | [직접](../solutions/boj/13517/manual.ez) | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) | [7469](https://www.acmicpc.net/problem/7469) [16978](https://www.acmicpc.net/problem/16978) [13517](https://www.acmicpc.net/problem/13517) [16978 추가 풀이](../solutions/extra/16978/library.ez) |
| 3.4.5 · 7 | [리차오 트리](ALGORITHM_CATALOG.md#li_chao) | TESTED | ez.optimization | — | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) | [12795](https://www.acmicpc.net/problem/12795) |
| 3.5 · 7–8 | [스플레이 트리·순서 통계](ALGORITHM_CATALOG.md#splay) | TESTED | ez.data | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 3.5.1 · 8 | [암시적 트립](ALGORITHM_CATALOG.md#treap) | TESTED | ez.advanced | — | [ez 모듈](../stdlib/advanced.ez) [예제](../examples/m14/advanced.ez) | [독립 대조](../tests/m14/advanced.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 3.5.2 · 8–9 | [링크 컷 트리](ALGORITHM_CATALOG.md#link_cut) | TESTED | ez.data | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) | [2927](https://www.acmicpc.net/problem/2927) |
| 3.6 · 9 | [이진 XOR 트라이](ALGORITHM_CATALOG.md#xor_trie) | VERIFIED | ez.data | [직접](../solutions/boj/16903/manual.ez) | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) | [16903](https://www.acmicpc.net/problem/16903) [13504 추가 풀이](../solutions/extra/13504/library.ez) |
| 3.7 · 9 | [모 알고리즘](ALGORITHM_CATALOG.md#mo) | VERIFIED | ez.data | [직접](../solutions/boj/13548/library.ez) | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) | [13547](https://www.acmicpc.net/problem/13547) [13548](https://www.acmicpc.net/problem/13548) [13547 추가 풀이](../solutions/extra/13547/library.ez) |
| 3.7.1 · 9 | [제곱근 분할](ALGORITHM_CATALOG.md#sqrt_decomposition) | TESTED | ez.ranges | — | [ez 모듈](../stdlib/ranges.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) | [14504](https://www.acmicpc.net/problem/14504) |
| 3.8 · 9 | [오프라인 동적 연결성](ALGORITHM_CATALOG.md#offline_connectivity) | TESTED | ez.connect | [직접](../solutions/boj/16911/library.ez) | [ez 모듈](../stdlib/connect.ez) [예제](../examples/m14/ranges.ez) | [독립 대조](../tests/m14/ranges.py) | [묶음](M14_LIBRARY.md#measurements) | [16911](https://www.acmicpc.net/problem/16911) |
| 3.9 · 9 | [CDQ 3차원 지배 개수](ALGORITHM_CATALOG.md#cdq) | TESTED | ez.data | — | [ez 모듈](../stdlib/data.ez) [예제](../examples/m14/data.ez) | [독립 대조](../tests/m14/data.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |

### 4 그래프와 유량

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 4.1 · 9–10 | [압축 인접 배열 CSR](ALGORITHM_CATALOG.md#csr) | TESTED | ez.paths | [직접](../solutions/boj/2188/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [24444](https://www.acmicpc.net/problem/24444) [2188](https://www.acmicpc.net/problem/2188) |
| 4.2 · 10 | [너비 우선 탐색](ALGORITHM_CATALOG.md#bfs) | TESTED | ez.graph | [직접](../solutions/boj/2178/manual.ez) | [ez 모듈](../stdlib/graph.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [24444](https://www.acmicpc.net/problem/24444) [2178](https://www.acmicpc.net/problem/2178) |
| 4.2.1 · 10 | [0-1 BFS](ALGORITHM_CATALOG.md#bfs01) | TESTED | ez.paths | — | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [13549](https://www.acmicpc.net/problem/13549) |
| 4.3 · 10 | [다익스트라](ALGORITHM_CATALOG.md#dijkstra) | VERIFIED | ez.graph | [직접](../solutions/boj/1753/manual.ez) | [ez 모듈](../stdlib/graph.ez) [예제](../solutions/boj/1753/library.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [1753](https://www.acmicpc.net/problem/1753) [1916](https://www.acmicpc.net/problem/1916) |
| 4.3.1 · 10 | [벨만–포드](ALGORITHM_CATALOG.md#bellman_ford) | TESTED | ez.paths | [직접](../solutions/boj/11657/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [11657](https://www.acmicpc.net/problem/11657) |
| 4.3.2 · 10 | [플로이드–워셜](ALGORITHM_CATALOG.md#floyd_warshall) | TESTED | ez.paths | [직접](../solutions/boj/11404/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [11404](https://www.acmicpc.net/problem/11404) |
| 4.4 · 10 | [칸 위상 정렬](ALGORITHM_CATALOG.md#topological_sort) | TESTED | ez.paths | [직접](../solutions/boj/2252/manual.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [2252](https://www.acmicpc.net/problem/2252) |
| 4.5 · 10 | [크루스칼](ALGORITHM_CATALOG.md#kruskal) | TESTED | ez.paths | [직접](../solutions/boj/1197/library.ez) | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [1197](https://www.acmicpc.net/problem/1197) |
| 4.5.1 · 10 | [프림](ALGORITHM_CATALOG.md#prim) | TESTED | ez.paths | — | [ez 모듈](../stdlib/paths.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [1197](https://www.acmicpc.net/problem/1197) |
| 4.6 · 10–11 | [타잔 강연결 성분](ALGORITHM_CATALOG.md#scc) | TESTED | ez.components | [직접](../examples/manual/tarjan.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [2150](https://www.acmicpc.net/problem/2150) |
| 4.6.1 · 11 | [2-SAT](ALGORITHM_CATALOG.md#two_sat) | TESTED | ez.components | [직접](../solutions/boj/11281/manual.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [11281](https://www.acmicpc.net/problem/11281) |
| 4.7 · 11 | [단절점](ALGORITHM_CATALOG.md#articulation) | TESTED | ez.components | [직접](../solutions/boj/11266/manual.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [11266](https://www.acmicpc.net/problem/11266) |
| 4.7 · 11 | [단절선](ALGORITHM_CATALOG.md#bridge) | TESTED | ez.components | [직접](../solutions/boj/11400/library.ez) | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | [11400](https://www.acmicpc.net/problem/11400) |
| 4.7 · 11 | [정점 이중연결 성분](ALGORITHM_CATALOG.md#bcc) | TESTED | ez.components | — | [ez 모듈](../stdlib/components.ez) [예제](../examples/m14/graph.ez) | [독립 대조](../tests/m14/graph.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 4.8 · 11 | [이분 그래프 증강 경로 매칭](ALGORITHM_CATALOG.md#bipartite_matching) | TESTED | ez.matching | [직접](../solutions/boj/2188/manual.ez) | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) | [2188](https://www.acmicpc.net/problem/2188) |
| 4.8.1 · 11 | [쾨니그 정리와 최소 정점 덮개](ALGORITHM_CATALOG.md#konig) | TESTED | ez.matching | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) | [2051](https://www.acmicpc.net/problem/2051) |
| 4.8.1 · 11 | [최대 독립 집합·최소 간선 덮개](ALGORITHM_CATALOG.md#matching_duals) | TESTED | ez.matching | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 4.8.1 · 11 | [DAG 최소 경로 덮개·딜워스 정리](ALGORITHM_CATALOG.md#dag_path_cover) | TESTED | ez.matching | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 4.8.1 · 11 | [홀의 정리](ALGORITHM_CATALOG.md#hall) | TESTED | ez.matching | — | [ez 모듈](../stdlib/matching.ez) [예제](../examples/m14/matching.ez) | [독립 대조](../tests/m14/matching.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 4.9 · 11 | [에드몬드–카프 최대 유량](ALGORITHM_CATALOG.md#edmonds_karp) | TESTED | ez.networks | [직접](../solutions/boj/6086/manual.ez) | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) | [6086](https://www.acmicpc.net/problem/6086) |
| 4.9.1 · 11–12 | [디닉 최대 유량](ALGORITHM_CATALOG.md#dinic) | VERIFIED | ez.flow | [직접](../solutions/boj/17412/manual.ez) | [ez 모듈](../stdlib/flow.ez) [예제](../solutions/boj/17412/library.ez) | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) | [6086](https://www.acmicpc.net/problem/6086) [17412](https://www.acmicpc.net/problem/17412) |
| 4.9.1 · 12 | [최소 컷 복원](ALGORITHM_CATALOG.md#minimum_cut) | TESTED | ez.networks | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) | [13161](https://www.acmicpc.net/problem/13161) |
| 4.9.2 · 12 | [최소 비용 최대 유량](ALGORITHM_CATALOG.md#mcmf) | TESTED | ez.networks | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) | [11405](https://www.acmicpc.net/problem/11405) |
| 4.9.3 · 12 | [이진 선택 비용의 컷 모델링](ALGORITHM_CATALOG.md#cut_model) | TESTED | ez.networks | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) | [13161](https://www.acmicpc.net/problem/13161) |
| 4.9.3 · 12 | [최대 가중 폐포](ALGORITHM_CATALOG.md#max_closure) | TESTED | ez.networks | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 4.9.4 · 12 | [하한 유량·순환·최소 및 최대 유량](ALGORITHM_CATALOG.md#lower_flow) | TESTED | ez.networks | — | [ez 모듈](../stdlib/networks.ez) [예제](../examples/m14/networks.ez) | [독립 대조](../tests/m14/networks.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |

### 5 트리

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 5.1 · 12 | [루트 트리 BFS와 부모·깊이·부분 크기](ALGORITHM_CATALOG.md#tree_bfs) | TESTED | ez.rooted | [직접](../solutions/boj/15681/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | [11725](https://www.acmicpc.net/problem/11725) [15681](https://www.acmicpc.net/problem/15681) |
| 5.1.1 · 12 | [트리 DFS 전위 순회](ALGORITHM_CATALOG.md#tree_dfs) | TESTED | ez.rooted | [직접](../solutions/boj/11725/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | [15681](https://www.acmicpc.net/problem/15681) [11725](https://www.acmicpc.net/problem/11725) |
| 5.1.2 · 12 | [트리 DP](ALGORITHM_CATALOG.md#tree_dp) | TESTED | ez.rooted | [직접](../solutions/boj/1949/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | [1949](https://www.acmicpc.net/problem/1949) [2533](https://www.acmicpc.net/problem/2533) |
| 5.1.3 · 12 | [작은 집합부터 합치기·일괄 오프셋](ALGORITHM_CATALOG.md#small_to_large) | TESTED | ez.treemore | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 5.2 · 12 | [이진 리프팅·최소 공통 조상](ALGORITHM_CATALOG.md#lca) | VERIFIED | ez.tree | [직접](../solutions/boj/11438/manual.ez) | [ez 모듈](../stdlib/tree.ez) [예제](../solutions/boj/11438/library.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | [11438](https://www.acmicpc.net/problem/11438) |
| 5.3 · 12 | [오일러 순회로 부분 트리 평탄화](ALGORITHM_CATALOG.md#euler_tree) | TESTED | ez.rooted | [직접](../solutions/boj/17429/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | [14268](https://www.acmicpc.net/problem/14268) [17429](https://www.acmicpc.net/problem/17429) |
| 5.4 · 12–13 | [무거운 경로 분할 HLD](ALGORITHM_CATALOG.md#hld) | TESTED | ez.rooted | [직접](../solutions/boj/13510/manual.ez) | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | [13510](https://www.acmicpc.net/problem/13510) |
| 5.5 · 13 | [센트로이드 분할](ALGORITHM_CATALOG.md#centroid) | TESTED | ez.treemore | [직접](../solutions/boj/13514/manual.ez) | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) | [13514](https://www.acmicpc.net/problem/13514) |
| 5.6 · 13 | [트리 중심](ALGORITHM_CATALOG.md#tree_center) | TESTED | ez.rooted | — | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 5.6.1 · 13 | [AHU 트리 동형](ALGORITHM_CATALOG.md#tree_isomorphism) | TESTED | ez.treemore | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 5.7 · 13 | [케일리 공식과 프뤼퍼 수열](ALGORITHM_CATALOG.md#prufer) | TESTED | ez.rooted | — | [ez 모듈](../stdlib/rooted.ez) [예제](../examples/m14/trees.ez) | [독립 대조](../tests/m14/trees.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 5.7 · 13 | [포리스트의 연결과 지정 루트 세기](ALGORITHM_CATALOG.md#forest_counts) | TESTED | ez.treemore | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 5.7 · 13 | [키르히호프 행렬 트리 정리](ALGORITHM_CATALOG.md#matrix_tree) | TESTED | ez.treemore | — | [ez 모듈](../stdlib/treemore.ez) [예제](../examples/m14/treemore.ez) | [독립 대조](../tests/m14/treemore.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |

### 6 동적 계획법과 게임

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 6.1 · 13 | [분할 정복 DP 최적화](ALGORITHM_CATALOG.md#divide_dp) | TESTED | ez.optimization | — | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) | [13261](https://www.acmicpc.net/problem/13261) |
| 6.2 · 13 | [비트마스크 DP·부분마스크 순회](ALGORITHM_CATALOG.md#bitmask_dp) | TESTED | ez.games | [직접](../solutions/boj/2098/manual.ez) | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) | [2098](https://www.acmicpc.net/problem/2098) |
| 6.3 · 13 | [엄격 증가 LIS 길이](ALGORITHM_CATALOG.md#lis) | VERIFIED | ez.dp | [직접](../solutions/boj/14003/manual.ez) | [ez 모듈](../stdlib/dp.ez) [예제](../solutions/boj/12015/library.ez) | [독립 대조](../tests/m14/sequence.py) | [측정](../benchmarks/results/m8-gcc.json) | [12015](https://www.acmicpc.net/problem/12015) [14003](https://www.acmicpc.net/problem/14003) |
| 6.3 · 13 | [LIS 수열 복원](ALGORITHM_CATALOG.md#lis_restore) | TESTED | ez.dp | [직접](../solutions/boj/14003/manual.ez) | [ez 모듈](../stdlib/dp.ez) [예제](../examples/m14/sequence.ez) | [독립 대조](../tests/m14/sequence.py) | [묶음](M14_LIBRARY.md#measurements) | [14003](https://www.acmicpc.net/problem/14003) |
| 6.4 · 13 | [최장 공통 부분 수열과 복원](ALGORITHM_CATALOG.md#lcs) | TESTED | ez.textindex | [직접](../solutions/boj/9252/manual.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [9252](https://www.acmicpc.net/problem/9252) [9251](https://www.acmicpc.net/problem/9251) |
| 6.5 · 13–14 | [볼록 껍질 트릭](ALGORITHM_CATALOG.md#cht) | TESTED | ez.optimization | [직접](../solutions/boj/13263/manual.ez) | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) | [13263](https://www.acmicpc.net/problem/13263) |
| 6.6 · 14 | [크누스 최적화](ALGORITHM_CATALOG.md#knuth) | TESTED | ez.optimization | [직접](../solutions/boj/11066/manual.ez) | [ez 모듈](../stdlib/optimization.ez) [예제](../examples/m14/optimal.ez) | [독립 대조](../tests/m14/optimal.py) | [묶음](M14_LIBRARY.md#measurements) | [11066](https://www.acmicpc.net/problem/11066) |
| 6.7 · 14 | [부분집합 합 SOS DP와 역변환](ALGORITHM_CATALOG.md#sos) | TESTED | ez.games | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 6.8 · 14 | [스프라그–그런디](ALGORITHM_CATALOG.md#grundy) | TESTED | ez.games | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) | [16877](https://www.acmicpc.net/problem/16877) |
| 6.8 · 14 | [님·미제르 님·한 번에 최대 k개](ALGORITHM_CATALOG.md#nim) | TESTED | ez.games | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) | [11868](https://www.acmicpc.net/problem/11868) [11694](https://www.acmicpc.net/problem/11694) |
| 6.8 · 14 | [최대 k더미 동시 변경·계단 님](ALGORITHM_CATALOG.md#nim_variants) | TESTED | ez.games | — | [ez 모듈](../stdlib/games.ez) [예제](../examples/m14/games.ez) | [독립 대조](../tests/m14/games.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |

### 7 문자열

| 절 · 쪽 | 항목 | 상태 | 모듈 | 직접 | 제공 기능 | 검사 | 측정 | BOJ |
|---|---|---|---|---|---|---|---|---|
| 7.1 · 14 | [문자 트라이](ALGORITHM_CATALOG.md#trie) | TESTED | ez.string | [직접](../solutions/boj/5052/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [14425](https://www.acmicpc.net/problem/14425) [5052](https://www.acmicpc.net/problem/5052) |
| 7.2 · 14 | [접두 함수·실패 함수](ALGORITHM_CATALOG.md#prefix_function) | TESTED | ez.string | [직접](../solutions/boj/1305/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [1305](https://www.acmicpc.net/problem/1305) |
| 7.2 · 14 | [KMP](ALGORITHM_CATALOG.md#kmp) | VERIFIED | ez.string | [직접](../solutions/boj/1786/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../solutions/boj/1786/library.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [1786](https://www.acmicpc.net/problem/1786) |
| 7.2.1 · 14 | [비교 규칙을 바꾼 KMP](ALGORITHM_CATALOG.md#kmp_variant) | TESTED | ez.textindex | — | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | 미정 |
| 7.2.2 · 14 | [아호–코라식](ALGORITHM_CATALOG.md#aho_corasick) | TESTED | ez.automata | [직접](../solutions/boj/9250/manual.ez) | [ez 모듈](../stdlib/automata.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [9250](https://www.acmicpc.net/problem/9250) |
| 7.3 · 14 | [두 법 문자열 롤링 해시](ALGORITHM_CATALOG.md#rolling_hash) | TESTED | ez.toolbox | — | [ez 모듈](../stdlib/toolbox.ez) [예제](../examples/m14/toolbox.ez) | [독립 대조](../tests/m14/toolbox.py) | [묶음](M14_LIBRARY.md#measurements) | [15829](https://www.acmicpc.net/problem/15829) |
| 7.4 · 14 | [Z 함수](ALGORITHM_CATALOG.md#z_function) | TESTED | ez.textindex | — | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [13713](https://www.acmicpc.net/problem/13713) |
| 7.5 · 14–15 | [매내처](ALGORITHM_CATALOG.md#manacher) | VERIFIED | ez.string | [직접](../solutions/boj/13275/manual.ez) | [ez 모듈](../stdlib/string.ez) [예제](../solutions/boj/13275/library.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [13275](https://www.acmicpc.net/problem/13275) |
| 7.6 · 15 | [접미사 배열](ALGORITHM_CATALOG.md#suffix_array) | TESTED | ez.textindex | [직접](../solutions/boj/9248/manual.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [9248](https://www.acmicpc.net/problem/9248) |
| 7.6.1 · 15 | [카사이 LCP 배열](ALGORITHM_CATALOG.md#kasai) | TESTED | ez.textindex | [직접](../solutions/boj/9248/manual.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [9248](https://www.acmicpc.net/problem/9248) |
| 7.6.2 · 15 | [서로 다른 부분 문자열 수](ALGORITHM_CATALOG.md#distinct_substrings) | TESTED | ez.textindex | [직접](../solutions/boj/11478/library.ez) | [ez 모듈](../stdlib/textindex.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [11478](https://www.acmicpc.net/problem/11478) |
| 7.7 · 15 | [접미사 오토마톤](ALGORITHM_CATALOG.md#suffix_automaton) | TESTED | ez.automata | — | [ez 모듈](../stdlib/automata.ez) [예제](../examples/m14/strings.ez) | [독립 대조](../tests/m14/strings.py) | [묶음](M14_LIBRARY.md#measurements) | [11478](https://www.acmicpc.net/problem/11478) |

## 원문을 옮기기 전에 확인할 경계

아래는 독립적으로 계산한 작은 사례다. 원문 C++의 실행 결과를 보고한 것은 아니다.

- **0.4 입력** · 입력이 공백뿐이면 숫자 변환 전에 EOF에 도달한다. 부호만 있는 마지막 토큰도 숫자 0과 구분해야 한다. 원문에서 공백 탐색이 실제 길이를 넘지 않는지와 음수 최솟값을 양수로 바꾸는 경로를 확인해야 한다.
- **1.0 정규화** · m=2⁶³−1, a=1이면 답은 1이다. 양의 나머지에 m을 먼저 더하면 부호 있는 64비트 중간값은 2⁶³이 된다. 음수일 때만 보정한다.
- **2A.1 기하** · 가로와 세로 길이가 각각 2⁶⁴−1이면 외적은 (2⁶⁴−1)²이다. 좌표가 i64라고 해서 모든 외적이 부호 있는 i128에 들어가지는 않는다.
- **2B.1·2B.5 실수** · 0, 0.75ε, 1.5ε를 ε 이내면 같다고 정의하면 앞의 두 쌍만 같다. 이 관계는 추이적이지 않아 정렬된 인접 중복 제거의 동등성 조건을 깨뜨린다.
- **3.4.1 합성** · [2,5)에 +3을 하면 전체 합은 9 증가한다. 대입 4 뒤 +3은 7이고 반대 순서는 4다. 가산 전용 검사는 대입·아핀 합성을 보장하지 않는다.
- **4.7 무방향 그래프** · 두 정점을 평행 간선 둘로 이으면 어느 한 간선을 지워도 연결된다. 부모로 가는 모든 간선을 무시하면 단절선 오판이 가능하다.
- **6.3 LIS** · [2,2]는 엄격 증가 길이 1, 비감소 길이 2다. 전략의 길이 일치만으로 수열 복원이나 동률 선택을 검증할 수 없다.
