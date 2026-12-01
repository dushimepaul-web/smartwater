@echo off
rem Lance SmartWater + Smart Environment (4 fenetres)
start "Serveur" cmd /k "cd /d C:\wamp64\www\smartwater & call venv\Scripts\activate & python manage.py runserver 5000"
start "Simulateur SmartWater" cmd /k "cd /d C:\wamp64\www\smartwater & call venv\Scripts\activate & python manage.py simuler_capteur"
start "Moteur virtuel" cmd /k "cd /d C:\wamp64\www\smartwater & call venv\Scripts\activate & python manage.py moteur_virtuel"
start "Open-Meteo" cmd /k "cd /d C:\wamp64\www\smartwater & call venv\Scripts\activate & python manage.py openmeteo_sync"
