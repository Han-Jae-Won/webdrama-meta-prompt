# 2단계: 프롬프트 체계

## 쓰는 법
- **빠르게**: `templates/master.md`를 렌더링해 Claude에 붙여넣으면 0~5단계를 대화로 진행합니다.
- **꼼꼼하게**: 단계별 프롬프트를 하나씩 붙여넣고, Claude의 답을 다음 단계 입력칸에 붙여넣습니다.

| 단계 | 파일 | 넣는 곳 | 이전 단계에서 가져올 것 |
|---|---|---|---|
| 0. 트렌드 조사 | steps/00_trend_research.md | Claude (웹 검색 켜기) | 없음 |
| 1. 기획안 3개 | steps/01_concept.md | Claude | 트렌드 리포트 (선택) |
| 2. 훅 먼저 찍기 | steps/02_hook_test.md | Claude → 12컷을 Veo에 컷별로 | 기획안 3개 전체 |
| 3. 시리즈 바이블 | steps/03_series_bible.md | Claude | 고른 기획안, 이긴 훅(선택) |
| 4. 회차 대본 | steps/04_episode_script.md | Claude | 시리즈 바이블, 이전 회차 요약(선택), 다음 화 수정 지시서(선택) |
| 5. 검토·수정 | steps/05_review.md | Claude | 회차 대본 |
| 6. Veo 컷 | steps/06_veo_shots.md | Claude → 결과를 Veo에 컷별로 | 캐릭터 DNA, 확정 대본 |
| 7. 유튜브 공개 | steps/07_youtube_publish.md | Claude → 썸네일은 이미지 생성 AI, 쇼츠 컷은 Veo | 확정 대본, 캐릭터 DNA |
| 8. 다음 화 개선 | steps/08_next_episode.md | Claude | 확정 대본, 이탈 지점, 댓글(선택), 바이블(선택) |

8단계가 끝나면 '이번에 만들 회차'를 1 올리고, 받은 수정 지시서와 요약을 4단계에 붙여넣어 다음 화를 만듭니다.

## 파일 구조 (Python 앱과 Android 앱이 공유)
```
templates/
  manifest.json   변수(장르, 타깃, 톤 등), 옵션별 프롬프트 문구, 단계 목록과 입력칸 정의
  master.md       올인원 프롬프트
  steps/          단계별 프롬프트 9개
  partials/       공통 규칙 (재미 구조, 독창성, 뻔한 답 금지, Veo 제약, Veo 컷 형식) — 여러 단계에서 include
tools/render.py   렌더링 규칙의 기준 구현 (앱들이 이 동작을 그대로 따름)
examples/defaults 기본값으로 렌더링한 결과물
```

## 자리표시자 규칙
- `{{변수}}`: select는 고른 옵션의 `prompt` 문구, number는 숫자, text는 값(비면 `empty_prompt`)
- `{{input:아이디}}`: 이전 단계 결과. 비어 있으면 선택 입력은 `empty_prompt`, 필수 입력은 "[여기에 … 붙여넣으세요]" 안내 문구
- `{{include:경로}}`: `templates/` 기준 파일 내용 삽입

새 장르나 트로프를 추가하려면 `manifest.json`의 옵션만 고치면 두 앱에 모두 반영됩니다.

## 이야기 뽑기
- `manifest.json`의 `draw`에 적힌 변수(낯선 직업, 트로프, 비트는 방식, 장르)를 무작위로 고릅니다.
- 옵션에 `"draw": false`가 있으면 뽑기에 나오지 않습니다(자동 추천 등). 같은 값이 두 번 나오는 조합(복수극 + 복수)도 나오지 않습니다.
- 구현: `desktop/core.py`의 `draw_story`, Android `Story.kt`

입력칸의 안내 문구는 `inputs`의 `hint`로 바꿀 수 있습니다.

## 1단계 분석에서 가져온 설계 결정
- 기획 단계는 트로프 1개 + 비트는 방식 1개 이상을 강제하고, 3개 안을 냉정하게 채점
- 대본은 10분 타임라인(훅 30초, 반전 2회, 클리프행어)과 씬별 초 단위 길이를 강제
- Veo는 8초 컷, 영어 프롬프트 + 지정 언어 대사, 캐릭터 DNA 원문 반복, 카메라 움직임 1개, 화면 속 글자 금지
- 기획 전에 가장 먼저 떠오르는 뻔한 설정 10개를 적고 모두 금지 (사용자가 직접 고른 조건은 예외)
- 75컷을 만들기 전에 기획안 3개의 첫 30초만 4컷씩 만들어 비교
- 시청자의 92.3%가 유튜브 같은 범용 플랫폼에서 보므로 제목·썸네일·예고 쇼츠 단계를 둠
- 이탈 지점과 댓글을 다음 화 대본에 되돌려 넣되, 데이터와 추측을 구분하게 함
- 대본 검토 단계(스크립트 닥터)를 영상 작업 전에 따로 둠

## 확인할 점
- 유튜브 제목은 100자까지이고, 실제처럼 보이는 AI 영상은 업로드할 때 공개 표시가 필요합니다 (2026-12 확인: [업로드 도움말](https://support.google.com/youtube/answer/57407?hl=en-GB), [AI 콘텐츠 공개](https://support.google.com/youtube/answer/14328491?hl=en), [썸네일](https://support.google.com/youtube/answer/72431?hl=en)).
- Veo가 한국어 대사를 얼마나 자연스럽게 말하는지는 직접 써 보고 확인이 필요합니다. 어색하면 대사 언어를 영어로 바꾸고 한국어는 자막으로 넣는 방식을 쓰세요.
