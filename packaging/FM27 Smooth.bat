@echo off
title FM27 Smooth
if not exist "%~dp0python\python.exe" (
  echo Extract the whole ZIP file first, then open "FM27 Smooth" in the extracted folder.
  pause
  exit /b 1
)
"%~dp0python\python.exe" "%~dp0app\run.py" %*
if errorlevel 1 pause
