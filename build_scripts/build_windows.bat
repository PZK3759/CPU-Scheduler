@echo off
setlocal enabledelayedexpansion

REM Resolve project root regardless of where the script is invoked from
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
cd /d "%PROJECT_ROOT%"

REM Prefer project .venv Python if present and no venv is currently active
if not defined VIRTUAL_ENV (
    if exist "%PROJECT_ROOT%\.venv\Scripts\python.exe" (
        set "PYTHON_BIN=%PROJECT_ROOT%\.venv\Scripts\python.exe"
    ) else (
        set "PYTHON_BIN=python"
    )
) else (
    set "PYTHON_BIN=python"
)

echo ==^> Using Python:
"%PYTHON_BIN%" --version
if errorlevel 1 exit /b 1

"%PYTHON_BIN%" -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo ==^> PyInstaller not found. Installing pyinstaller...
    "%PYTHON_BIN%" -m pip install pyinstaller
    if errorlevel 1 exit /b 1
)

echo ==^> Building Windows executable with PyInstaller...
"%PYTHON_BIN%" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --onefile ^
    --name "CPU-Scheduler-Simulator" ^
    --paths "." ^
    --add-data "src\styles\theme.qss;src\styles" ^
    --workpath "build\windows" ^
    --specpath "build\windows" ^
    --distpath "dist\windows" ^
    src\main.py

if errorlevel 1 exit /b 1

echo ==^> Build complete: %PROJECT_ROOT%\dist\windows\CPU-Scheduler-Simulator.exe
endlocal
