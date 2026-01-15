@echo off
set "PATH=%CD%\.venv;%CD%\.venv\Scripts;%PATH%"
echo Starting Local Server...
start "" "http://127.0.0.1:8000"
.venv\Scripts\python.exe manage.py runserver 8000 --noreload
pause