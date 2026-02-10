@echo off
cd /d "%~dp0\.."
set "PYTHONPATH=%CD%"
set "PATH=%CD%\python_env;%CD%\python_env\Scripts;%PATH%"

echo Starting Local Server...
timeout /t 2 /nobreak > nul
start "" "http://127.0.0.1:8000"
python_env\python.exe manage.py runserver 8000 --noreload
pause