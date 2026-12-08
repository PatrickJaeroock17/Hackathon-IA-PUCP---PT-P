# Publicar WARAY con HTTPS

En el celular, el GPS y "Instalar app" solo funcionan si la página abre con **https://**.
La forma más simple y gratis: **Hugging Face Spaces** (2 vCPU y 16 GB de RAM, suficiente para el modelo).

## Hugging Face Spaces con un comando (recomendado)

1. Una vez: `.venv\Scripts\hf.exe auth login` y pega un token de <https://huggingface.co/settings/tokens> con permiso **Write**
   (si el Space es de otra cuenta, que te agregue como colaborador o que lo corra esa persona).
2. Prende la app una vez en tu laptop (`iniciar.bat`) para que guarde `app/datos/pronostico_vivo.npz`.
3. `.venv\Scripts\python.exe subir_huggingface.py <usuario>/<space>` → sube Dockerfile, app y `models/final` (~320 MB) y el Space se reconstruye solo.

**Para que el jurado no espere:** un Space gratis se duerme tras ~48 h sin visitas y despertarlo tarda minutos.
Ábrelo tú antes de la evaluación, o en Settings sube el hardware a uno pago y pon "Sleep time: never".

## Hugging Face Spaces (desde la web, sin comandos)

1. Crea una cuenta en <https://huggingface.co> y entra a **New Space**.
2. Ponle nombre (por ejemplo `waray`), elige **SDK: Docker → Blank** y visibilidad **Public**. Crea el Space.
3. En el Space: **Files → Add file → Upload files** y arrastra, desde la carpeta del repo:
   - `Dockerfile`
   - `requirements-servidor.txt`
   - la carpeta `app` completa (sin `app\.env`: la clave va en el paso 4)
   - la carpeta `models/final` completa (el modelo final, ~320 MB: 18 U-Net + 16 LightGBM)
   - opcional, para que la primera visita no espere: `app/datos/pronostico_vivo.npz` (lo crea la app al prender)

   **No subas** el `README.md` del repo: el Space ya tiene el suyo con su configuración.
4. **Settings → Variables and secrets → New secret**: nombre `ANTHROPIC_API_KEY`, valor tu clave. Así Kusi responde con IA.
5. Espera a que el Space diga **Running** (la primera vez tarda ~5-10 min en construir).
   La app queda en `https://<tu-usuario>-waray.hf.space` → ábrela en el celular y elige "Agregar a pantalla de inicio".

## Otras opciones

- **Render / Railway / Google Cloud Run**: usan el mismo `Dockerfile`. Toman el puerto de la variable `PORT`.
  Ojo: el plan gratis de Render tiene 512 MB de RAM y el modelo con torch puede no entrar.
- **Solo para una demo en tu laptop con el celular**: `iniciar.bat` y luego un túnel HTTPS temporal, por ejemplo
  `cloudflared tunnel --url http://localhost:8000` (te da un link `https://...trycloudflare.com` mientras la laptop esté prendida).

## Datos que se guardan en el servidor

Las ofertas (con sus fotos), el historial por distrito y los reportes de campo se guardan en `app/datos/` (`mercado.db`, `fotos/`, `campo.db`).
En Hugging Face Spaces y en Render gratis el disco **se borra al reiniciar**: para que el historial y los reportes no se pierdan, activa almacenamiento
persistente (en Spaces, "Persistent storage") o monta un volumen en `app/datos`. Para la demo del hackathon no hace falta.

## Qué hace el modo sin internet

Con HTTPS, la app guarda en el celular la interfaz y el último pronóstico (`app/web/sw.js`).
Si después no hay señal, abre igual y avisa: "Sin señal: te muestro lo último que guardé en tu celular".
Kusi con IA y "Repetir una fecha pasada" sí necesitan internet.
