@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
call "%~dp0_load-runtime.cmd" || (popd & exit /b 1)
cd /d "BillNote_frontend" || (popd & exit /b 1)
if exist "D:\computerTool\Rust\cargo\bin\cargo.exe" (
  set "CARGO_HOME=D:\computerTool\Rust\cargo"
  set "RUSTUP_HOME=D:\computerTool\Rust\rustup"
)
set "PATH=%CARGO_HOME%\bin;%APPDATA%\npm;D:\computerTool\nodeJs;D:\computerTool\ffmpeg-7.1.1\bin;%PATH%"
set "CARGO_PROFILE_DEV_DEBUG=0"
set "PYTHONUTF8=1"
set "BACKEND_PORT=8484"
set "VITE_API_BASE_URL=/api"
if "%BILINOTE_CHECK_ONLY%"=="1" (
  if not exist "src-tauri\tauri.dev.json" (popd & exit /b 1)
  if not exist "%BILINOTE_VENV%\Scripts\python.exe" (popd & exit /b 1)
  if not exist "..\run_source.py" (popd & exit /b 1)
  call pnpm.cmd run desktop:dev --help
) else (
  call pnpm.cmd run desktop:dev
)
set "RESULT=%ERRORLEVEL%"
popd
if not "%RESULT%"=="0" if not "%BILINOTE_CHECK_ONLY%"=="1" pause
exit /b %RESULT%
