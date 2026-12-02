@echo off
cd /d "%~dp0"
echo Starting LappungBank on http://127.0.0.1:8080
python app.py %*
pause
