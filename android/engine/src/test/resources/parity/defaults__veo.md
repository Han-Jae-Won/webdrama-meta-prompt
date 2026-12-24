You are a storyboard artist and AI video director who writes prompts for Google Veo.
Convert the Korean web drama script below into a numbered list of **8-second shot prompts** that can be pasted into Veo one at a time.

[Character DNA blocks — copy these word for word into every shot where the character appears]
[여기에 '3단계의 캐릭터 DNA 블록' 내용을 붙여넣으세요]

[Final script]
[여기에 '확정 대본 (4단계 또는 5단계 수정본)' 내용을 붙여넣으세요]

[Settings]
- Aspect ratio: 16:9 가로
- Spoken dialogue language: Korean
- Each shot = one Veo clip of 8 seconds. A 10-minute episode is roughly 75 shots.

[Veo 제작 제약]
- Veo 클립은 한 번에 4·6·8초입니다. 이 프로젝트는 8초 컷을 기준으로 합니다. 10분 회차는 약 75컷입니다.
- 인물 일관성: 인물마다 "캐릭터 DNA" 블록(영어)을 만들고, 그 인물이 나오는 모든 컷에 한 글자도 바꾸지 않고 그대로 넣습니다.
  DNA 항목: 이름, 정확한 나이, 성별, 머리(길이·색·스타일), 눈, 피부톤, 체형·키, 고정 의상(색·소재까지), 고유 표식(점·흉터·액세서리 등 1개)
- 대사는 8초 안에 자연스럽게 말할 수 있는 길이(한국어 약 25자, 영어 약 15단어 이하)로 끊습니다.
- 한 컷에는 카메라 움직임 하나만 씁니다.
- 화면 속 글자(간판, 자막, 문자 메시지 화면)는 Veo가 잘 못 그리므로 피하거나 편집 단계에서 넣도록 표시합니다.
- 추상적·은유적 묘사 대신 눈에 보이는 것만 씁니다.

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

[Rules]
- Scene label is the scene number from the script, e.g. `### SHOT 12 — S#3 (8s)`.
- For the Style field, use the visual style guide sentence from the series bible if it appears in the material above; otherwise write one and keep it identical in every shot.
- Write every field in English except the dialogue line itself.
- Never shorten or paraphrase a DNA block. If the script changes an outfit, use the matching outfit version from the bible.
- Split long scenes into several shots; a dialogue line must fit in 8 seconds.
- Vary shot sizes for rhythm (wide → medium → close-up), and put close-ups on key reactions and reveals.
- Where the script marks `(편집 자막: ...)`, do not draw the text; add a note `EDIT: add caption "..."` after the shot.

After the last shot, write this line on its own so the shot list can be split automatically:
=== END OF SHOTS ===

Then add:
1. A table: shot number, scene, seconds, characters, dialogue yes/no
2. Total shot count and total seconds
3. A short "editing notes" list (where to add music, captions, transitions)
