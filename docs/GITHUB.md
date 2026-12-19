# GitHub 연결 및 Codex 시작

사용자 GitHub ID: `ezh8n`. 권장 저장소: `ezh8n/AL` (private로 시작하는 제안). **이 파일은 실제 계정 연결·원격 저장소 생성·push 성공을 의미하지 않는다.** 현재 배포본에는 인증 정보나 `.git` 디렉터리가 없다. 기존 동명 저장소가 있는지 확인하지 못했으므로 덮어쓰지 않는다.

## 방법 A: Codex Desktop + 로컬 GitHub CLI (Windows PowerShell)

이 ZIP을 풀고 `AL-Codex` 폴더를 Codex에서 연다. Git과 GitHub CLI(`gh`)가 설치되어 있는지 확인한다.

```powershell
git --version
gh --version
gh auth login
gh auth status
gh api user --jq .login
```

마지막 출력이 `ezh8n`인지 확인한다. GitHub가 표시하는 브라우저 로그인/승인 절차를 이용한다. 토큰, 비밀번호는 채팅이나 파일에 붙여넣지 않는다.

```powershell
gh repo view ezh8n/AL --json nameWithOwner,visibility,url
```

저장소가 이미 있다면 먼저 그 저장소의 내용을 확인하고 새 브랜치나 별도 폴더에서 병합한다. 강제 push, 임의 덮어쓰기는 하지 않는다. 네트워크 오류/권한 오류를 저장소 부재로 해석하지 않는다.

새 저장소가 필요하고 **소유자가 이름과 private 여부를 승인한 경우**, 루트에서:

```powershell
git init -b main
git add .
git status
git diff --cached --stat
git commit -m "Initialize AL development baseline"
gh repo create ezh8n/AL --private --source=. --remote=origin --push
git remote -v
gh repo view ezh8n/AL --json nameWithOwner,visibility,url
```

Git author identity가 설정되어 있지 않으면 자신의 이름 및 GitHub 검증 이메일(또는 noreply 이메일)을 로컬 repository 설정으로 지정한다. 이 명령은 기존 remote가 없는 새 저장소에 대한 예시다. `gh repo create`가 실패하면 원인을 확인하고 push 성공으로 보고하지 않는다. 라이선스/공개 전환은 별도 결정이다.

## 방법 B: 이미 만든 GitHub 저장소

GitHub UI에서 비어 있는 비공개 저장소를 만든 뒤, 실제 URL을 확인한다. 이 경우 위 `gh repo create` 대신 아래를 실행한다(기존 remote가 없는 경우만).

```powershell
git remote add origin https://github.com/ezh8n/AL.git
git push -u origin main
```

Codex 클라우드에서도 접근하려면 Codex의 GitHub 계정 연결 및 해당 repo 접근 승인 절차를 거친다. ChatGPT의 GitHub 연결이 곧 Codex 클라우드의 모든 저장소 접근 권한을 뜻하지는 않는다. 로컬 Codex는 프로젝트 폴더를 열어 Git/CLI 기반으로 작업할 수 있다.

## 권장 운영

- 초기에는 private. `main`은 검증된 기준선으로 유지. 기능별 branch와 PR을 사용한다.
- `.github/workflows/ci.yml`은 Linux C++20 컴파일러 baseline 및 AL–C++ oracle 테스트를 실행하도록 작성했다. 원격에서 아직 실행되지 않았다.
- Rust `Cargo.lock`은 최초 정상 빌드에서 생성하고 앱 저장소에 커밋한다. 이후 Rust GUI check/test CI를 별도 추가한다.
- Build/target/exe/cache, 자격 증명, 제3자 팀노트(권한 미확인), 비공개 대회 자료는 commit하지 않는다.
