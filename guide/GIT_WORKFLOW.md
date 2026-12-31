# MEALMATE Git 협업 가이드

Windows PowerShell 기준입니다. 각 기능은 최신 `dev`에서 시작해 PR로 통합합니다. 팀은 `dev`에서 Streamlit 통합 테스트를 하고, 저장소 관리자(`@juno-log`)가 배포·시연용 `main`에 반영합니다.

## 브랜치와 권한

| 브랜치 | 용도 | 예시 |
| --- | --- | --- |
| `main` | 최종 배포 및 시연 | `dev`에서 검증한 버전을 PR로 반영 |
| `dev` | 통합 개발 및 테스트 | 기능 PR의 기본 대상 |
| `feature/*` | 기능별 작업 | `feature/login`, `feature/ai-menu`, `feature/map`, `feature/review`, `feature/mypage` |
| `demo` | 이전 버전 보관 | 관리자만 관리 |

| 원격 저장소 작업 | 관리자 | 쓰기 권한이 있는 개발자 |
| --- | --- | --- |
| `main`, `dev` 직접 푸시 | 가능 | 제한 |
| `main`, `dev` 삭제 | 관리자만 가능¹ | 제한 |
| `feature/*` 생성·푸시·삭제 | 가능 | 가능 |
| `feature/*` 외 브랜치 생성 | 가능 | 제한 |
| PR 생성 | 가능 | 가능 |
| `dev` PR 병합 | 가능 | `@juno-log` 승인 후 가능 |
| `main` PR 병합 | 가능 | 제한 |

¹ GitHub 기본 브랜치인 `dev`를 삭제하려면 관리자가 먼저 기본 브랜치를 변경해야 합니다.

## 1. 최신 dev 가져오기

처음 합류한다면 상위 작업 폴더에서 저장소를 클론합니다. 이미 클론했다면 기존 저장소에서 `git status`부터 실행하세요. 작업 중인 변경은 브랜치 전환 전에 별도로 보관합니다.
#### ** dev branch를 clone하고 main branch까지 remote / 각 기능 또는 개발자별로 branch 분리하여 개발 후 dev에 PR 신청
```powershell
git clone -b dev --single-branch https://github.com/juno-log/MEALMATE.git
cd MEALMATE

git remote set-branches origin dev main
git fetch origin
git branch --track main origin/main
git branch
```

로컬에 `dev`가 없으면 처음 한 번 `git switch --track origin/dev`를 실행합니다. 평소에는 아래 순서로 최신 상태를 가져옵니다.

```powershell
git switch dev
git pull --ff-only origin dev
```

## 2. 기능 브랜치에서 개발하고 푸시하기

`feature/login`은 예시입니다. 브랜치 이름은 `feature/` 뒤에 기능 이름을 한 단계로 붙여 정합니다.

```powershell
git switch -c feature/login
git branch --show-current
```

[빠른 시작](../QUICKSTART.md)에 따라 앱을 실행하고 수정 사항을 테스트합니다. 아래 경로는 실제 수정한 파일 경로로 바꿉니다. 커밋 전 `.env`, API 키, 가상환경 파일이 포함되지 않았는지 확인합니다.

```powershell
git status --short
git diff
git add -- frontend/views/meals.py
git diff --cached
git commit -m "feat: 로그인 기능 구현"
git push -u origin feature/login
```

## 3. dev로 PR 보내기

1. GitHub에서 **Pull requests → New pull request**를 열고 **base**를 `dev`, **compare**를 `feature/login`으로 선택합니다.
2. 변경 사항과 테스트 결과를 적고 PR을 생성합니다. 새 커밋을 올리면 기존 승인이 취소되므로 다시 리뷰를 요청합니다.
3. `@juno-log`가 승인하면 쓰기 권한이 있는 개발자도 병합할 수 있습니다. 관리자가 직접 작성한 PR은 본인이 승인할 수 없으므로 필요한 경우 관리자 예외로 병합합니다.

`dev`와 충돌하면 기능 브랜치에서 최신 `origin/dev`를 병합합니다. 충돌 파일을 수정하고 `git add -- <파일경로>`로 표시한 뒤 `git merge --continue`를 실행합니다. 병합을 취소하려면 `git merge --abort`를 사용합니다.

```powershell
git fetch origin
git merge origin/dev
git push
```

PR이 병합되면 GitHub에서 원격 기능 브랜치를 삭제할 수 있습니다. 로컬 브랜치를 정리하려면 `dev`로 이동해 최신 상태를 받은 뒤 `git branch -d feature/login`을 실행합니다. Squash 또는 rebase로 병합했다면 `-d`가 거절될 수 있습니다. GitHub에서 PR 병합과 작업 반영을 확인한 뒤 필요하면 `git branch -D feature/login`을 실행합니다.

## 4. dev 통합 테스트 후 main에 반영하기

1. 최신 `dev`를 받아 [테스트 가이드](TESTING.md)에 따라 Streamlit 통합 테스트를 진행합니다. 로그인, AI 메뉴 추천, 지도, 리뷰, 마이페이지를 함께 확인합니다.
2. 관리자가 **base** `main`, **compare** `dev`로 PR을 생성하고 테스트 결과를 확인한 뒤 병합합니다.
3. 최종 배포와 시연은 `main` 기준으로 진행합니다.
