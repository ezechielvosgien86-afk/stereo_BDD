@echo off
REM Double-cliquez pour ouvrir Stereo aux telephones et ordinateurs du meme Wi-Fi (reseau local seulement, jamais Internet).
cd /d "%~dp0"
echo.
echo   Stereo - mode Wi-Fi
echo   1. Le telephone doit etre sur le meme Wi-Fi que ce PC (sur le Wi-Fi de l'ecole, preferez le partage de connexion du telephone).
echo   2. Sur le telephone, tapez l'adresse "On the same Wi-Fi" qui s'affiche juste en dessous.
echo   3. Si Windows demande d'autoriser Python sur le reseau : autorisez les reseaux prives.
echo   Tant que cette fenetre est ouverte, tout appareil de ce reseau peut ouvrir Stereo.
where py >nul 2>nul
if %errorlevel%==0 (py -3 server.py --lan %*) else (python server.py --lan %*)
pause
