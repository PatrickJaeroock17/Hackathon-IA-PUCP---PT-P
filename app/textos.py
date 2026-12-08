"""
Textos de WARAY en 9 idiomas. Lenguas del Perú: español, quechua de Áncash, quechua de Ayacucho (Chanka), quechua sureño
(Qusqu-Qullaw) y aimara. Extranjeros: inglés, portugués (Brasil), francés y chino simplificado.

Las versiones en lenguas originarias y las extranjeras son TRADUCCIÓN AUTOMÁTICA hecha con IA y están en revisión con
hablantes nativos (las extranjeras viven en textos_pt.py, textos_fr.py y textos_zh.py). Se escriben frases cortas a propósito: el significado principal lo llevan los íconos, los colores,
las horas y las temperaturas, que no dependen del idioma.
Si una frase no tiene traducción, se muestra en español.
Con una clave de API (ANTHROPIC_API_KEY), Kusi responde y traduce en vivo cualquier pregunta (ver kusi.py).
"""

IDIOMAS = {
    'es': 'Español',
    'qu_an': 'Runashimi · Áncash',
    'qu_ay': 'Runasimi · Ayacucho',
    'qu_sur': 'Runasimi · Qusqu',
    'ay': 'Aymar aru',
    'en': 'English',
    'pt': 'Português',
    'fr': 'Français',
    'zh': '中文',
}
# El selector los muestra en dos grupos. Las lenguas amazónicas se añadirán cuando haya traducción revisada por hablantes.
GRUPOS_IDIOMAS = {'peru': ['es', 'qu_an', 'qu_ay', 'qu_sur', 'ay'], 'ext': ['en', 'pt', 'fr', 'zh']}
IDIOMAS_PRONTO = ['Asháninka', 'Awajún', 'Shipibo-Konibo']
LENGUAS_ORIGINARIAS = {'qu_an', 'qu_ay', 'qu_sur', 'ay'}
NOMBRE_IA = {   # cómo se le pide el idioma al modelo de IA
    'es': 'español sencillo', 'en': 'simple English',
    'qu_an': 'quechua de Áncash (Quechua I, variedad Huaylas-Conchucos), en frases cortas',
    'qu_sur': 'quechua sureño (Cusco-Collao), en frases cortas',
    'ay': 'aimara, en frases cortas',
    'qu_ay': 'quechua ayacuchano (Chanka), en frases cortas',
    'pt': 'português do Brasil simples', 'fr': 'français simple', 'zh': '简体中文，用简单易懂的话',
}

T = {
    # ------------------------------------------------------------------ interfaz
    'lema': {'es': 'Pronóstico a 3 km para tu parcela', 'en': '3 km forecast for your farm',
             'qu_an': 'Allpayki-paq willakuy', 'qu_sur': 'Allpaykipaq willakuy', 'ay': 'Yapumataki yatiyawi'},
    'idioma': {'es': 'Idioma', 'en': 'Language', 'qu_an': 'Shimi', 'qu_sur': 'Simi', 'ay': 'Aru'},
    'quien': {'es': '¿Quién eres?', 'en': 'Who are you?', 'qu_an': '¿Pitaq kanki?', 'qu_sur': '¿Pitaq kanki?', 'ay': '¿Khitis jumaxa?'},
    'p_agri': {'es': 'Agricultor', 'en': 'Farmer', 'qu_an': 'Tarpuq runa', 'qu_sur': 'Tarpuq runa', 'ay': 'Yapuchiri'},
    'p_tur': {'es': 'Turista', 'en': 'Tourist', 'qu_an': 'Puriq', 'qu_sur': 'Puriq', 'ay': 'Sarnaqiri'},
    'p_mun': {'es': 'Municipio', 'en': 'Municipality', 'qu_an': 'Municipio', 'qu_sur': 'Municipio', 'ay': 'Municipio'},
    'ubicacion': {'es': 'Tu ubicación', 'en': 'Your location', 'qu_an': 'Maychaw kaykanki', 'qu_sur': 'Maypi kashanki', 'ay': 'Kawkinkasta'},
    'usar_gps': {'es': 'Usar mi ubicación', 'en': 'Use my location', 'qu_an': 'Maychaw kaykaata rikatsiy',
                 'qu_sur': 'Maypi kasqayta rikuchiy', 'ay': 'Kawkinkasitix uñacht’ayaña'},
    'gps_ok': {'es': 'Estás cerca de **{lugar}**', 'en': 'You are near **{lugar}**', 'qu_an': '**{lugar}** kuchunchaw kaykanki',
               'qu_sur': '**{lugar}** qayllapi kashanki', 'ay': '**{lugar}** jak’ankasta'},
    'gps_fuera': {'es': 'Tu ubicación está fuera del Perú. Elige un lugar.',
                  'en': 'Your location is outside Peru. Choose a place.'},
    'gps_espera': {'es': 'Permite el acceso a tu ubicación en el navegador, o elige tu lugar.',
                   'en': 'Allow location access in your browser, or choose your town.'},
    'elige_pueblo': {'es': 'Elige tu lugar', 'en': 'Choose your town', 'qu_an': 'Markaykita akray', 'qu_sur': 'Llaqtaykita akllay',
                     'ay': 'Markam ajlliy'},
    'elige_ruta': {'es': 'Elige tu ruta', 'en': 'Choose your route', 'qu_an': 'Ñaaniykita akray', 'qu_sur': 'Ñanniykita akllay',
                   'ay': 'Thakim ajlliy'},
    'altitud': {'es': '{m} m de altura', 'en': '{m} m altitude', 'qu_an': '{m} m', 'qu_sur': '{m} m', 'ay': '{m} m'},
    'tab_alertas': {'es': 'Alertas', 'en': 'Alerts', 'qu_an': 'Willakuy', 'qu_sur': 'Willakuy', 'ay': 'Yatiyawi'},
    'tab_mapa': {'es': 'Mapa', 'en': 'Map', 'qu_an': 'Mapa', 'qu_sur': 'Mapa', 'ay': 'Mapa'},
    'tab_kusi': {'es': 'Kusi', 'en': 'Kusi', 'qu_an': 'Kusi', 'qu_sur': 'Kusi', 'ay': 'Kusi'},
    'todas_rutas': {'es': 'Todas las rutas', 'en': 'All routes', 'qu_an': 'Llapan ñaankuna', 'qu_sur': 'Llapan ñankuna',
                    'ay': 'Taqi thakinaka'},
    'prox_horas': {'es': 'Próximas horas', 'en': 'Next hours', 'qu_an': 'Shamuq horakuna', 'qu_sur': 'Hamuq horakuna', 'ay': 'Jutir horanaka'},
    'hoy': {'es': 'Hoy', 'en': 'Today', 'qu_an': 'Kanan', 'qu_sur': 'Kunan', 'ay': 'Jichhüru'},
    'manana': {'es': 'Mañana', 'en': 'Tomorrow', 'qu_an': 'Waraa', 'qu_sur': 'Paqarin', 'ay': 'Qharüru'},
    'esta_noche': {'es': 'Esta noche', 'en': 'Tonight', 'qu_an': 'Kanan paqas', 'qu_sur': 'Kunan tuta', 'ay': 'Jichha aruma'},
    'manana_noche': {'es': 'Mañana en la noche', 'en': 'Tomorrow night', 'qu_an': 'Waraa paqas', 'qu_sur': 'Paqarin tuta',
                     'ay': 'Qharüru aruma'},
    'wa_pie': {'es': 'Pronóstico a 3 km con IA · WARAY', 'en': 'AI forecast at 3 km · WARAY'},
    'escuchar': {'es': 'Escuchar', 'en': 'Listen'},
    'avisar': {'es': 'Avisar', 'en': 'Share'},
    'aviso_offline': {'es': 'Sin señal: te muestro lo último que guardé en tu celular.',
                      'en': 'No signal: showing the last forecast saved on your phone.'},
    'aviso_demo': {'es': 'Sin internet: pronóstico guardado del {fecha}.', 'en': 'Offline: saved forecast from {fecha}.',
                   'qu_an': 'Mana internetnin: {fecha} willakuy.', 'qu_sur': 'Mana internetniyuq: {fecha} willakuy.',
                   'ay': 'Jan internetani: {fecha} yatiyawi.'},
    'aviso_hist': {'es': 'Repitiendo el pronóstico del {fecha}.', 'en': 'Replaying the forecast from {fecha}.'},
    'beta': {'es': 'Traducción automática con IA, en revisión con hablantes nativos.',
             'en': 'AI machine translation, being reviewed with native speakers.',
             'qu_an': 'IA nishqanwan tikrashqa. Runashimi parlaqkunawan alliyatsiykaa.',
             'qu_sur': 'IA nisqawan t’ikrasqa. Runasimi rimaqkunawan allinchashayku.',
             'ay': 'IA ukampi jaqukipata. Aymar arsurinakamp askichaskiwa.'},
    'compartir': {'es': 'Compartir por WhatsApp', 'en': 'Share on WhatsApp', 'qu_an': 'WhatsApp-chaw willay',
                  'qu_sur': 'WhatsApp-pi willay', 'ay': 'WhatsApp tuqi yatiyaña'},
    'fuente': {'es': 'GFS (Open-Meteo) + modelo de IA de WARAY a 3 km', 'en': 'GFS (Open-Meteo) + WARAY 3 km AI model'},

    # ------------------------------------------------------------------ niveles
    'nv_bajo': {'es': 'Bajo', 'en': 'Low', 'qu_an': 'Ichik', 'qu_sur': 'Pisi', 'ay': 'Juk’a'},
    'nv_moderado': {'es': 'Moderado', 'en': 'Moderate', 'qu_an': 'Chawpi', 'qu_sur': 'Chawpi', 'ay': 'Taypi'},
    'nv_alto': {'es': 'Alto', 'en': 'High', 'qu_an': 'Hatun', 'qu_sur': 'Hatun', 'ay': 'Jach’a'},
    'nv_muy_alto': {'es': 'Muy alto', 'en': 'Very high', 'qu_an': 'Mas hatun', 'qu_sur': 'Ancha hatun', 'ay': 'Wali jach’a'},
    'nv_extremo': {'es': 'Extremo', 'en': 'Extreme', 'qu_an': 'Atska hatun', 'qu_sur': 'Llumpay', 'ay': 'Sinti jach’a'},

    # ------------------------------------------------------------------ helada
    't_helada': {'es': 'Helada', 'en': 'Frost', 'qu_an': 'Qasa', 'qu_sur': 'Qasa', 'ay': 'Juyphi'},
    'hel_probable': {'es': 'Helada probable', 'en': 'Frost likely', 'qu_an': 'Qasa kanqatsi', 'qu_sur': 'Qasa kanqachá',
                     'ay': 'Juyphi utjaspawa'},
    'hel_posible': {'es': 'Posible helada', 'en': 'Possible frost', 'qu_an': 'Qasa kanmantsi', 'qu_sur': 'Qasa kanmanmi',
                    'ay': 'Juyphi utjaspa'},
    'hel_frio': {'es': 'Frío intenso', 'en': 'Very cold', 'qu_an': 'Shinchi alaa', 'qu_sur': 'Ancha chiri', 'ay': 'Wali thaya'},
    'hel_no': {'es': 'Sin helada', 'en': 'No frost', 'qu_an': 'Manam qasa kanqatsu', 'qu_sur': 'Mana qasa kanqachu',
               'ay': 'Janiw juyphix utjkaniti'},
    'hel_dato': {'es': 'Mínima {t} °C cerca de las {h}', 'en': 'Low {t} °C around {h}', 'qu_an': 'Ichik {t} °C, {h} horaschaw',
                 'qu_sur': 'Aswan chiri {t} °C, {h} horas', 'ay': 'Juk’a {t} °C, {h} horasa'},
    'hel_acc': {'es': 'Riega en la tarde, cubre tus almácigos y abriga a tus animales.',
                'en': 'Water in the afternoon, cover seedlings and shelter your animals.',
                'qu_an': 'Hanaq hunaq parquy, almacigoykita qatay, uywaykikunata qatay.',
                'qu_sur': 'Sukhayaqta qarpay, malkikunata qatay, uywaykikunata p’istuy.',
                'ay': 'Jayp’ut qarpam, yapum jark’aqam, uywanakam jark’aqam.'},
    'hel_acc_frio': {'es': 'Protege las plantas tiernas y abriga a tus animales en la madrugada.',
                     'en': 'Protect young plants and shelter animals before dawn.',
                     'qu_an': 'Uywaykikunata qatay.', 'qu_sur': 'Uywaykikunata p’istuy.', 'ay': 'Uywanakam jark’aqam.'},
    'hel_acc_no': {'es': 'Noche sin riesgo de helada.', 'en': 'No frost risk tonight.', 'qu_an': 'Manam qasa kanqatsu.',
                   'qu_sur': 'Mana qasa kanqachu.', 'ay': 'Janiw juyphix utjkaniti.'},

    # ------------------------------------------------------------------ quemas / fuego
    't_quema': {'es': 'Quemas', 'en': 'Burning', 'qu_an': 'Nina', 'qu_sur': 'Nina', 'ay': 'Nina'},
    'q_no': {'es': 'No quemes: {tramo}', 'en': "Don't burn: {tramo}", 'qu_an': 'Ama rupatsiytsu {tramo}',
             'qu_sur': 'Ama kanaychu {tramo}', 'ay': 'Jan nakhantamti {tramo}'},
    'q_mejor': {'es': 'Menor riesgo: {tramo}', 'en': 'Lowest risk: {tramo}', 'qu_an': 'Mas alli: {tramo}',
                'qu_sur': 'Aswan allin: {tramo}', 'ay': 'Juk’amp aski: {tramo}'},
    'q_tranquilo': {'es': 'Riesgo bajo de incendio', 'en': 'Low fire risk', 'qu_an': 'Ichik nina', 'qu_sur': 'Pisi nina',
                    'ay': 'Juk’a nina'},
    'q_acc': {'es': 'Si quemas: cortafuego, agua a la mano y nunca solo.', 'en': 'If you burn: firebreak, water at hand, never alone.',
              'qu_an': 'Rupatsiptiykiqa: yakuta apakuy, ama kikiykillatsu.',
              'qu_sur': 'Kanaspaqa: yakuta apakuy, ama sapallaykichu.',
              'ay': 'Nakhantasaxa: uma apasim, jan sapakimti.'},
    'q_autoridad': {'es': 'En temporada seca las autoridades piden evitar las quemas.',
                    'en': 'In the dry season, authorities ask to avoid burning.'},

    # ------------------------------------------------------------------ fumigación
    't_fumiga': {'es': 'Fumigar', 'en': 'Spraying', 'qu_an': 'Fumigay', 'qu_sur': 'Fumigay', 'ay': 'Fumigaña'},
    'f_ok': {'es': 'Fumiga: {tramo}', 'en': 'Spray: {tramo}', 'qu_an': 'Fumigay {tramo}', 'qu_sur': 'Fumigay {tramo}',
             'ay': 'Fumigam {tramo}'},
    'f_no': {'es': 'Hoy no hay buena hora para fumigar', 'en': 'No good time to spray today',
             'qu_an': 'Kanan manam alli horatsu', 'qu_sur': 'Kunan mana allin horachu', 'ay': 'Jichhürux janiw aski horakiti'},
    'f_evitar': {'es': 'Evita {tramo}: viento', 'en': 'Avoid {tramo}: wind', 'qu_an': 'Ama {tramo}: wayra',
                 'qu_sur': 'Ama {tramo}: wayra', 'ay': 'Jani {tramo}: wayra'},
    'f_acc': {'es': 'Con viento el producto se va a la parcela vecina y al agua.',
              'en': 'Wind carries the spray to neighbours’ fields and water.',
              'qu_an': 'Wayraqa fumigata apakun.', 'qu_sur': 'Wayraqa fumigata apakun.', 'ay': 'Wayrax fumigata apasxi.'},

    # ------------------------------------------------------------------ riego
    't_riego': {'es': 'Riego', 'en': 'Irrigation', 'qu_an': 'Parquy', 'qu_sur': 'Qarpay', 'ay': 'Qarpaña'},
    'r_alto': {'es': 'Aire muy seco', 'en': 'Very dry air', 'qu_an': 'Wayra atska tsaki', 'qu_sur': 'Wayra ancha ch’aki',
               'ay': 'Wayra wali waña'},
    'r_moderado': {'es': 'Aire algo seco', 'en': 'Somewhat dry air', 'qu_an': 'Wayra tsaki', 'qu_sur': 'Wayra ch’aki', 'ay': 'Wayra waña'},
    'r_bajo': {'es': 'Poca evaporación', 'en': 'Low evaporation', 'qu_an': 'Ichik', 'qu_sur': 'Pisi', 'ay': 'Juk’a'},
    'r_acc_alto': {'es': 'Riega temprano o al atardecer; evita regar al mediodía.',
                   'en': 'Water early or at dusk; avoid midday.', 'qu_an': 'Tempranu o hanaq hunaq parquy.',
                   'qu_sur': 'Tutamanta utaq ch’isiyaqta qarpay.', 'ay': 'Alwat jan ukax jayp’ut qarpam.'},
    'r_acc_mod': {'es': 'Mejor riega temprano.', 'en': 'Better to water early.', 'qu_an': 'Tempranu parquy.',
                  'qu_sur': 'Tutamanta qarpay.', 'ay': 'Alwat qarpam.'},
    'r_acc_bajo': {'es': 'El suelo pierde poca agua hoy.', 'en': 'The soil loses little water today.',
                   'qu_an': 'Allpa ichik yakuta oqrakun.', 'qu_sur': 'Allpa pisi yakuta chinkachin.', 'ay': 'Uraqix juk’a uma chhaqtayi.'},
    'r_dato': {'es': 'Humedad mínima {hr} %', 'en': 'Min. humidity {hr} %'},

    # ------------------------------------------------------------------ turista
    't_ruta': {'es': 'Tu ruta', 'en': 'Your route', 'qu_an': 'Ñaaniyki', 'qu_sur': 'Ñanniyki', 'ay': 'Thakima'},
    'ru_buena': {'es': 'Buen día para caminar', 'en': 'Good day to hike', 'qu_an': 'Alli hunaq purinapaq',
                 'qu_sur': 'Allin p’unchaw purinapaq', 'ay': 'Aski uru sarnaqañataki'},
    'ru_prec': {'es': 'Ve con precaución', 'en': 'Go with caution', 'qu_an': 'Cuidakur puriy', 'qu_sur': 'Yuyaywan puriy',
                'ay': 'Amuyasis sarnaqam'},
    'ru_no': {'es': 'No recomendable', 'en': 'Not recommended', 'qu_an': 'Ama puriytsu', 'qu_sur': 'Ama puriychu', 'ay': 'Jan sarnaqamti'},
    'ru_mejor': {'es': 'Mejor horario: {tramo}', 'en': 'Best time: {tramo}', 'qu_an': 'Mas alli: {tramo}', 'qu_sur': 'Aswan allin: {tramo}',
                 'ay': 'Juk’amp aski: {tramo}'},
    'ru_dato': {'es': 'Viento hasta {v} km/h · se siente como {s} °C', 'en': 'Wind up to {v} km/h · feels like {s} °C'},
    't_frio': {'es': 'Frío en la noche', 'en': 'Night cold', 'qu_an': 'Paqas alaa', 'qu_sur': 'Tuta chiri', 'ay': 'Aruma thaya'},
    'fr_dato': {'es': 'Se siente como {s} °C', 'en': 'Feels like {s} °C', 'qu_an': '{s} °C', 'qu_sur': '{s} °C', 'ay': '{s} °C'},
    'fr_acc': {'es': 'Lleva ropa de abrigo, gorro y guantes.', 'en': 'Bring warm clothes, hat and gloves.',
               'qu_an': 'Qoñi pachata apakuy.', 'qu_sur': 'Q’uñi p’achata apakuy.', 'ay': 'Junt’u isi apasim.'},
    't_fogata': {'es': 'Fogatas', 'en': 'Campfires', 'qu_an': 'Nina', 'qu_sur': 'Nina', 'ay': 'Nina'},
    'fo_no': {'es': 'No hagas fogatas', 'en': 'No campfires', 'qu_an': 'Ama ninata rataatsiytsu', 'qu_sur': 'Ama ninata hap’ichiychu',
              'ay': 'Jan nina phichhantamti'},
    'fo_cuidado': {'es': 'Fogata solo con mucho cuidado', 'en': 'Campfire only with great care'},
    'fo_acc': {'es': 'Una chispa puede quemar el pajonal y el bosque.', 'en': 'One spark can burn the grassland and forest.'},

    # ------------------------------------------------------------------ municipio
    'm_titulo': {'es': 'Lugares en alerta', 'en': 'Towns on alert'},
    'm_helada': {'es': 'lugares con riesgo de helada', 'en': 'towns with frost risk'},
    'm_fuego': {'es': 'lugares con riesgo de fuego muy alto o extremo', 'en': 'towns with very high or extreme fire risk'},
    'm_mensaje': {'es': 'Mensaje para todos los lugares', 'en': 'Message for all towns'},

    # ------------------------------------------------------------------ Kusi
    'k_hola': {'es': '¡Hola! Soy Kusi.', 'en': "Hi! I'm Kusi.", 'qu_an': '¡Alli hunaq! Noqa Kusi kaa.',
               'qu_sur': '¡Rimaykullayki! Ñuqaqa Kusi kani.', 'ay': '¡Kamisaki! Nayax Kusitwa.'},
    'k_plan': {'es': 'Tu plan en {lugar}:', 'en': 'Your plan in {lugar}:', 'qu_an': '{lugar}-paq rurananiyki:',
               'qu_sur': '{lugar}-paq ruwanaykikuna:', 'ay': '{lugar} markan luratanaka:'},
    'k_tranquilo': {'es': 'Hoy todo tranquilo en {lugar}.', 'en': 'All calm today in {lugar}.', 'qu_an': 'Kanan {lugar}-chaw allillam.',
                    'qu_sur': 'Kunan {lugar}-pi allinllam.', 'ay': 'Jichhürux {lugar} markan walikiwa.'},
    'k_atencion': {'es': 'Atención en {lugar}:', 'en': 'Heads up in {lugar}:', 'qu_an': '¡Cuidakuy! {lugar}:', 'qu_sur': '¡Yuyaykuy! {lugar}:',
                   'ay': '¡Amuyasim! {lugar}:'},
    'k_pregunta': {'es': 'Escribe tu pregunta…', 'en': 'Type your question…', 'qu_an': 'Tapukuyniykita qellqay…',
                   'qu_sur': 'Tapukuyniykita qillqay…', 'ay': 'Jiskt’awim qillqam…'},
    'k_q_helada': {'es': '¿Va a helar?', 'en': 'Will it freeze?', 'qu_an': '¿Qasanqatsu?', 'qu_sur': '¿Qasanqachu?',
                   'ay': '¿Juyphi utjaniti?'},
    'k_q_quema': {'es': '¿Puedo quemar?', 'en': 'Can I burn?', 'qu_an': '¿Rupatsiitsu?', 'qu_sur': '¿Kanaymanchu?',
                  'ay': '¿Nakhantaña walikiti?'},
    'k_q_fumiga': {'es': '¿Cuándo fumigo?', 'en': 'When should I spray?', 'qu_an': '¿Imaytaq fumigashaq?',
                   'qu_sur': '¿Hayk’aq fumigasaq?', 'ay': '¿Kunapachas fumigaña?'},
    'k_q_riego': {'es': '¿Riego hoy?', 'en': 'Should I water today?', 'qu_an': '¿Kanan parqushaqtsu?',
                  'qu_sur': '¿Kunan qarpasaqchu?', 'ay': '¿Jichhürux qarpañati?'},
    'k_q_ruta': {'es': '¿Cómo está mi ruta?', 'en': 'How is my route?', 'qu_an': '¿Imanawtaq ñaanii?',
                 'qu_sur': '¿Imaynataq ñanniy?', 'ay': '¿Thakixa kunjamasa?'},
    'k_no_entiendo': {'es': 'Puedo ayudarte con heladas, quemas, fumigación, riego y rutas. ¿Qué quieres saber?',
                      'en': 'I can help with frost, burning, spraying, irrigation and routes. What would you like to know?',
                      'qu_an': 'Qasa, nina, fumigay, parquy, ñaan: ¿imatataq musyayta munanki?',
                      'qu_sur': 'Qasa, nina, fumigay, qarpay, ñan: ¿imatataq yachayta munanki?',
                      'ay': 'Juyphi, nina, fumigaña, qarpaña, thaki: ¿kunsa yatiñ munta?'},
    'k_modo_ia': {'es': 'Kusi con IA', 'en': 'Kusi with AI'},
    'k_modo_local': {'es': 'Kusi responde con el pronóstico de tu zona. Con una clave de IA también entiende preguntas libres.',
                     'en': 'Kusi answers with your local forecast. With an AI key it also understands free questions.'},
    'k_pensando': {'es': 'Kusi está pensando…', 'en': 'Kusi is thinking…', 'qu_an': 'Kusi yarpaykan…', 'qu_sur': 'Kusi yuyaymanashan…',
                   'ay': 'Kusix amuyaski…'},

    # ------------------------------------------------------------------ app web (inicio, navegación, ajustes)
    'bienvenida': {'es': '¡Hola! Soy Kusi, tu asistente del clima.', 'en': "Hi! I'm Kusi, your weather assistant.",
                   'qu_an': '¡Alli hunaq! Noqa Kusi kaa, yanapaqniyki.', 'qu_sur': '¡Rimaykullayki! Ñuqaqa Kusi kani, yanapaqniyki.',
                   'ay': '¡Kamisaki! Nayax Kusitwa, yanapirimaxa.'},
    'elige_idioma': {'es': '¿En qué idioma te hablo?', 'en': 'Which language should I speak?', 'qu_an': '¿Ima shimichawtaq parlashqayki?',
                     'qu_sur': '¿Ima simipitaq rimapusqayki?', 'ay': '¿Kuna arunsa arsuñama?'},
    'empezar': {'es': 'Empezar', 'en': 'Start', 'qu_an': 'Qallaykushun', 'qu_sur': 'Qallarisun', 'ay': 'Qalltañani'},
    'd_agri': {'es': 'Heladas, quemas, fumigación y riego', 'en': 'Frost, burning, spraying and irrigation',
               'qu_an': 'Qasa, nina, fumigay, parquy', 'qu_sur': 'Qasa, nina, fumigay, qarpay', 'ay': 'Juyphi, nina, fumigaña, qarpaña'},
    'd_tur': {'es': 'Rutas, frío y fogatas', 'en': 'Routes, cold and campfires', 'qu_an': 'Ñaankuna, alaa, nina',
              'qu_sur': 'Ñankuna, chiri, nina', 'ay': 'Thakinaka, thaya, nina'},
    'd_mun': {'es': 'Lugares en alerta y avisos', 'en': 'Towns on alert and warnings', 'qu_an': 'Markakuna, willakuykuna',
              'qu_sur': 'Llaqtakuna, willakuykuna', 'ay': 'Markanaka, yatiyawinaka'},
    'nav_inicio': {'es': 'Inicio', 'en': 'Home', 'qu_an': 'Qallay', 'qu_sur': 'Qallariy', 'ay': 'Qalltawi'},
    'nav_mapa': {'es': 'Mapa', 'en': 'Map', 'qu_an': 'Mapa', 'qu_sur': 'Mapa', 'ay': 'Mapa'},
    'nav_rutas': {'es': 'Rutas', 'en': 'Routes', 'qu_an': 'Ñaankuna', 'qu_sur': 'Ñankuna', 'ay': 'Thakinaka'},
    'nav_pueblos': {'es': 'Distritos', 'en': 'Districts', 'qu_an': 'Markakuna', 'qu_sur': 'Llaqtakuna', 'ay': 'Markanaka'},
    'nav_ajustes': {'es': 'Ajustes', 'en': 'Settings', 'qu_an': 'Allichay', 'qu_sur': 'Allichay', 'ay': 'Askichawi'},
    'ahora': {'es': 'Ahora', 'en': 'Now', 'qu_an': 'Kananqa', 'qu_sur': 'Kunanqa', 'ay': 'Jichhaxa'},
    'humedad': {'es': 'Humedad', 'en': 'Humidity', 'qu_an': 'Hoqu', 'qu_sur': 'Unu', 'ay': 'Ch’aranchasa'},
    'viento_t': {'es': 'Viento', 'en': 'Wind', 'qu_an': 'Wayra', 'qu_sur': 'Wayra', 'ay': 'Wayra'},
    'tu_plan': {'es': 'Tu plan de hoy', 'en': "Today's plan", 'qu_an': 'Kanan rurananiyki', 'qu_sur': 'Kunan ruwanaykikuna',
                'ay': 'Jichhürun luratanaka'},
    'tus_alertas': {'es': 'Tus alertas', 'en': 'Your alerts', 'qu_an': 'Willakuykuna', 'qu_sur': 'Willakuykuna', 'ay': 'Yatiyawinaka'},
    'que_hacer': {'es': 'Qué hacer', 'en': 'What to do', 'qu_an': 'Ima rurana', 'qu_sur': 'Ima ruwana', 'ay': 'Kuns luraña'},
    'cambiar': {'es': 'Cambiar', 'en': 'Change', 'qu_an': 'Tikray', 'qu_sur': 'T’ikray', 'ay': 'Mayjt’ayaña'},
    'buscando': {'es': 'Buscando tu ubicación…', 'en': 'Finding your location…', 'qu_an': 'Maychaw kaykanqaykita ashiykaa…',
                 'qu_sur': 'Maypi kasqaykita maskhashani…', 'ay': 'Kawkinkasitix thaqhaskta…'},
    'gps_permiso': {'es': 'Acepta el permiso de ubicación para ver las alertas de tu parcela.',
                    'en': 'Allow location access to see alerts for your farm.',
                    'qu_an': 'Allpaykipa willakuyninkunata rikanaykipaq, “permitir” nishqata ñitiy.',
                    'qu_sur': 'Allpaykiq willakuyninkunata rikunaykipaq, “permitir” nisqata ñit’iy.',
                    'ay': 'Yapuman yatiyawinak uñjañataki, “permitir” ukar ch’iqt’am.'},
    'gps_no': {'es': 'No pudimos ver tu ubicación. Elige tu lugar:', 'en': "We couldn't get your location. Choose your town:",
               'qu_an': 'Manam maychaw kaykanqaykita rikaatsu. Markaykita akray:', 'qu_sur': 'Mana maypi kasqaykita rikunichu. Llaqtaykita akllay:',
               'ay': 'Janiw kawkinkasitix uñjksti. Markam ajlliy:'},
    'gps_lejos': {'es': 'Estás fuera del Perú: te mostramos {lugar}.', 'en': 'You are outside Peru: showing {lugar}.'},
    'wa_pie_gen': {'es': 'Pronóstico general (GFS) · WARAY', 'en': 'General forecast (GFS) · WARAY'},
    'nota_general': {'es': 'Pronóstico general de todo el Perú (GFS, ~25 km), sin la IA de 3 km. Puede fallar en valles y punas: usa el criterio de tu zona.',
                     'en': 'General forecast for all of Peru (GFS, ~25 km), without the 3 km AI model. It can miss valleys and high plains: use local judgement.'},
    'mapa_solo_cb': {'es': 'El mapa de 3 km con IA cubre la Cordillera Blanca (Áncash).', 'en': 'The 3 km AI map covers the Cordillera Blanca (Áncash).'},
    'buscar_lugar': {'es': 'Buscar tu distrito, lugar o región…', 'en': 'Search your district, place or region…'},
    'sin_resultados': {'es': 'No encontré ese lugar. Prueba con el nombre del distrito o la provincia.', 'en': "I couldn't find that place. Try the district or province name."},
    'region_modelo': {'es': 'IA a 3 km', 'en': '3 km AI'},
    'err_sin_general': {'es': 'No pude descargar el pronóstico de ese lugar. Revisa tu conexión e intenta otra vez.',
                        'en': "I couldn't download the forecast for that place. Check your connection and try again."},
    'ver_intro': {'es': 'Ver la bienvenida otra vez', 'en': 'Show the welcome again'},
    'cargando': {'es': 'Preparando tu pronóstico…', 'en': 'Preparing your forecast…', 'qu_an': 'Willakuyta allitsaykaa…',
                 'qu_sur': 'Willakuyta wakichishani…', 'ay': 'Yatiyawi wakicht’askta…'},
    'kusi_sub': {'es': 'Tu asistente del clima', 'en': 'Your weather assistant', 'qu_an': 'Yanapaqniyki', 'qu_sur': 'Yanapaqniyki',
                 'ay': 'Yanapirimaxa'},
    'enviar': {'es': 'Enviar', 'en': 'Send', 'qu_an': 'Kachay', 'qu_sur': 'Kachay', 'ay': 'Apayaña'},
    'perfil': {'es': 'Perfil', 'en': 'Profile', 'qu_an': 'Pi kanki', 'qu_sur': 'Pi kanki', 'ay': 'Khitis jumaxa'},
    'repetir': {'es': 'Repetir una fecha pasada', 'en': 'Replay a past date'},
    'ver_fecha': {'es': 'Ver esa fecha', 'en': 'Show that date'},
    'volver_hoy': {'es': 'Volver al pronóstico de hoy', 'en': "Back to today's forecast"},
    'mejor_hora': {'es': 'Mejor hora', 'en': 'Best time', 'qu_an': 'Alli hora', 'qu_sur': 'Allin hora', 'ay': 'Aski hora'},
    'sensacion': {'es': 'Sensación', 'en': 'Feels like', 'qu_an': 'Alaa', 'qu_sur': 'Chiri', 'ay': 'Thaya'},
    'pueblos_titulo': {'es': 'Lugares de la Cordillera Blanca', 'en': 'Cordillera Blanca towns', 'qu_an': 'Yuraq Hirkapa markankuna',
                       'qu_sur': 'Yuraq Urqup llaqtankuna', 'ay': 'Janq’u Qullun markanakapa'},
    'acerca_txt': {'es': ('Toma el pronóstico mundial (GFS) y lo afina con IA a 3 km, hasta cada quebrada.\n'
                          'La mínima de la noche falla solo 0.7 °C.*\n'
                          'Avisó el 98 % de las noches con helada.\n'
                          'Detecta 3 de cada 4 horas de fuego peligroso.'),
                   'en': ('Takes the global forecast (GFS) and sharpens it with AI to 3 km, down to each valley.\n'
                          'Night low is off by only 0.7 °C.*\n'
                          'Warned of 98 % of frost nights.\n'
                          'Catches 3 of every 4 dangerous fire hours.')},
    'acerca_nota': {'es': 'Cifras medidas contra el modelo oficial WRF (16–30 jun 2024), todavía no contra estaciones reales.',
                    'en': 'Figures measured against the official WRF model (16–30 Jun 2024), not yet against real weather stations.'},

    # ------------------------------------------------------------------ mapa / pie
    'map_capa': {'es': 'Qué ver', 'en': 'Layer'},
    'map_fuego': {'es': 'Riesgo de fuego', 'en': 'Fire risk', 'qu_an': 'Nina', 'qu_sur': 'Nina', 'ay': 'Nina'},
    'map_helada': {'es': 'Helada (mínima)', 'en': 'Frost (low)', 'qu_an': 'Qasa', 'qu_sur': 'Qasa', 'ay': 'Juyphi'},
    'map_viento': {'es': 'Viento', 'en': 'Wind', 'qu_an': 'Wayra', 'qu_sur': 'Wayra', 'ay': 'Wayra'},
    'map_hora': {'es': 'Hora', 'en': 'Time', 'qu_an': 'Hora', 'qu_sur': 'Hora', 'ay': 'Hora'},
    'map_noche': {'es': 'Noche', 'en': 'Night', 'qu_an': 'Paqas', 'qu_sur': 'Tuta', 'ay': 'Aruma'},
    'como_funciona': {'es': '¿Cómo funciona y qué tan confiable es?', 'en': 'How does it work and how reliable is it?'},
    # ------------------------------------------------------------------ siembra (recomendación económica)
    'nav_siembra': {'es': 'Siembra', 'en': 'Planting', 'qu_an': 'Tarpuy', 'qu_sur': 'Tarpuy', 'ay': 'Yapuchaña'},
    'nav_vender': {'es': 'Vender', 'en': 'Sell', 'qu_an': 'Rantikuy', 'qu_sur': 'Rantikuy', 'ay': 'Aljaña'},
    'nav_mercado': {'es': 'Mercado', 'en': 'Market', 'qu_an': 'Qatu', 'qu_sur': 'Qhatu', 'ay': 'Qhathu'},
    's_titulo': {'es': 'Qué sembrar y cuánto ganar', 'en': 'What to plant and how much to earn', 'qu_an': 'Ima tarpunapaq',
                 'qu_sur': 'Imata tarpunapaq', 'ay': 'Kuns yapuchaña'},
    's_terreno': {'es': '¿Cuánto terreno vas a sembrar?', 'en': 'How much land will you plant?', 'qu_an': '¿Ayka allpatataq tarpunki?',
                  'qu_sur': '¿Hayk’a allpatataq tarpunki?', 'ay': '¿Qhawqha uraqsa yapuchäta?'},
    's_ha_ayuda': {'es': '1 hectárea = 100 m × 100 m', 'en': '1 hectare = 100 m × 100 m', 'qu_an': '1 ha = 100 m × 100 m',
                   'qu_sur': '1 ha = 100 m × 100 m', 'ay': '1 ha = 100 m × 100 m'},
    's_altura': {'es': 'Tu parcela, a unos {m} m de altura', 'en': 'Your plot, about {m} m above sea level',
                 'qu_an': 'Allpayki, {m} m', 'qu_sur': 'Allpayki, {m} m', 'ay': 'Yapuma, {m} m'},
    's_conviene': {'es': 'Te conviene sembrar {cultivo}', 'en': 'Your best option: {cultivo}', 'qu_an': '{cultivo} tarpuy allim',
                   'qu_sur': '{cultivo} tarpuy allin', 'ay': '{cultivo} yapuchaña askiwa'},
    's_ganarias': {'es': 'Con {ha} podrías ganar entre {a} y {b} por campaña.', 'en': 'With {ha} you could earn between {a} and {b} per season.',
                   'qu_an': '{ha}-wan {a} – {b} ganankiman.', 'qu_sur': '{ha}-wan {a} – {b} ganankiman.', 'ay': '{ha}-mpi {a} – {b} ganasmawa.'},
    's_ganarias_riesgo': {'es': 'Con {ha} podrías ganar hasta {b} por campaña; si el precio cae mucho, podrías perder {a}.',
                          'en': 'With {ha} you could earn up to {b} per season; if prices fall a lot, you could lose {a}.',
                          'qu_an': '{ha}-wan {b}-kama ganankiman; chani urmaptin, {a} chinkatsinkiman.',
                          'qu_sur': '{ha}-wan {b}-kama ganankiman; chani urmaqtin, {a} chinkachinkiman.',
                          'ay': '{ha}-mpi {b}-kama ganasmawa; chani jaqukipaspa ukhaxa, {a} chhaqtayasmawa.'},
    's_perder': {'es': 'Ojo: si el precio cae mucho, podrías perder hasta {a}.', 'en': 'Careful: if prices fall a lot, you could lose up to {a}.'},
    's_epoca_ahora': {'es': 'Es época de siembra ({meses}).', 'en': 'It is planting season ({meses}).', 'qu_an': 'Tarpuy pacham ({meses}).',
                      'qu_sur': 'Tarpuy pachan ({meses}).', 'ay': 'Yapuchaña pachawa ({meses}).'},
    's_epoca_prox': {'es': 'Se siembra en {meses}.', 'en': 'It is planted in {meses}.', 'qu_an': '{meses} tarpuna.', 'qu_sur': '{meses} tarpuna.',
                     'ay': '{meses} yapuchaña.'},
    's_clima_ok': {'es': 'Las próximas noches no hiela: buen momento para sembrar.', 'en': 'No frost in the next nights: a good time to plant.',
                   'qu_an': 'Manam qasanqatsu: tarpunapaq alli.', 'qu_sur': 'Mana qasanqachu: tarpunapaq allin.', 'ay': 'Janiw juyphinkaniti: yapuchañatak askiwa.'},
    's_clima_esperar': {'es': 'Puede helar estas noches: espera a que pase para sembrar.', 'en': 'Frost is possible these nights: wait before planting.',
                        'qu_an': 'Qasanqam: shuyaray tarpunaykipaq.', 'qu_sur': 'Qasanqa: suyay tarpunaykipaq.', 'ay': 'Juyphinispawa: suyt’am.'},
    's_clima_tolera': {'es': 'Puede helar, pero este cultivo aguanta el frío.', 'en': 'Frost is possible, but this crop tolerates cold.'},
    's_mejor_luego': {'es': 'Para más adelante: {cultivo} deja más ganancia (se siembra en {meses}).',
                      'en': 'Later on: {cultivo} earns more (planted in {meses}).'},
    's_comparar': {'es': 'Compara los cultivos para tu parcela', 'en': 'Compare crops for your plot', 'qu_an': 'Tarpukunata tupachiy',
                   'qu_sur': 'Tarpukunata tupachiy', 'ay': 'Yapunak uñakipaña'},
    's_ganancia': {'es': 'Ganancia por campaña', 'en': 'Profit per season', 'qu_an': 'Gananšiya', 'qu_sur': 'Gananšiya', 'ay': 'Ganancia'},
    's_ano_malo': {'es': 'precio bajo', 'en': 'low price', 'qu_an': 'pisi chani', 'qu_sur': 'pisi chani', 'ay': 'pisi chani'},
    's_ano_bueno': {'es': 'precio alto', 'en': 'high price', 'qu_an': 'hatun chani', 'qu_sur': 'hatun chani', 'ay': 'jach’a chani'},
    's_precio': {'es': 'Precio al productor', 'en': 'Farm-gate price', 'qu_an': 'Chani', 'qu_sur': 'Chani', 'ay': 'Chani'},
    's_por_kg': {'es': 'por kg', 'en': 'per kg', 'qu_an': 'kg', 'qu_sur': 'kg', 'ay': 'kg'},
    's_costo': {'es': 'Costo', 'en': 'Cost', 'qu_an': 'Qullqi', 'qu_sur': 'Qullqi', 'ay': 'Qullqi'},
    's_siembra': {'es': 'Siembra', 'en': 'Planting', 'qu_an': 'Tarpuy', 'qu_sur': 'Tarpuy', 'ay': 'Yapuchaña'},
    's_cosecha': {'es': 'Cosecha', 'en': 'Harvest', 'qu_an': 'Allay', 'qu_sur': 'Pallay', 'ay': 'Apthapi'},
    's_ahora': {'es': 'Ahora', 'en': 'Now', 'qu_an': 'Kanan', 'qu_sur': 'Kunan', 'ay': 'Jichha'},
    's_en_mes': {'es': 'En 1 mes', 'en': 'In 1 month', 'qu_an': '1 killapita', 'qu_sur': '1 killamanta', 'ay': '1 phaxsita'},
    's_en_meses': {'es': 'En {n} meses', 'en': 'In {n} months', 'qu_an': '{n} killapita', 'qu_sur': '{n} killamanta', 'ay': '{n} phaxsita'},
    's_merc_alto': {'es': 'Buen precio este año', 'en': 'Good price this year', 'qu_an': 'Alli chani', 'qu_sur': 'Allin chani',
                    'ay': 'Aski chani'},
    's_merc_sobre': {'es': 'Riesgo de que sobre y baje el precio', 'en': 'Risk of oversupply and low prices'},
    's_no_aptos': {'es': 'No se dan bien en tu zona ({m} m): {lista}.', 'en': 'Do not grow well in your area ({m} m): {lista}.'},
    's_nota': {'es': ('Estimado con precios y costos de referencia del MIDAGRI y fuentes regionales, no con el precio del día. '
                      'La ganancia real cambia con el clima, las plagas y el mercado.'),
               'en': 'Estimated with reference prices and costs (MIDAGRI and regional sources), not today’s price. Real profit varies with weather, pests and market.'},
    's_preguntar': {'es': 'Pregúntale a Kusi por qué', 'en': 'Ask Kusi why', 'qu_an': 'Kusita tapuy', 'qu_sur': 'Kusita tapuy',
                    'ay': 'Kusir jiskt’am'},
    's_q': {'es': '¿Qué me conviene sembrar en mi parcela y por qué?', 'en': 'What should I plant on my plot, and why?',
            'qu_an': '¿Imatataq tarpushaq allpaaman?', 'qu_sur': '¿Imatataq tarpusaq allpaypi?', 'ay': '¿Kunsa yapuchañajaxa?'},
    'k_q_siembra': {'es': '¿Qué siembro?', 'en': 'What should I plant?', 'qu_an': '¿Imata tarpushaq?', 'qu_sur': '¿Imata tarpusaq?',
                    'ay': '¿Kuns yapuchä?'},
    'k_siembra_local': {'es': 'Con lo que sé de tu parcela: **{titulo}**. {lineas}', 'en': 'From what I know of your plot: **{titulo}**. {lineas}'},

    # ------------------------------------------------------------------ venta directa (mercado)
    'v_titulo': {'es': 'Vende directo a compradores', 'en': 'Sell directly to buyers', 'qu_an': 'Rantiqkunaman rantikuy',
                 'qu_sur': 'Rantiqkunaman rantikuy', 'ay': 'Alirinakar aljaña'},
    'v_sub': {'es': 'Al por mayor, por tonelada. El comprador te escribe por WhatsApp, sin intermediarios.',
              'en': 'Wholesale, by the tonne. Buyers message you on WhatsApp, no middlemen.'},
    'v_publicar': {'es': 'Publicar mi cosecha', 'en': 'Post my harvest', 'qu_an': 'Allaanniita churay', 'qu_sur': 'Pallayniyta churay',
                   'ay': 'Apthapijaj uchaña'},
    'v_ofertas': {'es': 'Cosechas a la venta', 'en': 'Harvests for sale', 'qu_an': 'Rantikunapaq', 'qu_sur': 'Rantikunapaq', 'ay': 'Aljañataki'},
    'v_todas': {'es': 'Todas', 'en': 'All', 'qu_an': 'Llapan', 'qu_sur': 'Llapan', 'ay': 'Taqpacha'},
    'v_vacio': {'es': 'Todavía no hay cosechas de este cultivo. ¡Publica la tuya!', 'en': 'No harvests of this crop yet. Post yours!'},
    'v_contactar': {'es': 'Escribir por WhatsApp', 'en': 'Message on WhatsApp', 'qu_an': 'WhatsApp-chaw qillqay', 'qu_sur': 'WhatsApp-pi qillqay',
                    'ay': 'WhatsApp-ana qillqt’am'},
    'v_ejemplo': {'es': 'Ejemplo', 'en': 'Example', 'qu_an': 'Ejemplo', 'qu_sur': 'Ejemplo', 'ay': 'Ejemplo'},
    'v_ejemplo_txt': {'es': 'Oferta de ejemplo para ver cómo funciona: no tiene contacto.', 'en': 'Example offer to show how it works: no contact.'},
    'v_quitar': {'es': 'Quitar mi oferta', 'en': 'Remove my offer', 'qu_an': 'Hurquy', 'qu_sur': 'Hurquy', 'ay': 'Apsuña'},
    'v_tuya': {'es': 'Tu oferta', 'en': 'Your offer', 'qu_an': 'Qampa', 'qu_sur': 'Qampa', 'ay': 'Jumankiwa'},
    'v_por_kg': {'es': 'por kg', 'en': 'per kg', 'qu_an': 'kg', 'qu_sur': 'kg', 'ay': 'kg'},
    'v_por_t': {'es': 'por tonelada', 'en': 'per tonne', 'qu_an': 'tonelada', 'qu_sur': 'tonelada', 'ay': 'tonelada'},
    'v_total': {'es': 'Total', 'en': 'Total', 'qu_an': 'Llapan', 'qu_sur': 'Llapan', 'ay': 'Taqpacha'},
    'v_hace': {'es': 'hace {n} d', 'en': '{n} d ago', 'qu_an': '{n} p', 'qu_sur': '{n} p', 'ay': '{n} u'},
    'v_hoy': {'es': 'hoy', 'en': 'today', 'qu_an': 'kanan', 'qu_sur': 'kunan', 'ay': 'jichhüru'},
    'v_cultivo': {'es': '¿Qué vendes?', 'en': 'What are you selling?', 'qu_an': '¿Imatataq rantikunki?', 'qu_sur': '¿Imatataq rantikunki?',
                  'ay': '¿Kunsa aljäta?'},
    'v_cantidad': {'es': '¿Cuántas toneladas?', 'en': 'How many tonnes?', 'qu_an': '¿Ayka tonelada?', 'qu_sur': '¿Hayk’a tonelada?',
                   'ay': '¿Qhawqha tonelada?'},
    'v_minimo': {'es': 'Mínimo 1 tonelada: es venta al por mayor.', 'en': 'Minimum 1 tonne: wholesale only.'},
    'v_precio': {'es': 'Tu precio por kilo (S/)', 'en': 'Your price per kg (S/)', 'qu_an': 'Kilupa chanin (S/)', 'qu_sur': 'Kilup chanin (S/)',
                 'ay': 'Kilun chanipa (S/)'},
    'v_ref': {'es': 'Precio de referencia al productor: {r} por kg', 'en': 'Reference farm-gate price: {r} per kg'},
    'v_nota': {'es': 'Detalle (variedad, cómo está, cuándo cosechas)', 'en': 'Details (variety, condition, harvest date)'},
    'v_tus_datos': {'es': 'Tus datos para que te contacten', 'en': 'Your contact details', 'qu_an': 'Willakuyniki', 'qu_sur': 'Willakuyniyki',
                    'ay': 'Yatiyawima'},
    'v_nombre': {'es': 'Tu nombre', 'en': 'Your name', 'qu_an': 'Shutiyki', 'qu_sur': 'Sutiyki', 'ay': 'Sutima'},
    'v_wsp': {'es': 'Tu WhatsApp (9 dígitos)', 'en': 'Your WhatsApp (9 digits)', 'qu_an': 'WhatsApp-niki', 'qu_sur': 'WhatsApp-niyki',
              'ay': 'WhatsApp-ama'},
    'v_sin_clave': {'es': 'Sin contraseña: tus datos se guardan solo en este celular.', 'en': 'No password: your details stay on this phone.'},
    'v_enviar': {'es': 'Publicar', 'en': 'Post', 'qu_an': 'Churay', 'qu_sur': 'Churay', 'ay': 'Uchaña'},
    'v_listo': {'es': '¡Listo! Tu cosecha ya está publicada.', 'en': 'Done! Your harvest is posted.', 'qu_an': '¡Listum!', 'qu_sur': '¡Listum!',
                'ay': '¡Wakichatawa!'},
    'v_quitada': {'es': 'Oferta quitada.', 'en': 'Offer removed.'},
    'v_error_wsp': {'es': 'Revisa tu WhatsApp: deben ser 9 dígitos y empezar con 9.', 'en': 'Check your WhatsApp: 9 digits starting with 9.'},
    'v_err_nombre': {'es': 'Escribe tu nombre.', 'en': 'Enter your name.'},
    'v_err_numeros': {'es': 'Revisa la cantidad y el precio.', 'en': 'Check the amount and price.'},
    'v_otro': {'es': 'Otro', 'en': 'Other'},
    'v_otro_ph': {'es': '¿Qué cultivo? Ej. kiwicha, palta', 'en': 'Which crop? e.g. amaranth, avocado'},
    'v_foto': {'es': 'Agregar foto (opcional)', 'en': 'Add a photo (optional)'},
    'v_foto_cambiar': {'es': 'Cambiar foto', 'en': 'Change photo'},
    'v_foto_quitar': {'es': 'Quitar', 'en': 'Remove'},
    'v_err_otro': {'es': 'Escribe qué cultivo vendes.', 'en': 'Write which crop you sell.'},
    'v_err_foto': {'es': 'No pude leer esa foto. Prueba con otra.', 'en': 'I could not read that photo. Try another one.'},
    'v_err_cultivo': {'es': 'Elige qué vendes.', 'en': 'Choose what you sell.'},
    'v_mensaje': {'es': 'Hola {nombre}, vi en WARAY tu oferta de {t} t de {cultivo} a S/ {p} por kg. ¿Sigue disponible?',
                  'en': 'Hi {nombre}, I saw your WARAY offer of {t} t of {cultivo} at S/ {p} per kg. Is it still available?'},
    'v_nota_db': {'es': 'Ofertas de los últimos 45 días. WARAY no cobra comisión ni participa en la venta.',
                  'en': 'Offers from the last 45 days. WARAY charges no fee and is not part of the sale.'},
    'mis_datos': {'es': 'Mis datos para vender', 'en': 'My seller details', 'qu_an': 'Willakuyniki', 'qu_sur': 'Willakuyniyki', 'ay': 'Yatiyawima'},
    'guardar': {'es': 'Guardar', 'en': 'Save', 'qu_an': 'Waqaychay', 'qu_sur': 'Waqaychay', 'ay': 'Imaña'},
    'guardado': {'es': 'Guardado ', 'en': 'Saved ', 'qu_an': 'Waqaychashqa ', 'qu_sur': 'Waqaychasqa ', 'ay': 'Imatawa '},
}

DIAS = {'es': ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom'], 'en': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        'pt': ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom'], 'fr': ['lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.', 'dim.'],
        'zh': ['周一', '周二', '周三', '周四', '周五', '周六', '周日']}


from textos2 import N as _NUEVOS      # noqa: E402
T.update(_NUEVOS)

# --- idiomas extranjeros (archivos aparte) y quechua de Ayacucho (derivado del sureño) ---------------------------------
import re as _re                                                                    # noqa: E402
from textos_pt import D as _PT                                                      # noqa: E402
from textos_fr import D as _FR                                                      # noqa: E402
from textos_zh import D as _ZH                                                      # noqa: E402
for _l, _d in (('pt', _PT), ('fr', _FR), ('zh', _ZH)):
    for _k, _v in _d.items():
        if _k in T:
            T[_k][_l] = _v


def _a_ayacucho(s):
    """El quechua de Ayacucho (Chanka) es muy parecido al de Cusco-Collao pero SIN consonantes aspiradas ni eyectivas:
    ñit’iy -> ñitiy, q’ipi -> qipi, phuyu -> puyu. Se deriva por esas reglas; los hablantes nativos deben revisarlo."""
    s = _re.sub(r"(?<=[ptkqs])[’'](?=\w)|(?<=ch)[’'](?=\w)", '', s)
    return _re.sub(r'(?<=[ptkq])h(?=[aeiu])|(?<=ch)h(?=[aeiu])', '', s)


for _k, _v in T.items():
    if 'qu_sur' in _v:
        _v['qu_ay'] = _a_ayacucho(_v['qu_sur'])


def t(clave, lang='es', **kw):
    """Texto en el idioma pedido; si falta la traducción, en español."""
    d = T.get(clave, {})
    txt = d.get(lang) or d.get('es') or clave
    return txt.format(**kw) if kw else txt


def nivel_txt(nombre_es, lang):
    clave = {'Bajo': 'nv_bajo', 'Moderado': 'nv_moderado', 'Alto': 'nv_alto', 'Muy alto': 'nv_muy_alto', 'Extremo': 'nv_extremo'}
    return t(clave.get(nombre_es, 'nv_bajo'), lang)


def hora_txt(h, lang='es'):
    h = int(h) % 24
    if lang == 'en':
        return f'{(h % 12) or 12} {"am" if h < 12 else "pm"}'
    if lang in ('pt', 'fr'):
        return f'{h:02d}:00'
    if lang == 'zh':
        return f'{h}点'
    return f'{(h % 12) or 12} {"a. m." if h < 12 else "p. m."}'


def tramo_txt(tr, lang='es'):
    """'6 – 9 a. m.' si ambas horas están en la misma mitad del día; si no, '11 a. m. – 6 p. m.'."""
    a, b = int(tr[0]) % 24, int(tr[1]) % 24
    if lang in ('pt', 'fr', 'zh'):
        return f'{hora_txt(a, lang)} – {hora_txt(b, lang)}'
    if (a < 12) == (b < 12) and b != 0:
        return f"{(a % 12) or 12} – {hora_txt(b, lang)}"
    return f'{hora_txt(a, lang)} – {hora_txt(b, lang)}'


def fecha_txt(f, lang='es'):
    dias = DIAS.get(lang, DIAS['es'])
    return f'{dias[f.weekday()]} {f.day:02d}/{f.month:02d}'
