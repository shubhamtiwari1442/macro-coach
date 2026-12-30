@echo off
setlocal
cd /d "%~dp0"

title Macro Coach

:: 1. If .venv already exists, skip system Python check completely
if exist ".venv\Scripts\python.exe" goto check_env

:: 2. Find Python 3 (python -> py -3 -> %LocalAppData%\Programs\Python\Python3*\python.exe)
call :find_python
if defined PYTHON_CMD goto setup_venv

:: 3. Python 3 not found - offer automatic install via winget if available
echo ========================================================
echo  Python 3 was not found on this computer.
echo ========================================================
echo.

where winget >nul 2>&1
if errorlevel 1 goto manual_python_msg

echo winget is available. Macro Coach can install Python 3.12 for you automatically.
echo.
choice /c YN /n /m "Install Python 3.12 now using winget? [Y/N]: "
if errorlevel 2 goto manual_python_msg

echo.
echo Installing Python 3.12 via winget...
winget install -e --id Python.Python.3.12
if errorlevel 1 (
    echo.
    echo Automatic installation failed.
    goto manual_python_msg
)

echo.
echo Checking for the newly installed Python 3...
call :find_python
if defined PYTHON_CMD goto setup_venv

echo.
echo Python 3.12 was installed, but this window could not detect it yet.
echo Please close this window and double-click launch.bat again.
echo.
pause
exit /b 1

:manual_python_msg
echo.
echo  Please download and install Python 3 manually from:
echo    https://www.python.org/downloads/
echo.
echo  IMPORTANT: During installation, check the box:
echo    [x] "Add Python to PATH"
echo.
echo  After installing, double-click launch.bat again.
echo.
pause
exit /b 1

:: 4. Create virtual environment and install requirements
:setup_venv
echo Using Python: %PYTHON_CMD%
echo Setting up Macro Coach for the first time...
echo Creating virtual environment in .venv ...
%PYTHON_CMD% -m venv .venv
if errorlevel 1 (
    echo.
    echo Failed to create virtual environment.
    pause
    exit /b 1
)

echo Installing required packages from requirements.txt ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Failed to install dependencies. Please check your internet connection and try again.
    pause
    exit /b 1
)
echo Setup complete!
echo.

:: 5. Prompt for GEMINI_API_KEY and create .env if missing
:check_env
if not exist ".env" (
    echo ========================================================
    echo  First-Time Setup: Gemini API Key - Optional
    echo ========================================================
    echo  Get a free key at: https://aistudio.google.com/apikey
    echo  Press Enter without typing anything to skip AI features.
    echo.
    set "GEMINI_KEY="
    set /p "GEMINI_KEY=Paste your GEMINI_API_KEY: "
    setlocal enabledelayedexpansion
    if "!GEMINI_KEY!"=="" (
        > ".env" echo GEMINI_API_KEY=
        echo Skipped API key. Created .env - you can add your key later.
    ) else (
        > ".env" echo GEMINI_API_KEY=!GEMINI_KEY!
        echo Saved your API key to .env!
    )
    endlocal
    echo.
)

:: 6. Activate virtual environment and launch Streamlit app
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)
echo Starting Macro Coach...
".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 (
    echo.
    echo Macro Coach stopped with an error.
    pause
    exit /b 1
)
exit /b 0

:: --------------------------------------------------------
:: Helper: find Python 3 executable
:: --------------------------------------------------------
:find_python
set "PYTHON_CMD="

python -c "import sys; raise SystemExit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python"
    exit /b 0
)

py -3 -c "import sys; raise SystemExit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
    exit /b 0
)

for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do (
    if exist "%%~D\python.exe" (
        "%%~D\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>&1
        if not errorlevel 1 set PYTHON_CMD="%%~D\python.exe"
    )
)
exit /b 0
