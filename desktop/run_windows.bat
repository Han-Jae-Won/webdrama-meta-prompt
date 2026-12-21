@echo off
rem 처음 한 번: 가상환경 만들고 PySide6 설치, 이후에는 바로 실행
cd /d "%~dp0\.."
if not exist .venv (
    py -3 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\pythonw desktop\app.py
