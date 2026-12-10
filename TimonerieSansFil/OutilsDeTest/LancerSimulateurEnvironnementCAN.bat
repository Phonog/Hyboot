@echo off
title CANable2
cd /d "%~dp0"

:boucle
echo Lancement de CANable5.py...
python -u CANable5.py
echo.
echo CANable5 s'est arrete avec le code %ERRORLEVEL%. Relance dans 3 secondes...
timeout /t 3 /nobreak >nul
goto boucle