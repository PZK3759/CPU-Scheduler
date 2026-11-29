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

REM Optional first argument: --onefile (default) or --onedir
set "BUNDLE_MODE=--onefile"
if not "%~1"=="" (
    if /I "%~1"=="--onefile" (
        set "BUNDLE_MODE=--onefile"
    ) else if /I "%~1"=="--onedir" (
        set "BUNDLE_MODE=--onedir"
    ) else (
        echo Usage: %~nx0 [--onefile^|--onedir]
        exit /b 1
    )
)

echo ==^> Building Windows executable (%BUNDLE_MODE%) with PyInstaller...
"%PYTHON_BIN%" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --windowed ^
    %BUNDLE_MODE% ^
    --name "CPU-Scheduler-Simulator" ^
    --paths "%PROJECT_ROOT%" ^
    --add-data "%PROJECT_ROOT%\src\styles\theme.qss;src\styles" ^
    --workpath "build\windows" ^
    --specpath "build\windows" ^
    --distpath "dist\windows" ^
    "%PROJECT_ROOT%\src\main.py"

if errorlevel 1 exit /b 1

if /I "%BUNDLE_MODE%"=="--onefile" (
    echo ==^> Build complete: %PROJECT_ROOT%\dist\windows\CPU-Scheduler-Simulator.exe
) else (
    echo ==^> Build complete: %PROJECT_ROOT%\dist\windows\CPU-Scheduler-Simulator\CPU-Scheduler-Simulator.exe
)
endlocal
