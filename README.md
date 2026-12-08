<img src="app/marca/WARAY_Principal_horizontal.png" alt="WARAY · Pronóstico y prevención climática" width="420">

# WARAY · Pronóstico y prevención climática

**Equipo Prompt, Token & Pray · Hackathon IA PUCP 2026**

**WARAY** da un pronóstico a **3 km** para que agricultores y municipios de la Cordillera Blanca decidan **cuándo NO quemar** y **cuándo proteger sus cultivos de la helada**.

Nuestro modelo de IA convierte el pronóstico global GFS (~27 km, no ve las quebradas) en mapas de 3 km de temperatura, humedad y viento por hora. Con esos mapas la app calcula el riesgo de que una quema se salga de control (índice de Fosberg) y la mínima de cada noche. Para cada distrito da una recomendación concreta y un mensaje listo para WhatsApp.

| | |
|---|---|
| Modelo | Ensamble de 4 redes convolucionales (CNN del starter + 3 U-Net a 3 km), 4.8 M parámetros |
| Score Kaggle (público) | **0.489** (starter: ≈ 0.40) |
| Validación local (16–30 jun) | ≈ 0.38 (starter: 0.335) · temperatura con error medio de 0.66 °C |
| Producto | App web (FastAPI + PWA, 9 idiomas) · GFS en vivo de Open-Meteo → modelo → alertas por distrito |

**Iconos:** toda la interfaz, el PDF, el Excel y los avisos de WhatsApp usan iconos de línea (Lucide, el catálogo de 21st.dev) en `app/web/iconos.js`; no hay emojis. Para agregar uno, súmalo al diccionario `ICO` y llámalo con `I('nombre')`.

## Inicio rápido (5 minutos)

Necesitas **Python 3.10 o superior** (probado con 3.10 y 3.13).

**En Windows, con doble clic o desde CMD en la carpeta del repo:**

```bat
instalar.bat      :: solo la primera vez: crea .venv, instala todo y te pide la clave de Kusi (opcional)
iniciar.bat       :: prende la app y abre http://localhost:8000
validar.bat       :: recalcula las cifras de confiabilidad (helada y fuego) contra el WRF
```

**En cualquier sistema, a mano:**

```bash
git clone <URL de este repositorio> && cd <carpeta>        # o descomprime el zip y entra a la carpeta
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app/servidor.py
```

**Para que Kusi responda con Claude:** copia `app/.env.example` como `app/.env` y pega la clave después de `ANTHROPIC_API_KEY=`.
Sin ese archivo la app funciona igual y Kusi responde con el pronóstico (sin IA).

Abre `http://localhost:8000`. No necesita la data de Kaggle: los pesos del modelo y el relieve vienen en `models/ensemble.pt`.

- **Con internet:** descarga el GFS más reciente de Open-Meteo y pronostica las próximas 48 horas.
- **Sin internet:** usa un pronóstico guardado (`app/demo/gfs_demo.npz`), así la app siempre se puede mostrar.
- **En el celular:** el navegador solo comparte el GPS con páginas **https** (o `localhost`). Para probarla en el teléfono con ubicación automática, publícala con https (Render, Railway, Hugging Face Spaces) o usa un túnel (`cloudflared tunnel --url http://localhost:8000`). En la pantalla de inicio el navegador también ofrece "Agregar a la pantalla de inicio".

**Publicarla con HTTPS** (para el GPS y el modo sin internet en el celular): ver [DESPLIEGUE.md](DESPLIEGUE.md).  
**Guion de la demo de 2 minutos:** [DEMO.md](DEMO.md).

## Qué hace la app

WARAY está pensada para el **agricultor**, desde el celular. También tiene vistas para **turistas** y **municipios**.
En celular se ve como app (barra de pestañas abajo). En laptop (ventana de 1024 px o más) se adapta solo: menú lateral, contenido en columnas, mapa a toda la pantalla y Kusi como panel a la derecha.

1. **Bienvenida:** fotos reales de la Cordillera Blanca que van cambiando solas, y el logo de WARAY. **Al abrir, la app pide el permiso de ubicación y detecta tu parcela automáticamente**; solo si lo niegas te pide buscar tu distrito. Eliges idioma y perfil (agricultor, turista o municipio) y listo.
   Después, cada vez que se abre, vuelve a ubicarte sola.
2. **Alerta principal:** una barra de color arriba cuando hay riesgo serio (helada o fuego).
3. **Kusi**, la vicuña de WARAY, resume **tu plan del día** en frases cortas y cambia de expresión según el riesgo.
4. **Tarjetas de semáforo** (verde, amarillo, naranja, rojo, morado), cada una con qué hacer:
   - **Agricultor:** helada esta noche · quemas (horas en que no quemar) · fumigación (mejor horario sin viento) · riego (aire seco).
   - **Turista:** su ruta (Laguna 69, Llanganuco, Parón, Churup, Pastoruri, Chavín) con el mejor horario · frío y sensación térmica en la noche · fogatas · la lista de todas las rutas.
   - **Turista · plan de caminata:** para cada lugar (6 de la Cordillera Blanca y más de 40 del resto del Perú, con muchos de Lima y Callao: Lomas de Lachay, Caral, Pachacámac, Marcahuasi, Lomas de Carabayllo…). **Además, cada una de las 196 provincias del Perú tiene su parada** (la plaza de armas de su capital, de `datos/distritos.csv`), así que estés donde estés hay un plan para tu provincia; los lugares turísticos salen primero si están a distancia parecida muestra, por día y para 5 días: ¿se verá el nevado? (nubes de la mañana y mejor hora), mejor hora para fotos, lluvia, **hora límite de regreso** (una hora antes del atardecer o antes de que empiece la lluvia), qué llevar (según frío, viento, lluvia, UV y altura), **cuándo comer** (ligero antes y durante, comida fuerte al regreso), y emergencia (105, 106, 116, 115 y envío de ubicación por WhatsApp). Nubes, lluvia, UV y atardecer vienen del pronóstico general GFS (Open-Meteo, `app/extras.py`), **no** del modelo de 3 km, y la app lo dice.
   - **Turista y municipio siguen tu ubicación** (GPS o el lugar que elijas con el buscador de 1 874 distritos): el turista ve su plan en el lugar donde está y las **3 rutas más cercanas** (con km); la lista de rutas se ordena por cercanía. El municipio ve su distrito primero; si estás **fuera** de la Cordillera Blanca, la tabla, el aviso, el PDF y el Excel muestran los **15 distritos más cercanos** con el pronóstico general (GFS, ~25 km) y la app lo avisa. Elegir una ruta o un lugar no cambia tu perfil. (API: `/api/rutas`, `/api/turismo`, `/api/pueblos`, `/api/aviso`, `/api/boletin.pdf`, `/api/municipio.xlsx` aceptan `lat` y `lon`.)
   - **Municipio:** tabla de los **107 distritos** que caen dentro del mapa de 3 km (con filtros y buscador); **Crear aviso** (mensaje para WhatsApp y guion para radio o altavoz, con umbral de helada ajustable); **Boletín en PDF** de una página; **Exportar a Excel**; **Historial** de días de helada y fuego alto por distrito (se llena solo, día a día, con pronósticos reales); y **Campo**: los reportes anónimos de los agricultores.
   - **Agricultor · "¿Cómo amaneció hoy?":** con un toque avisa si heló o no. No se guarda nombre ni teléfono, solo el distrito más cercano. El municipio ve cuántos reportes coinciden con el pronóstico: son datos reales para medir al modelo (hoy solo está medido contra el WRF).
   - **Todo el Perú:** el buscador de lugares tiene ~78 sitios por región y el GPS funciona en todo el país. **Dentro de la Cordillera Blanca** se usa el modelo de IA a 3 km; **fuera** se usa el pronóstico general del GFS (~25 km, 1 llamada a Open-Meteo por lugar, guardada 1 hora) y la app lo avisa en pantalla ("pronóstico general"). El modelo no se reentrenó para esto: es la misma lógica de riesgos sobre otra fuente, menos precisa en valles y punas.
   - **Vender:** el agricultor puede agregar una **foto** (se reduce en el celular a ≤1024 px) y escribir un cultivo que no está en la lista (**Otro**). Las fotos se guardan en `app/datos/fotos/` (no van en el zip ni en git).
   - **Municipio:** cuántos distritos están en riesgo de helada y de fuego, la tabla de distritos y un aviso masivo.
5. **Próximas horas:** temperatura cada 3 horas, con marcas de helada, viento y fuego.
6. **Mapa a 3 km** de riesgo de fuego, helada y viento, con tu ubicación marcada.
7. **Mapa de 27 km a 3 km:** al abrir el mapa se ve primero el pronóstico común (cuadrados de 27 km, borroso) y luego el de WARAY (3 km, nítido); Kusi explica la mejora según el perfil (agricultor, turista o municipio). Los botones "27 km" y "3 km" permiten comparar. El mapa de 27 km sale de promediar nuestro mapa en bloques de 9 × 9 celdas (`/api/mapa.png?gruesa=1`); no corre el modelo otra vez.
8. **Kusi flotante:** botón con la cara de Kusi (cambia según el riesgo) y un globo con lo más importante. Al tocarlo se abre el chat, con botones rápidos ("¿Va a helar?", "¿Puedo quemar?", "¿Cuándo fumigo?", "¿Riego hoy?"). Kusi responde con el pronóstico de tu zona.
8. **9 idiomas en dos grupos:** *Lenguas del Perú* (español, quechua de Áncash, quechua de Ayacucho, quechua sureño y aimara) e *Idiomas extranjeros* (inglés, portugués de Brasil, francés y chino simplificado). Todas las traducciones, salvo español e inglés, son automáticas (IA) y están en revisión con hablantes nativos; el quechua de Ayacucho se deriva del sureño por reglas ortográficas. Asháninka, awajún y shipibo-konibo aparecen como «próximamente»: se añadirán con traducción hecha por hablantes (`textos.IDIOMAS_PRONTO`). El PDF en chino incrusta la fuente Noto Sans SC (`app/datos/fuentes/`).
9. **WhatsApp:** botón para compartir las alertas.
10. **Siembra: qué sembrar y cuánto ganar.** El agricultor pone cuántas hectáreas va a sembrar y WARAY compara **28 cultivos de todo el Perú**
    (sierra: papa, maíz amiláceo, quinua, cañihua, kiwicha, haba…; valles y costa: palta, cebolla, camote, arroz, limón, mango…; selva: café, cacao, plátano, yuca, palma…) según:
    la **zona del distrito** (costa, valle, selva o sierra) y la **altitud** de su parcela (funciona en los 1 874 distritos, dentro o fuera del mapa de 3 km), el **precio al productor** en un año de precio bajo y en uno de precio alto,
    el **costo por hectárea**, el **calendario de siembra** típico (los frutales y el café se muestran como inversión a largo plazo) y la **helada** que pronostica el modelo para las próximas noches.
    Kusi lo dice en simple: *"Te conviene sembrar tarwi: con 1 ha podrías ganar entre S/ 1,100 y S/ 4,700"*, y si en un año malo se pierde
    plata, también lo dice. Cada cultivo trae su barra de ganancia (pérdida en rojo), un calendario de 12 meses y la nota de mercado.
    Los datos están en `app/datos/cultivos_peru.csv` y sus fuentes en `app/datos/FUENTES.md`: son **valores de referencia**, no el precio del día.
11. **Vender directo, por tonelada.** El agricultor publica su cosecha (cultivo, toneladas, precio por kilo y una nota) y el comprador
    mayorista le escribe directo por WhatsApp. Se ve el precio de referencia al lado para no malvender. Las ofertas de ejemplo dicen "Ejemplo" y no tienen contacto.
12. **Sin contraseñas.** Para vender solo se pide nombre y WhatsApp, que se guardan en el celular (Ajustes → Mis datos para vender).
    Cada oferta queda ligada a una llave guardada en ese celular para poder quitarla.
13. **Animaciones** con [Motion](https://motion.dev) (versión para JavaScript, sin React): las pantallas entran en cascada, las tarjetas aparecen al hacer
    scroll, la foto de la cabecera se mueve más lento que la página, las hojas suben con efecto de resorte y los números cuentan.
    Si el celular pide menos movimiento, se desactivan.
14. **Navegación según el perfil:** agricultor (Inicio · Mapa · Siembra · Vender · Ajustes), turista (Inicio · Mapa · Rutas · Ajustes)
    y municipio (Inicio · Mapa · Lugares · Mercado · Ajustes).

**Kusi con IA.** Copia `app/.env.example` como `app/.env` y pega la clave en `ANTHROPIC_API_KEY=` (el servidor la lee al arrancar; `app/.env` **no se sube a GitHub**).
En el hosting, ponla como *secret*. Con la clave, Kusi entiende preguntas libres y responde en el idioma elegido usando solo los datos de WARAY
(pronóstico y números de siembra; nunca inventa precios). Puedes cambiar el modelo con `WARAY_MODELO_IA` (por defecto `claude-sonnet-5-5`).
Sin clave, Kusi funciona igual con respuestas basadas en el pronóstico.

**Ofertas de venta.** Se guardan en `app/datos/mercado.db` (SQLite, no se sube a GitHub). En un hosting gratuito con disco temporal se borran al reiniciar;
para producción, usar una base de datos administrada.

**Todas las alertas salen del modelo** (temperatura, humedad y viento a 3 km): índice de Fosberg para el fuego, mínima nocturna para la helada, viento, temperatura y humedad para fumigar, déficit de presión de vapor para el riego y sensación térmica para las rutas.

**Nota técnica.** El WRF de entrenamiento se reinicia cada día a las 00 UTC (7 p. m. en Lima) y esa hora trae valores de arranque que no son físicos (por ejemplo, una caída de temperatura de ~8 °C en los valles). El modelo los reproduce, como corresponde para Kaggle. En la app esa hora se interpola entre la anterior y la siguiente.

## ¿Qué tan confiable es? (`app/validacion.py`)

Compara el modelo con el WRF oficial en la ventana de validación (16–30 jun 2024) y mide lo que ve el agricultor:
error de la mínima nocturna, noches con helada avisadas y falsas alarmas, horas de fuego peligroso detectadas.

```bash
python app/validacion.py            # modelo reentrenado SIN ver 16-30 jun (app/salidas/validacion_16-30jun.npz)
python app/validacion.py --rapido   # con models/ensemble.pt, que sí vio esas fechas (optimista; necesita data/train.npz)
VALIDATE=1 python train/submission_pipeline.py     # regenera el archivo de validación (Windows CMD: set "VALIDATE=1" && python train\submission_pipeline.py)
```

Son cifras contra el WRF (el modelo oficial de referencia), todavía no contra estaciones reales: validar con SENAMHI es el siguiente paso.

## Reproducir el modelo y la submission

1. Baja la data de la competencia en `data/` (pestaña *Data* de Kaggle o `kaggle competitions download -c hackathon-ia-pucp-2026 && unzip hackathon-ia-pucp-2026.zip -d data/`).
2. Corre `train/submission_notebook.ipynb` de principio a fin (con GPU en Kaggle o Colab es bastante más rápido; en CPU tardó ~55 min). También está como script: `train/submission_pipeline.py`.
3. Genera `train/submission.csv` (el que se sube a Kaggle) y `models/ensemble.pt` (los pesos que usa la app).

Solo usa la data oficial. Semillas fijas; validación con corte temporal (16–30 de junio), nunca aleatoria.

## Modelos enviados a Kaggle

Mejores envíos (puntaje público; detalle en `experimentos/LOG.md`). **El final es el primero**:

| Envío | Qué es | Público |
|---|---|---|
| **`A_v3x3_10_v4_15_corregida.csv`** (`experimentos/candidatas/7_final_A_gbm`) | Ensamble A 75 % + LightGBM v3 (3 semillas) 10 % + LightGBM v4 15 % (v3 + contexto de gran escala: PCA del campo GFS del dominio y vecinos a ±10 px); corrección RH +2.08 (recortada a [0, 100]) y T −0.15 K. Validación B 0.4131 | **0.50272** |
| `A_gbmv3_20_corregida.csv` | Ensamble A (18 U-Net N8, `experimentos/candidatas/4_v4_mejor_18modelos`) 80 % + LightGBM v3 por píxel 20 % (`train/exp/v4/gbm.py`), corrección de sesgo RH +2.13 (recortada a [0, 100]) y T −0.15 K | 0.50191 |
| `A_gbmv2_20_corregida.csv` | Lo mismo con LightGBM v2 (97 features); corrección RH +2.06, T −0.15 K | 0.50188 |

**Reproducir el envío final:** `train/notebook_final.ipynb` (con los pesos guardados tarda minutos en CPU; con `REENTRENAR_GBM = True` reentrena los LightGBM).
**La app usa este mismo modelo final** (`app/modelo_final.py` + `models/final/`, verificado contra el CSV enviado). El pronóstico se calcula en segundo plano
al prender y cada hora, y se guarda en disco: las visitas nunca esperan al modelo (respuestas de 10–50 ms).

## Estructura

```text
├── README.md
├── REPORTE_PRODUCTO.md          ← reporte del producto
├── DEMO.md / DESPLIEGUE.md      ← guion de la demo y cómo publicarla con HTTPS
├── instalar.bat · iniciar.bat · validar.bat   ← atajos para Windows
├── Dockerfile · requirements-servidor.txt     ← imagen para publicar la app (HF Spaces, Render, Railway...)
├── requirements.txt
├── data/                        ← data de Kaggle (no se sube a GitHub)
├── train/
│   ├── notebook_final.ipynb      ← MODELO FINAL: 18 U-Net + LightGBM v3/v4 + sesgo → submission (público 0.50272)
│   ├── exp/v4/                   ← código de las U-Net (codigo.py, configs, kernels), gbm.py, exportar_app.py
│   ├── submission_notebook.ipynb ← primer ensamble (4 redes) → models/ensemble.pt
│   ├── submission_pipeline.py    ← el mismo pipeline como script
│   └── starter_notebook.ipynb    ← baseline oficial
├── models/
│   ├── final/                   ← MODELO FINAL de la app: unet18.pt (18 U-Net), gbm/*.txt.gz (16 LightGBM), gbm_aux.npz (~320 MB)
│   └── ensemble.pt              ← primer ensamble (4 redes; lo usa app/validacion.py --rapido)
└── app/
    ├── servidor.py              ← servidor (FastAPI): la app web + API con el modelo
    ├── turismo.py               ← plan de caminata del turista (nevado, fotos, lluvia, regreso, qué llevar, comer)
    ├── extras.py                ← nubes, lluvia, UV y atardecer del pronóstico general (Open-Meteo)
    ├── campo.py                 ← historial por distrito y reportes de campo (SQLite: datos/campo.db)
    ├── municipio.py             ← avisos, boletín PDF y Excel
    ├── peru.py                  ← lugares de todo el Perú por región (pronóstico general fuera de la Cordillera Blanca)
    ├── gfs_punto.py             ← pronóstico general GFS de un solo punto (Open-Meteo)
    ├── vistas.py                ← arma cada pantalla (inicio, distritos, rutas, mapa) ya traducida
    ├── web/                     ← la app móvil (index.html, app.css, app.js, sw.js = modo sin internet, fotos y marca)
    ├── modelo_final.py          ← EL MODELO DE LA APP: 18 U-Net + LightGBM v3/v4 + sesgo (= envío final de Kaggle)
    ├── downscaler.py            ← primer ensamble (ensemble.pt), ya no lo usa el servidor
    ├── modelo.py                ← CNN del starter que Patrick integró en GitHub (la app usa modelo_final.py)
    ├── economia.py              ← recomendación de siembra: altitud + mercado + costos + calendario + helada
    ├── mercado.py               ← venta directa por tonelada (ofertas, contacto por WhatsApp)
    ├── datos/                   ← cultivos_peru.csv (valores de referencia) y FUENTES.md
    ├── riesgo.py                ← alertas: fuego (Fosberg), helada, fumigación, riego, rutas y sensación térmica
    ├── validacion.py            ← recalcula las cifras de confiabilidad contra el WRF (16-30 jun 2024)
    ├── textos.py                ← textos en español, quechua (Áncash, Ayacucho, sureño), aimara e inglés; `textos_pt.py`, `textos_fr.py`, `textos_zh.py` = idiomas extranjeros
    ├── kusi.py                  ← Kusi: respuestas con el pronóstico y modo IA opcional (Claude)
    ├── gfs_forecast.py          ← descarga el GFS de Open-Meteo (plantilla oficial)
    ├── ejemplo_producto.py      ← versión por consola
    ├── demo/gfs_demo.npz        ← pronóstico guardado para usar sin internet
    ├── marca/                   ← logotipos de WARAY usados en la app
    ├── web/img/fotos/           ← 17 fotos de paisajes andinos (rotan en la app)
    ├── web/vendor/motion/       ← Motion (animaciones), licencia MIT
    └── static/                  ← tipografías de la marca (Open Sans, P052) y las 15 expresiones de Kusi
```

## Cómo funciona el modelo

Cuatro redes que se promedian. Dos predicen la **corrección sobre el GFS interpolado** y dos la **anomalía respecto de la climatología horaria**. Las U-Net trabajan directamente en la grilla de 3 km y reciben:

- el GFS de t−6, t−3, t−2, t−1 y t, interpolado a 3 km;
- el relieve (altura, pendiente, orientación, relieve local);
- la hora del día y la climatología de esa hora.

Además, una rama gruesa ve todo el GFS 17×13, incluidas la costa y la Amazonía. El detalle está en el notebook y en `REPORTE_PRODUCTO.md`.

## Identidad de marca

Logotipos (versión a color y versión en negativo sobre foto, como indica el manual), paleta (azul profundo `#063653`, azul montaña `#007195`, oro solar `#FFB700`, verdes `#68A934` y `#08772B`) y tipografías (P052 Bold para títulos, Open Sans para texto y Open Sans Condensed para descriptores) según el manual de marca de WARAY. Kusi tiene 15 expresiones (`app/static/kusi/`).

**Fotos de fondo:** `app/web/img/fotos/fondo.jpg`. Reemplázala por fotos propias o con licencia libre (por ejemplo, de Unsplash o Pexels) de la Cordillera Blanca, en horizontal y de al menos 1600 px de ancho. Los colores de las alertas (verde → morado para el fuego, azules para la helada) no son de la marca, sino señales de riesgo, y se mantienen iguales en toda la app.
