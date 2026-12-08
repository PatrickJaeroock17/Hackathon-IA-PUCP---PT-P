# Datos de la sección "Siembra" (cultivos_peru.csv)

Valores **de referencia** para todo el Perú (costa, valles interandinos, selva y sierra), por hectárea. Los 9 cultivos andinos originales vienen de Áncash; los demás (arroz, maíz amarillo duro, algodón, camote, frijol, cebolla, yuca, plátano, mango, limón, palta, café, cacao, palma aceitera, alfalfa, cañihua, kiwicha, oca, avena forrajera) son **estimaciones de orden de magnitud** hechas con conocimiento general del sector: **hay que validarlos con el SISAP/SIEA del MIDAGRI y las direcciones regionales de agricultura antes de usarlos fuera de la demo**. No son el precio del día: sirven para comparar cultivos
entre sí y dar un rango de ganancia. Antes de usarlos fuera de la demo, actualizarlos con el SISAP / SIEA del MIDAGRI
(precio al productor y rendimiento de Áncash) y con la Dirección Regional de Agricultura de Áncash.

| Columna | Significado |
| --- | --- |
| rend_kg_ha | Rendimiento típico en sierra, kg por hectárea |
| precio_min, precio_max | Precio que recibe el productor, S/ por kg: año de precio bajo y año de precio alto |
| costo_ha | Costo de producción por hectárea (semilla, abono, jornales, cosecha), S/ |
| alt_min, alt_max | Altitud donde el cultivo se da bien, m s. n. m. |
| siembra | Meses típicos de siembra (1 = enero); en frutales y café, de plantación |
| meses_cosecha | Meses desde la siembra hasta la cosecha |
| helada | Qué tanto sufre con la helada recién sembrado: tolerante, media, sensible |
| zonas | Zonas donde se da: `costa`, `valle` (valle interandino 1 000–2 600 m), `selva`, `sierra` (separadas con `\|`) |
| perenne_anios | 0 si se cosecha en una campaña; si es frutal/café/cacao/palma, años hasta la primera cosecha (la ganancia mostrada es por año ya en producción) |
| mercado | Nota de mercado: sobreoferta (riesgo de precio bajo), alto (precios altos este año), estable |

## De dónde salen

- **Papa:** precio al productor que cae hasta S/ 0.40 por kg en años de sobreoferta y costos de hasta S/ 15 000 por ha
  (AgroPerú, revista n.º 44, 2024); escenario ideal cercano a S/ 1 por kg al productor según el MIDAGRI (Agraria.pe, 13/01/2025);
  costo de S/ 10 000 por ha y 15 000 kg/ha en la sierra de Huancavelica (DRA Huancavelica, boletín abril 2024).
  El MIDAGRI recomienda no sembrar papa blanca en la segunda quincena de enero para evitar la sobreoferta de mayo
  (Agraria.pe, 07/01/2025).
- **Maíz amiláceo:** precios al productor de S/ 5.00 a 6.84 por kg y rendimientos de 3 000 a 3 600 kg/ha en Tacna
  (DRA Tacna, Anuario 2024); en la sierra de Áncash el rendimiento y el precio son menores, por eso el rango es conservador.
- **Quinua:** precio al productor de S/ 4.03 a 4.96 (Ayacucho) y de S/ 5.22 a 6.50 (Arequipa) entre 2023 y 2024 (AgroPerú, 2024).
- **Haba, arveja y olluco:** precios mayoristas al alza en noviembre de 2026 por El Niño: olluco de S/ 1.78 a 4.83 por kg,
  haba grano verde S/ 2.43 y arveja verde S/ 8.63 (MIDAGRI, citado por América TV e Infobae, noviembre 2026).
  Al productor el precio es menor que en el mercado mayorista.
- **Tarwi:** precio de hasta S/ 500 por saco en la última campaña (AgroPerú, Voces del Campo n.º 61, 2025).
- **Calendario:** la campaña agrícola de Áncash va de agosto a julio (BCRP, Síntesis Áncash, diciembre 2024); la siembra
  grande de la sierra es de septiembre a diciembre, con las lluvias.
- **Trigo, cebada, costos de los granos y altitudes:** referencias agronómicas generales para la sierra peruana.
  Son los valores con mayor incertidumbre de la tabla.

## Lugares y distritos del Perú
- `distritos.csv`: 1 874 distritos con ubigeo, provincia, departamento, latitud, longitud y altitud de su capital (INEI), tomados del conjunto
  abierto `ubigeo-peru-aumentado` (J. M. Castagnetto, GitHub). Las tildes se recuperan solo donde el nombre coincide con el de la capital;
  la búsqueda ignora tildes.

## Plan del turista y emergencias
- Nubes, lluvia, índice UV, viento, temperatura y hora de amanecer y atardecer: Open-Meteo (pronóstico general; ver `app/extras.py`). No salen del modelo de IA de 3 km.
- Números de emergencia: Policía 105, SAMU 106, Bomberos 116 y Defensa Civil 115 (gob.pe, "Teléfonos de emergencia"). El Perú prepara un 911 unificado: conviene revisarlos antes de publicar.
- Altitudes y duraciones de las rutas: valores aproximados de referencia, para orientar; confirma con un guía local.

## Zona de cada distrito

`peru.zonas(lat, lon, altitud)` clasifica la parcela con la altitud del pronóstico (DEM de Open-Meteo o del modelo) y el departamento del distrito
más cercano (`datos/distritos.csv`, INEI): ≥ 2 000 m = sierra; en departamentos de costa, < 1 000 m = costa y 1 000–2 000 m = valle; en la selva
(Loreto, Ucayali, Madre de Dios, San Martín, Amazonas) y en cualquier otro departamento por debajo de 1 500 m = selva; entre 1 500 y 2 000 m = valle/selva alta.
Es una regla simple: en bordes (p. ej. costa norte con bosque seco o la ceja de selva) conviene afinarla con la zonificación agroecológica del MIDAGRI.
