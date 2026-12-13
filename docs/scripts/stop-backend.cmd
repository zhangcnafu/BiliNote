@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
call "%~dp0_load-runtime.cmd" || (popd & exit /b 1)
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $conn=Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort 8484 -ErrorAction SilentlyContinue; if (!$conn){Write-Host 'BiliNote is not running.'; exit 0}; $p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$conn.OwningProcess); $parent=Get-CimInstance Win32_Process -Filter ('ProcessId='+$p.ParentProcessId); $exe=(Resolve-Path -LiteralPath (Join-Path $env:BILINOTE_VENV 'Scripts\python.exe')).Path; if ($p.CommandLine -notmatch '\srun_source\.py(\s|$)' -or ($p.ExecutablePath -ne $exe -and $parent.ExecutablePath -ne $exe)){throw 'Unrecognized service on 8484. Nothing stopped.'}; if ($env:BILINOTE_CHECK_ONLY -eq '1'){Write-Host 'Verified BiliNote' $p.ProcessId;exit 0}; if ((Read-Host 'Finish all note tasks first. Stop BiliNote on 8484? [y/N]') -eq 'y'){Stop-Process -Id $p.ProcessId -ErrorAction Stop}"
set "RESULT=%ERRORLEVEL%"
popd
if not "%RESULT%"=="0" if not "%BILINOTE_CHECK_ONLY%"=="1" pause
exit /b %RESULT%
