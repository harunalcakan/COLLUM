@echo off
setlocal
cd /d "%~dp0"
if not defined CARBON_VENV set "CARBON_VENV=%LOCALAPPDATA%\COLLUM\venv"
if not exist "%CARBON_VENV%\Scripts\python.exe" if exist ".venv-win\Scripts\python.exe" set "CARBON_VENV=%CD%\.venv-win"
if not exist "%CARBON_VENV%\Scripts\python.exe" (
 echo Run Setup_Windows.bat once, then Start_Windows.bat.
 pause
 exit /b 1
)
"%CARBON_VENV%\Scripts\python.exe" studio.py
if errorlevel 1 pause
