@echo off
cd /d "%~dp0"
if exist venv\Scripts\python.exe ( venv\Scripts\python.exe tools\set_ai_key.py ) else ( python tools\set_ai_key.py )
pause
