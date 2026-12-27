@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv
  if errorlevel 1 goto failed
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe fetch_models.py
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8000 after startup. Keep this window open.
.venv\Scripts\python.exe -m uvicorn app.main:app --no-access-log
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check that Python 3.12 and the Windows Python launcher are installed and read the error above.
pause
exit /b 1
