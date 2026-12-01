@echo off
setlocal
cd /d "%~dp0.."
if not exist build mkdir build
if not exist evidence mkdir evidence
if not defined QNX_HOST (
 echo Initialize qnxsdp-env.bat first.
 exit /b 1
)
qcc -V > evidence\qcc-variants-v02.txt 2>&1
if exist build\sentinel-qnx-v02 del /q build\sentinel-qnx-v02
qcc -Vgcc_ntox86_64 -O2 -std=c11 -Wall -Wextra -Werror src\sentinel.c -o build\sentinel-qnx-v02 > evidence\qnx-build-v02.txt 2>&1
set "RC=%ERRORLEVEL%"
>> evidence\qnx-build-v02.txt echo Compiler exit code: %RC%
type evidence\qnx-build-v02.txt
if not "%RC%"=="0" exit /b %RC%
if not exist build\sentinel-qnx-v02 exit /b 2
echo Built build\sentinel-qnx-v02 successfully.
exit /b 0
