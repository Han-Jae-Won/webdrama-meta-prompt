# webdrama-meta-prompt

10분 웹드라마를 AI로 만들기 위한 **메타 프롬프트 생성기**입니다.
API 키 없이 프롬프트만 만들어 주고, 사용자가 복사해서 Claude(대본)와 Google Veo(영상)에 붙여넣는 방식입니다.

## 계획
1. 트렌드·과거 흥행작 분석 → [docs/01-trend-analysis.md](docs/01-trend-analysis.md)
2. 마스터 프롬프트 + 단계별 프롬프트 템플릿 → [docs/02-prompt-system.md](docs/02-prompt-system.md)
3. Python GUI 앱 (PySide6) → [docs/03-desktop-app.md](docs/03-desktop-app.md)
4. Android 앱 (Kotlin + Jetpack Compose) → [docs/04-android-app.md](docs/04-android-app.md)

## 바로 써 보기
Windows에서는 `desktop\run_windows.bat`을 실행하면 앱이 열립니다. 명령줄로는:
```
python tools/render.py master --set genre=thriller --set target=20s
```
결과를 복사해 Claude에 붙여넣으세요. 기본값으로 만든 예시는 [examples/defaults](examples/defaults)에 있습니다.
