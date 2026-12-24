# 3단계: Python GUI 앱 (PySide6)

API 키 없이 프롬프트만 만들어 주는 데스크톱 앱입니다. 만든 프롬프트를 복사해서 Claude와 Veo에 붙여넣으세요.

![프롬프트 만들기](images/desktop-prompt.png)
![Veo 컷 도우미](images/desktop-veo.png)

## 실행
Windows: `desktop\run_windows.bat`을 더블클릭하세요. 처음 한 번은 PySide6를 설치하느라 1~2분 걸립니다. (Python 3.10 이상 필요)

직접 실행:
```
pip install -r requirements.txt
python desktop/app.py
```

실행 파일(.exe)로 만들기: `desktop\build_windows.bat` → `dist\WebdramaMetaPrompt\WebdramaMetaPrompt.exe`

## 화면 구성
- **왼쪽 작품 조건**: 장르, 타깃, 톤, 화면비, 회차, 트로프, 비트는 방식, 낯선 직업·공간, 내 아이디어, Veo 대사 언어. `templates/manifest.json`에서 자동으로 만들어집니다.
- **이야기 뽑기**: 낯선 직업, 트로프, 비트는 방식, 장르를 무작위로 섞습니다. 나머지 조건은 그대로 두고, [이전으로]를 누르면 직전 조합으로 돌아갑니다.
- **프롬프트 만들기 탭**: 단계를 고르고, 이전 단계에서 Claude가 준 답을 붙여넣으면 완성된 프롬프트가 바로 바뀝니다. [프롬프트 복사] 후 Claude에 붙여넣고, [다음 단계 →]로 넘어가세요. 비어 있는 필수 입력은 아래쪽에 표시됩니다.
- **Veo 컷 도우미 탭**: 2단계(훅 비교), 6단계(본편), 7단계(예고 쇼츠)에서 Claude가 준 컷 목록 전체를 붙여넣고 [컷 나누기]를 누르면 컷별로 나뉩니다. [복사하고 다음 컷으로]를 누르며 Veo에 하나씩 넣으면 완료한 컷에 체크가 됩니다. `EDIT:` 편집 메모는 복사 내용에서 빠집니다. 완료 표시는 작업 파일에 저장됩니다. 원문을 고친 뒤에는 [컷 나누기]를 다시 눌러야 복사할 수 있고, 컷 번호가 중복되거나 건너뛰면 경고가 나옵니다.
- **자동 저장**: 작업은 `~/.webdrama_meta_prompt/autosave.json`에 자동 저장됩니다. 이 파일을 읽지 못하면 `autosave.broken-날짜-시각.json`으로 따로 보관하고 알려 줍니다.

## 저장
- 작업 중인 내용은 자동으로 `~/.webdrama_meta_prompt/autosave.json`에 저장되고, 다음 실행 때 이어서 열립니다.
- 파일 메뉴에서 작품별로 `.json` 작업 파일을 저장하고 열 수 있습니다.

## 코드 구조
- `desktop/app.py`: 화면
- `desktop/core.py`: 작업 저장/불러오기, Veo 컷 나누기 (화면과 분리되어 있어 테스트 가능)
- 프롬프트 조립은 `tools/render.py`를 그대로 씁니다.
