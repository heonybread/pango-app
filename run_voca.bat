@echo off
chcp 65001 > nul
echo [System] Starting VocaMaster...
.\.venv\Scripts\python.exe launch.py
pause
