@echo off
rem 실행 파일(.exe) 만들기: dist\WebdramaMetaPrompt\WebdramaMetaPrompt.exe 가 생깁니다
cd /d "%~dp0\.."
if not exist .venv (
    py -3 -m venv .venv
)
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller
.venv\Scripts\pyinstaller --noconfirm --windowed --name WebdramaMetaPrompt ^
  --add-data "templates;templates" --add-data "tools\render.py;tools" ^
  --paths tools --paths desktop desktop\app.py
