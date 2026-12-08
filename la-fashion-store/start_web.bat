@echo off
cd /d "%~dp0"
python -m http.server 5173 --bind 0.0.0.0 --directory web
