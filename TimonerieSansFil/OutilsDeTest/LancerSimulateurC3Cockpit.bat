@echo off
::  Ce batch force l'adaptateur ethernet en mode réseau privé, car windows le force continuellement en mode public, ce qui
::  bloque la communication.
:: --- 1. Se relancer en Admin si besoin ---
net session >nul 2>&1
if %errorLevel% NEQ 0 (
    echo Demande des droits Admin pour forcer le reseau Prive...
    powershell -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

:: --- 2. Forcer TOUTES les cartes Ethernet en Prive ---
:: On ne touche pas au WiFi, juste Ethernet, pour ne pas mettre
:: un vrai reseau public en Prive par erreur
echo Forcage du profil Ethernet en Prive...
powershell -NoProfile -Command "Get-NetConnectionProfile | Where-Object { $_.InterfaceAlias -like 'Ethernet*' } | Set-NetConnectionProfile -NetworkCategory Private"

powershell -NoProfile -Command "Get-NetConnectionProfile | Where-Object { $_.InterfaceAlias -like 'Ethernet*' }"

:: --- 3. Lancer ton appli ---
echo Lancement de l'appli...
python "%~dp0SimulateurC3Cockpit6.py"
pause