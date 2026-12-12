@echo off
chcp 65001 >nul
cd /d "%~dp0.."
python 新闻雷达\抓新闻.py
echo.
echo 按任意键打开结果...
pause >nul
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set TODAY=%%d
start "" "每日新闻\%TODAY%\候选.md"
