@echo off
rem WARAY - recalcula las cifras de confiabilidad (helada y fuego) contra el WRF oficial, 16-30 jun 2024.
rem   validar.bat           usa app\salidas\validacion_16-30jun.npz (modelo reentrenado SIN ver esas fechas)
rem   validar.bat --rapido  usa models\ensemble.pt (necesita data\train.npz; cifras optimistas)
rem Para regenerar la validacion desde cero (CPU ~1 h):  set "VALIDATE=1" && .venv\Scripts\python.exe train\submission_pipeline.py
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Primero ejecuta instalar.bat
  pause & exit /b 1
)
".venv\Scripts\python.exe" app\validacion.py %*
pause
