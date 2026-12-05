@echo off
setlocal
cd /d "%~dp0"
if not defined CARBON_VENV set "CARBON_VENV=%LOCALAPPDATA%\COLLUM\venv"
if not exist "%CARBON_VENV%\Scripts\python.exe" (
 py -3.12 -m venv "%CARBON_VENV%"
 if errorlevel 1 goto fail
)
"%CARBON_VENV%\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
"%CARBON_VENV%\Scripts\python.exe" -c "import numpy, scipy, matplotlib, ase, tkinter, vtk, PIL, rdkit"
if errorlevel 1 goto fail
"%CARBON_VENV%\Scripts\python.exe" ui_theme.py
if errorlevel 1 goto fail
echo Setup complete. Double-click Start_Windows.bat.
pause
exit /b 0
:fail
echo Setup failed. Install Python 3.12 x64 with Tk and the py launcher; see output above.
pause
exit /b 1
