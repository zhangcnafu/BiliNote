@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
call "%~dp0_load-runtime.cmd" || (popd & exit /b 1)
set "PYTHONUTF8=1"
set "PATH=D:\computerTool\ffmpeg-7.1.1\bin;%PATH%"
if "%BILINOTE_CHECK_ONLY%"=="1" (
  if not exist "BillNote_frontend\dist\index.html" (popd & exit /b 1)
  "%BILINOTE_VENV%\Scripts\python.exe" -B -c "import run_source,sys; print(sys.executable, run_source.url)"
) else (
  "%BILINOTE_VENV%\Scripts\python.exe" -B -u run_source.py %*
)
set "RESULT=%ERRORLEVEL%"
popd
if not "%RESULT%"=="0" if not "%BILINOTE_CHECK_ONLY%"=="1" pause
exit /b %RESULT%
