@echo off
cd /d "%~dp0"
py -3 install.py install %*
if errorlevel 1 echo See the error above.
pause
