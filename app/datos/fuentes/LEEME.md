# Fuente china para el PDF

`NotoSansSC-Regular-subset.ttf` y `NotoSansSC-Bold-subset.ttf`: subconjunto (≈1 000 caracteres: los textos de `textos_zh.py`, nombres de cultivos y latín)
de **Noto Sans CJK SC** (Google / Adobe), licencia SIL Open Font License 1.1. Se incrusta en el PDF del boletín cuando el idioma es chino,
para que se vea igual en cualquier computadora. Si añades textos en chino con caracteres nuevos, regenera el subconjunto (pyftsubset) o el PDF usará
la fuente asiática estándar del lector de PDF.
