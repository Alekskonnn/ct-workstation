@echo off
setlocal
set "BLENDER_EXE=C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set "LAUNCH_SCRIPT=%~dp0launch_ct_workstation.py"

if not exist "%BLENDER_EXE%" (
  echo Blender 5.2 was not found at:
  echo %BLENDER_EXE%
  echo Edit BLENDER_EXE in this .bat file to match your Blender installation.
  pause
  exit /b 1
)

if not exist "%LAUNCH_SCRIPT%" (
  echo Launcher script not found:
  echo %LAUNCH_SCRIPT%
  pause
  exit /b 1
)

echo Starting a new Blender 5.2 window. Existing Blender windows are left open.
"%BLENDER_EXE%" --python "%LAUNCH_SCRIPT%"
if errorlevel 1 (
  echo Blender exited with an error. Review the messages above.
  pause
)
