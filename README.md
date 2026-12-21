# webdrama-meta-prompt

10분 웹드라마를 AI로 만들기 위한 **메타 프롬프트 생성기**입니다.
API 키 없이 프롬프트만 만들어 주고, 사용자가 복사해서 Claude(대본)와 Google Veo(영상)에 붙여넣는 방식입니다.

## 계획
1. 트렌드·과거 흥행작 분석 → [docs/01-trend-analysis.md](docs/01-trend-analysis.md)
2. 마스터 프롬프트 + 단계별 프롬프트 템플릿 (기획 → 시놉시스 → 대본 → Veo 컷 프롬프트)
3. Python GUI 앱 (PySide6)
4. Android 앱 (Kotlin + Jetpack Compose), 2단계 템플릿 공유
