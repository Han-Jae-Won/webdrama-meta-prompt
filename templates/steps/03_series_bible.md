당신은 10분 웹드라마의 메인 작가입니다. 아래 기획안으로 **시리즈 바이블**을 만들어 주세요.

[기획안]
{{input:chosen_concept}}

[훅 테스트 결과]
{{input:hook_result}}

[조건]
- 총 {{episodes}}화, 회당 약 10분, 화면비 {{aspect}}
- 타깃: {{target}} / 톤: {{tone}}
- 영상은 Google Veo(8초 클립)로 만들므로, 인물과 장소의 외형을 일관되게 고정해야 합니다.

{{include:partials/fun_structure.md}}

[출력 항목]
1. **작품 개요**: 가제, 로그라인, 주제(이 이야기가 결국 말하려는 것) 한 줄, 시청자가 얻을 감정
2. **인물 설정** (인물마다)
   - 이름, 나이, 직업, 성격 키워드 3개
   - 겉으로 원하는 것 / 속으로 필요한 것 / 숨긴 비밀
   - 말투 특징과 대표 대사 1개
   - 다른 인물과의 관계
3. **캐릭터 DNA 블록** (영어, Veo용, 인물마다 한 단락)
   형식 예시: `[MINJI] Korean woman, 27 years old, shoulder-length straight black hair with blunt bangs, dark brown eyes, fair skin, slim build, 165cm, wearing a cream knit cardigan over a white t-shirt and light blue jeans, small silver hoop earrings, a tiny mole under her left eye.`
   이름, 정확한 나이, 머리, 눈, 피부, 체형, 고정 의상(색·소재), 고유 표식 1개를 반드시 넣어 주세요. 회차마다 의상이 바뀌면 의상 버전을 따로 적어 주세요.
4. **장소 DNA 블록** (영어, 주요 장소마다 한 문장: 공간, 조명, 시간대, 색감)
5. **회차 구성표**: 1~{{episodes}}화 각각 제목, 한 줄 요약, 핵심 반전, 엔딩 클리프행어
6. **복선 지도**: 어떤 복선을 몇 화에 심고 몇 화에 회수하는지 표
7. **비주얼 스타일 가이드** (영어 한 단락): 촬영 스타일, 색감, 조명, 렌즈 느낌. 모든 Veo 컷에 공통으로 붙일 문장입니다.
8. **1화 확정 훅**: 훅 테스트 결과가 있으면 이긴 훅을 1화 첫 30초로 그대로 살려 장면과 대사를 적고, 메모에 적힌 아쉬운 점만 고칩니다. 테스트에 쓴 캐릭터 DNA와 스타일 문장도 3번과 7번에 그대로 이어 씁니다. 결과가 없으면 기획안의 훅 장면을 다듬어 적습니다.

3번과 4번, 7번은 나중에 그대로 복사해서 쓰므로 코드 블록으로 감싸 주세요.
