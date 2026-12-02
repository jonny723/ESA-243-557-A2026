@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
 echo Cree d'abord le venv et installe requirements_t13.txt comme indique dans docs\T13_Supervision_MQTT.md
 pause
 exit /b 1
)
".venv\Scripts\python.exe" pc_supervision\main.py --demo
pause
