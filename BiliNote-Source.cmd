@echo off
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PATH=D:\computerTool\ffmpeg-7.1.1\bin;D:\computerTool\BiliNote\gpu-env\Lib\site-packages\torch\lib;%PATH%"
".venv\Scripts\python.exe" -B -u run_source.py %*
if errorlevel 1 pause
