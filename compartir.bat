@echo off
rem WARAY - crea un link publico https://....trycloudflare.com hacia la app de esta laptop (para compartirla).
rem Antes: deja la app prendida con iniciar.bat. El link funciona mientras esta ventana este abierta y la laptop no se suspenda.
chcp 65001 >nul
set CF=C:\Program Files (x86)\cloudflared\cloudflared.exe
if not exist "%CF%" (
  echo Instalando cloudflared ^(solo la primera vez^) ...
  winget install --id Cloudflare.cloudflared -e --accept-source-agreements --accept-package-agreements --silent
)
curl -s -o nul http://localhost:8000/ || (
  echo La app no esta prendida. Primero abre iniciar.bat y espera a que cargue.
  pause & exit /b 1
)
echo.
echo Creando el link publico... busca abajo la linea con  https://....trycloudflare.com  y compartela.
echo Para apagarlo: cierra esta ventana o Ctrl + C.
echo.
"%CF%" tunnel --no-autoupdate --url http://localhost:8000
pause
