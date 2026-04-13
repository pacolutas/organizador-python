@echo off
title Organizador Multimedia
cd /d "%~dp0"

echo Instalando dependencias necesarias (Pillow, opencv-python)...
pip install -r requirements.txt --quiet

echo Dependencias listas. Iniciando Organizador...
python organizador.py

pause
