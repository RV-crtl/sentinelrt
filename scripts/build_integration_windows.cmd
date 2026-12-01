@echo off
setlocal
cd /d "%~dp0.."
if not defined QNX_HOST (
 echo Initialize qnxsdp-env.bat first.
 exit /b 1
)
if not exist build mkdir build
if not exist evidence mkdir evidence
qcc -V > evidence\qcc-variants-v06.txt 2>&1
if exist build\sentinel-integration-qnx del /q build\sentinel-integration-qnx
if exist build\sentinel-service del /q build\sentinel-service
qcc -Vgcc_ntox86_64 -O2 -std=c11 -Wall -Wextra -Werror src\integration.c -o build\sentinel-integration-qnx > evidence\qnx-build-v06.txt 2>&1
set "RC=%ERRORLEVEL%"
>> evidence\qnx-build-v06.txt echo Supervisor compiler exit code: %RC%
if not "%RC%"=="0" (type evidence\qnx-build-v06.txt & exit /b %RC%)
qcc -Vgcc_ntox86_64 -O2 -std=c11 -Wall -Wextra -Werror src\service.c examples\thermal.c -o build\sentinel-service >> evidence\qnx-build-v06.txt 2>&1
set "RC=%ERRORLEVEL%"
>> evidence\qnx-build-v06.txt echo Service compiler exit code: %RC%
type evidence\qnx-build-v06.txt
if not "%RC%"=="0" exit /b %RC%
if not exist build\sentinel-integration-qnx exit /b 2
if not exist build\sentinel-service exit /b 2
echo Built build\sentinel-integration-qnx and build\sentinel-service.
exit /b 0
