@echo off
rem WARAY - instala todo lo necesario (solo la primera vez). Requiere Python 3.10 o superior.
chcp 65001 >nul
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% --version >nul 2>nul || (
  echo No encuentro Python. Instalalo desde https://www.python.org/downloads/ y marca "Add python.exe to PATH".
  pause & exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Creando el entorno .venv ...
  %PY% -m venv .venv || (echo No se pudo crear el entorno. & pause & exit /b 1)
)
echo [2/3] Instalando librerias (la primera vez tarda unos minutos: torch pesa ~200 MB) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt || (echo Fallo la instalacion. & pause & exit /b 1)

if not exist "app\.env" (
  echo [3/3] Para que Kusi responda con IA, pega tu clave de Anthropic. Si no tienes, solo presiona Enter.
  set /p "CLAVE=ANTHROPIC_API_KEY = "
  call :guardar_clave
) else (
  echo [3/3] app\.env ya existe: se mantiene tu clave.
)
echo.
echo Listo. Ahora ejecuta:  iniciar.bat
pause
exit /b 0

:guardar_clave
if not defined CLAVE (echo Sin clave: Kusi respondera con sus respuestas basicas. & exit /b 0)
> "app\.env" echo ANTHROPIC_API_KEY=%CLAVE%
echo Clave guardada en app\.env (no se sube a GitHub).
exit /b 0
