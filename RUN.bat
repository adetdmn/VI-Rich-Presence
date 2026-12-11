@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Creating local Python environment...
    py -3 -m venv "%~dp0.venv"
    if errorlevel 1 goto python_error
)

"%PYTHON%" -m pip --version >nul 2>&1
if errorlevel 1 (
    echo Repairing the local pip installation...
    "%PYTHON%" -m ensurepip --upgrade
    if errorlevel 1 goto pip_error
)

"%PYTHON%" -c "import PySide6, psutil, pypresence" >nul 2>&1
if errorlevel 1 (
    echo Installing app dependencies...
    "%PYTHON%" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 goto install_error
)

"%PYTHON%" "%~dp0src\main.py"
if errorlevel 1 pause
exit /b

:python_error
echo Could not create the virtual environment. Install Python 3 and try again.
pause
exit /b 1

:install_error
echo Dependency installation failed. Check your internet connection and try again.
pause
exit /b 1

:pip_error
echo Could not repair pip in the local Python environment.
echo Delete the CodigoSource\.venv folder and run RUN.bat again.
pause
exit /b 1
