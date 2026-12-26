# Ollama 로컬 모델 복구

선택 기능입니다. 로컬 모델이 없어도 서버는 시작할 수 있습니다. 외부 AI 없이 규칙만 쓰려면 `AI_ENABLED=false`를 사용합니다.

## 1. 기존 설치 확인

```powershell
Set-Location -LiteralPath 'C:\meal'
Test-Path '.\data\ollama\ollama.exe'
Test-Path '.\data\ollama\models\manifests\registry.ollama.ai\library\qwen3\4b'
```

두 결과가 True이면 3번으로 갑니다. 기존 PC는 프로젝트 안에 실행 파일과 모델을 둡니다. 새 PC용 ZIP에는 포함하지 않습니다. 전역 설치의 포트와 앱의 `11439` 포트를 구분하세요.

## 2. Windows x64에서 새로 설치

[Ollama Windows 안내](https://docs.ollama.com/windows)의 독립 실행 ZIP을 받아 `C:\meal\data\ollama`에 풉니다. `ollama.exe`와 라이브러리 폴더가 함께 있어야 합니다. 다른 PC의 개인 키나 `.ollama` 폴더를 복사하지 않습니다. 모델을 내려받을 인터넷과 디스크 여유가 필요합니다.

**PowerShell A**에서 앱이 중지된 상태로 로컬 서버를 시작합니다. 이미 11439에서 실행 중이면 중복 실행하지 않습니다.

```powershell
Set-Location -LiteralPath 'C:\meal'
$env:OLLAMA_HOST = '127.0.0.1:11439'
$env:OLLAMA_MODELS = 'C:\meal\data\ollama\models'
$env:OLLAMA_NO_CLOUD = '1'
.\data\ollama\ollama.exe serve
```

**PowerShell B**에서 앱에 지정된 모델을 설치합니다.

```powershell
Set-Location -LiteralPath 'C:\meal'
$env:OLLAMA_HOST = '127.0.0.1:11439'
.\data\ollama\ollama.exe pull qwen3:4b
.\data\ollama\ollama.exe list
```

목록에 `qwen3:4b`가 있으면 A에서 Ctrl+C로 수동 서버를 종료합니다.

## 3. 앱 실행 후 확인

- `AI_ENABLED=true`와 `AI_FALLBACK_ENABLED=true`로 설정하면 Gemini 실패 시 로컬 모델을 시도합니다. 항상 로컬 모델만 쓰려면 `AI_PROVIDER=ollama`로 설정합니다.
- [앱 실행](../QUICKSTART.md) 시 [local_model.py](../app/local_model.py)가 실행 파일과 모델 경로를 확인해 필요한 경우에만 전용 서버를 시작합니다. 앱이 직접 시작한 모델 서버는 정상 종료 시 함께 중지합니다.
- `(Invoke-RestMethod 'http://127.0.0.1:11439/api/tags').models.name`으로 모델을 확인합니다. 홈에서 로컬 전용을 선택하고 새 대화에 일반 취향을 입력해 출처 표시를 확인합니다.
- ‘로컬 전용’은 AI 공급자 선택에 적용됩니다. Supabase·Redis 및 실제 음식점 검색에는 네트워크가 필요합니다.

[Gemini](GEMINI_SETUP.md) · [문서 목록](../README.md)
