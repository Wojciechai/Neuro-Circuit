@echo off
cd /d "%~dp0"
chcp 65001 >nul
py -3.12 -X utf8 -B -m unittest -v
pause
