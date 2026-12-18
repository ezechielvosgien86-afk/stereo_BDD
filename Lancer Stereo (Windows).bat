@echo off
REM Double-cliquez pour lancer Stereo sur ce PC (serveur local, rien n est publie sur Internet).
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 server.py %*) else (python server.py %*)
pause
