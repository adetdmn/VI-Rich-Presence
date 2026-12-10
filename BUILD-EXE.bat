@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%~dp0.venv\Scripts\python.exe"
set "APPNAME=GTA-VI-Vodka-Rich-Presence"
set "OUTDIR=%~dp0dist"

if not exist "%PYTHON%" (
    echo Creating local Python environment...
    py -3 -m venv "%~dp0.venv"
    if errorlevel 1 goto python_error
)

"%PYTHON%" -c "import PySide6, psutil, pypresence" >nul 2>&1
if errorlevel 1 (
    echo Installing app dependencies...
    "%PYTHON%" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 goto install_error
)

"%PYTHON%" -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    "%PYTHON%" -m pip install pyinstaller
    if errorlevel 1 goto install_error
)

if not exist "%OUTDIR%" mkdir "%OUTDIR%"

echo Building the single-file app...
"%PYTHON%" -m PyInstaller --noconfirm --clean --onefile --windowed --name "%APPNAME%" --icon "%~dp0assets\powersquad.ico" --distpath "%OUTDIR%" --workpath "%~dp0build\pyinstaller" --specpath "%~dp0build" --add-data "%~dp0assets;assets" --add-data "%~dp0config.example.json;." "%~dp0src\main.py"
if errorlevel 1 goto build_error

echo.
echo Build complete:
echo %OUTDIR%\%APPNAME%.exe
echo Settings are stored in %%LOCALAPPDATA%%\Scripts.d1m0nr\GTA-VI-Rich-Presence\config.json.
pause
exit /b 0

:python_error
echo Could not create the virtual environment. Install Python 3 and try again.
pause
exit /b 1

:install_error
echo Dependency installation failed. Check your internet connection and try again.
pause
exit /b 1

:build_error
echo Build failed. Close the app if it is running and try again.
pause
exit /b 1
