@echo off
setlocal
cd /d "%~dp0"
title VoxEval AI Research
if not exist ".venv\Scripts\python.exe" (
 echo Set up the Python environment as described in README.md first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -B launch_research.py %*
if errorlevel 1 pause
