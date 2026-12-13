@echo off
set "BILINOTE_VENV="
for /f "delims=" %%V in ('powershell.exe -NoProfile -Command "$v=(Get-Content -LiteralPath runtime-paths.json -Encoding UTF8 -Raw | ConvertFrom-Json).venv; if ($v) { (Resolve-Path -LiteralPath $v -ErrorAction Stop).Path }"') do set "BILINOTE_VENV=%%V"
if not defined BILINOTE_VENV exit /b 1
if not exist "%BILINOTE_VENV%\Scripts\python.exe" exit /b 1
set "PATH=%BILINOTE_VENV%\Lib\site-packages\torch\lib;%PATH%"
exit /b 0
