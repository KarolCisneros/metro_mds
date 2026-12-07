"""
Afluencia (entradas registradas) por línea, STC Metro:
https://metro.cdmx.gob.mx/operacion/mas-informacion/afluencia-de-estacion-por-linea
(consultado 2026-12-01). Totales por línea de cada trimestre, tal como aparecen en la página.
Nota: cuenta entradas a la red por estación; los transbordos gratuitos no se registran.
"""
AFLUENCIA_TOTAL = {
    "2026T1": {"1": 39388390, "2": 48101666, "3": 42238768, "4": 5963031, "5": 13689047,
               "6": 9222913, "7": 20043831, "8": 28669523, "9": 21217526, "A": 19358595,
               "B": 29374834, "12": 29575524},
    "2026T2": {"1": 41411924, "2": 43577055, "3": 40711088, "4": 5931618, "5": 13640653,
               "6": 9106959, "7": 20616031, "8": 28872124, "9": 22070008, "A": 19861214,
               "B": 30322499, "12": 29800634},
    "2025":   {"1": 117915537, "2": 214618130, "3": 173346316, "4": 24744351, "5": 56152815,
               "6": 38507505, "7": 88129419, "8": 116828306, "9": 93742523, "A": 76200306,
               "B": 123965870, "12": 117431246},
}
GRAN_TOTAL = {"2026T1": 306843648, "2026T2": 305921807, "2025": 1241582324}
