
@echo off
setlocal
REM Run this script from [project-home-dir]\deploy

REM Define source and destination paths
set "SOURCE=%CD%\dist\market-connector-service.exe"
set "DEST=%USERPROFILE%\phoenix\DEV\net8.0-windows\services"

REM Check that the source EXE exists
if not exist "%SOURCE%" (
    echo ERROR: Source executable not found:
    echo %SOURCE%
    pause
    exit /b 1
)

REM Check that the destination folder exists
if not exist "%DEST%\" (
    echo ERROR: Destination folder not found:
    echo %DEST%
    pause
    exit /b 1
)

REM Copy the executable
echo Copying market-connector-service.exe...

copy /Y "%SOURCE%" "%DEST%\market-connector-service.exe"

REM Check copy result
if errorlevel 1 (
    echo ERROR: File copy failed.
    pause
    exit /b 1
)

echo.
echo SUCCESS: market-connector-service.exe copied successfully.
echo Destination: %DEST%

exit /b 0
