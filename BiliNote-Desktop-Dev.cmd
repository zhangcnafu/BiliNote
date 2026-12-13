@echo off
setlocal
cd /d "%~dp0BillNote_frontend"
if exist "D:\computerTool\Rust\cargo\bin\cargo.exe" (
  set "CARGO_HOME=D:\computerTool\Rust\cargo"
  set "RUSTUP_HOME=D:\computerTool\Rust\rustup"
)
set "PATH=%CARGO_HOME%\bin;%APPDATA%\npm;D:\computerTool\nodeJs;D:\computerTool\ffmpeg-7.1.1\bin;D:\computerTool\BiliNote\gpu-env\Lib\site-packages\torch\lib;%PATH%"
set "CARGO_PROFILE_DEV_DEBUG=0"
set "PYTHONUTF8=1"
set "BACKEND_PORT=8484"
set "VITE_API_BASE_URL=/api"
call pnpm.cmd run desktop:dev
if errorlevel 1 pause
