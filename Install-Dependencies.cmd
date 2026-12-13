@echo off
if not defined SCCM_PYTHON set "SCCM_PYTHON=python"
"%SCCM_PYTHON%" -c "import sys,struct; assert sys.version_info >= (3,11) and struct.calcsize('P') == 8, '64-bit Python 3.11 or newer is required'"
if errorlevel 1 goto failed
"%SCCM_PYTHON%" -m pip install --upgrade --target "%~dp0.runtime" -r "%~dp0requirements.txt"
if errorlevel 1 goto failed
echo Dependencies installed for Simple Cinematic Camera Mod.
goto done
:failed
echo Dependency installation failed. Check the message above.
:done
pause
