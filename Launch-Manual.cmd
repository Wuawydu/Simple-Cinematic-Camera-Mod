@echo off
cd /d "%~dp0"
if not defined SCCM_PYTHON set "SCCM_PYTHON=python"
"%SCCM_PYTHON%" manual_camera.py
pause
