@echo off
rem First run: create venv and install PySide6, then launch the app
cd /d "%~dp0\.."
if not exist .venv (
    py -3 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\pythonw desktop\app.py
