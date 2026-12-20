# 실행 계획과 결과를 대조하는 방법

## 호출 전개를 비교하는 절차

```sh
build/ezc plan examples/functions/adapters.ez --json
build/ezc plan examples/functions/adapters.ez --json --opt
build/ezc emit examples/functions/adapters.ez --release --opt
```

두 계획의 `time`은 O(N log N)이다. 첫 번째 계획의 `composition.calls`에는
double, successor와 steps의 호출당 비용이 있다. 두 번째 계획에서 앞의 두 함수가
`composition.inlined`로 이동한다. 그 이유와 소스 위치를 확인할 수 있다.
기록되는 비용은 선택된 IR의 상계다. C++ 컴파일러가 추가로 적용하는 변환과 기계어 실행 시간은 별도로 측정한다.

저장소 루트에서 다음 명령을 실행한다.

```sh
ezc plan examples/algorithm/range.ez
ezc plan examples/algorithm/range.ez --json --strategy reference
echo "3 1 1 1 2 3 1 1 2 7 2 1 3" | ezc compare examples/algorithm/range.ez --json
ezc stress examples/algorithm/check.ez --reference --trials 64 --boundary --shrink array --json
ezc export examples/algorithm/range.ez --target cpp -o submission.cpp
```

계획에는 source의 인스턴스, 요청과 선택, 조건과 후보별 구축·변경·조회·저장 비용이 나온다. 위 예제는 TwoFenwick과 Direct가 모두 20을 출력한다. CHECKED_CONSTRUCTION은 등록된 대수 조건과 호환 서명을 확인한 결과다. 검증 대상 선언 자체가 실행 성공을 의미하지 않는다.

compare는 같은 소스를 참조 설정과 선택 설정에서 따로 빌드한다. 양쪽이 정상 종료했을 때 stdout 바이트를 비교한다. JSON의 first_difference_byte는 0부터 센다. 시간 초과나 참조 오류에는 역할과 종료 상태가 남는다. 같은 계획이 두 번 선택될 수도 있으므로 이름을 확인한다. AC는 이 입력의 일치만 뜻한다.

verify, stress, replay에서 --reference는 외부 정답기 대신 동일 소스의 참조 설정을 사용한다. 빌드 캐시를 분리하며 기존 판정기, --exact, ProblemSpec 구조 축소를 공유한다. shrink는 verify에 --shrink array를 기본으로 지정한다. 구조가 다르면 --shrink로 명시한다. 실제 실패 사례는 비공개 로컬 폴더에 남는다. 측정은 benchmark, 연산 수는 profile, 관측점은 trace를 사용한다.
