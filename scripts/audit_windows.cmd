@echo off
setlocal
cd /d "%~dp0.."
if not exist evidence\qnx-run-v02\balanced.jsonl (
 echo Copy the complete qnx-run-v02 directory into evidence first.
 exit /b 2
)
where py >nul 2>&1
if errorlevel 1 goto python_cmd
py -3 scripts\audit_native.py
exit /b %ERRORLEVEL%
:python_cmd
python scripts\audit_native.py
exit /b %ERRORLEVEL%
