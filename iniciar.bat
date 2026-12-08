@echo off
rem WARAY - prende la app en http://localhost:8000 y abre el navegador. Para apagarla: Ctrl + C.
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Primero ejecuta instalar.bat
  pause & exit /b 1
)
rem Por si instalaste una version anterior: asegura PDF y Excel del municipio (rapido si ya estan)
".venv\Scripts\python.exe" -m pip install -q "reportlab>=4.0" "openpyxl>=3.1" >nul 2>nul
echo Prendiendo WARAY (carga el modelo y el pronostico: 20-60 s) ...
".venv\Scripts\python.exe" app\servidor.py --abrir
pause
