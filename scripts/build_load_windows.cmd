@echo off
setlocal
cd /d "%~dp0.."
if not defined QNX_HOST (
 echo Initialize qnxsdp-env.bat first.
 exit /b 1
)
if not exist build mkdir build
if not exist evidence mkdir evidence
qcc -V > evidence\qcc-variants-v04.txt 2>&1
if exist build\sentinel-load-qnx del /q build\sentinel-load-qnx
qcc -Vgcc_ntox86_64 -O2 -std=c11 -Wall -Wextra -Werror src\load.c -o build\sentinel-load-qnx > evidence\qnx-build-v04.txt 2>&1
set "RC=%ERRORLEVEL%"
>> evidence\qnx-build-v04.txt echo Compiler exit code: %RC%
type evidence\qnx-build-v04.txt
if not "%RC%"=="0" exit /b %RC%
if not exist build\sentinel-load-qnx exit /b 2
echo Built build\sentinel-load-qnx successfully.
exit /b 0
