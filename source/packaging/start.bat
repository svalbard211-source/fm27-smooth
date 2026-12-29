@echo off
title FM27 Smooth
if not exist "%~dp0python\python.exe" (
  echo Extract the whole ZIP file first, then open this file again in the extracted folder.
  pause
  exit /b 1
)
"%~dp0python\python.exe" "%~dp0app\run.py" COMMAND
pause
