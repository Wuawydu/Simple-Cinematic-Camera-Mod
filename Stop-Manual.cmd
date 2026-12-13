@echo off
if not defined SCCM_PYTHON set "SCCM_PYTHON=python"
"%SCCM_PYTHON%" "%~dp0stop_manual.py"
