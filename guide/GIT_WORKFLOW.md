# MEALMATE 개발 브랜치 사용법

Windows PowerShell 기준입니다. 처음 한 명이 `dev`를 만들고, 이후 팀원은 같은 원격 브랜치를 사용합니다. 아래 명령은 단계별로 실행하세요.

## 1. 처음 클론할 때

원하는 상위 폴더에서 실행합니다. 이미 클론했다면 기존 저장소로 이동해 `git status`부터 확인하세요.

```powershell
git clone --branch main https://github.com/juno-log/MEALMATE.git
Set-Location MEALMATE
git status
git fetch origin --prune
git branch -r
```

**기준 버전 확인**  클론하면 GitHub에 올라온 커밋만 내려받습니다. 로컬에만 있는 수정은 포함되지 않습니다. 팀이 사용할 버전의 `backend/`와 `frontend/`가 원격 `main`에 반영됐는지 먼저 확인하세요.

```powershell
git log -1 --oneline origin/main
git ls-tree --name-only origin/main -- backend frontend
```

## 2. dev로 전환하기

아래 세 가지 중 현재 상태에 맞는 **한 가지만** 실행합니다. 작업 중인 변경 사항이 있다면 먼저 별도로 보관하세요.

**A. 원격에 dev가 아직 없을 때** — 담당자 한 명만 팀에서 정한 기준 커밋을 확인하고 최초 등록합니다.

```powershell
git switch --no-track -c dev origin/main
git push -u origin dev
```

`--no-track`은 새 로컬 `dev`가 `origin/main`을 추적하지 않도록 합니다. 첫 푸시 이후에는 `origin/dev`를 추적합니다.

**B. 원격에만 dev가 있을 때**

```powershell
git switch --track origin/dev
```

**C. 로컬과 원격에 모두 dev가 있을 때**

```powershell
git switch dev
git pull --ff-only origin dev
```

## 3. 개발하고 올리기

`git branch --show-current` 결과가 **dev**인지 확인합니다. [빠른 시작](../QUICKSTART.md)에 따라 실행하고 수정 후 [테스트](TESTING.md)를 진행합니다.

```powershell
git branch --show-current
git status --short
git diff
# 예시 경로를 실제 수정한 파일 경로로 바꾸세요.
git add -- frontend/views/meals.py
git diff --cached
git commit -m "메뉴 추천 화면 수정"
git pull --rebase origin dev
git push origin dev
git status -sb
```

- 커밋 전 `.env`, API 키, 가상환경 파일이 포함되지 않았는지 확인합니다.
- 충돌이 발생하면 수정한 파일을 `git add -- 파일경로`로 표시한 후 `git rebase --continue`를 실행합니다. 취소하려면 `git rebase --abort`를 사용합니다.
- 푸시가 거절되면 원격 변경과 권한을 확인합니다. 강제 푸시는 피하고 `main` 반영은 팀의 검토 절차를 따릅니다.
