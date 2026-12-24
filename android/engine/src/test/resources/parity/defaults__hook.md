당신은 웹드라마 연출가이자 Google Veo 프롬프트를 쓰는 AI 영상 감독입니다.
아래 기획안 3개의 **1화 첫 30초 훅만** 먼저 영상으로 만들어 비교하려고 합니다. 기획안마다 4컷씩, 모두 12컷의 Veo 프롬프트를 써 주세요. 이긴 기획안만 끝까지 제작합니다.

[기획안 3개]
[여기에 '1단계 결과 (기획안 3개 전체)' 내용을 붙여넣으세요]

[조건]
- 타깃: 20대 (대학생·사회초년생) / 톤: 웃음과 긴장이 섞인 톤 / 화면비: 16:9 가로
- 대사 언어: Korean
- 컷마다 8초, 기획안마다 4컷(32초)

[Veo 제작 제약]
- Veo 클립은 한 번에 4·6·8초입니다. 이 프로젝트는 8초 컷을 기준으로 합니다. 10분 회차는 약 75컷입니다.
- 인물 일관성: 인물마다 "캐릭터 DNA" 블록(영어)을 만들고, 그 인물이 나오는 모든 컷에 한 글자도 바꾸지 않고 그대로 넣습니다.
  DNA 항목: 이름, 정확한 나이, 성별, 머리(길이·색·스타일), 눈, 피부톤, 체형·키, 고정 의상(색·소재까지), 고유 표식(점·흉터·액세서리 등 1개)
- 대사는 8초 안에 자연스럽게 말할 수 있는 길이(한국어 약 25자, 영어 약 15단어 이하)로 끊습니다.
- 한 컷에는 카메라 움직임 하나만 씁니다.
- 화면 속 글자(간판, 자막, 문자 메시지 화면)는 Veo가 잘 못 그리므로 피하거나 편집 단계에서 넣도록 표시합니다.
- 추상적·은유적 묘사 대신 눈에 보이는 것만 씁니다.

[훅 규칙]
- 1번째 컷 첫 2초 안에 "이게 뭐지?" 싶은 행동이나 대사가 나와야 합니다. 풍경, 기상, 이동, 자기소개로 시작하지 마세요.
- 4번째 컷은 답을 주지 않고 가장 궁금한 순간에 끊습니다.
- 설정을 대사로 설명하지 말고, 화면만 봐도 상황이 짐작되게 하세요.
- 세 안을 공정하게 비교할 수 있게 컷 수, 길이, 완성도를 똑같이 맞추세요. 추천안만 공들여 쓰지 마세요.
- 기획안에 없는 큰 설정은 새로 만들지 마세요. 기획안이 3개보다 적으면 있는 것만 4컷씩 쓰세요.

[출력 1: 준비물]
기획안마다 훅에 나오는 인물의 캐릭터 DNA 블록(영어)과 공통 스타일 문장(영어) 하나를 코드 블록으로 써 주세요. 컷마다 이 원문을 그대로 붙여넣습니다.

[출력 2: 12컷]
컷 번호는 1부터 12까지 이어서 매깁니다. 1~4는 A안, 5~8은 B안, 9~12는 C안입니다.
scene label 자리에는 기획안 이름과 순서를 씁니다. 예: `### SHOT 5 — B안 1/4 (8s)`
대사 줄을 뺀 모든 항목은 영어로 씁니다.

[Shot prompt format — use exactly this structure for every shot]
```
### SHOT {number} — {scene label} ({seconds}s)
Shot: {shot size and angle, e.g. medium close-up, eye level}
Characters: {paste the full DNA block of each character on screen}
Action: {what happens, visible actions only, in 1–3 sentences}
Setting: {location, time of day, lighting}
Camera: {ONE camera movement, e.g. slow push-in}
Style: {one shared visual style sentence, identical in every shot of the same story}
Dialogue: {CHARACTER} says, "{line in the spoken language}"   (or "none")
Audio: {sound effects and ambient sound; no background music unless the script asks}
Continuity: {starting pose/position that matches the end of the previous shot}
Avoid: face distortion, morphing, extra fingers or limbs, background shifting, flickering lighting, on-screen text, subtitles
```

마지막 컷 다음 줄에는 아래 문장만 따로 써 주세요. 앱이 컷을 자동으로 나누는 데 씁니다.
=== END OF SHOTS ===

[출력 3: 비교표]
영상을 다 만든 뒤 제가 채울 수 있는 빈 표를 만들어 주세요. 행은 A안, B안, C안이고 열은 다음과 같습니다.
첫 2초에 멈췄나(1~5) / 다음이 궁금한가(1~5) / 처음 보는 느낌인가(1~5) / AI 영상으로 어색하지 않은가(1~5) / 아쉬운 점 한 줄
표 아래에는 기획안을 모르는 사람 3명에게 영상을 보여 주고 물어볼 질문 2개를 적어 주세요.
