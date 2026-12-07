"""
Tipo de trazo por tramo (subterráneo / superficie / elevado), usado por el factor lluvia.

Fuentes:
- Longitud por nivel y línea, STC Metro citado por ADN40:
  https://www.adn40.mx/ciudad/cuanto-mide-el-metro-la-cdmx  (LONGITUD_NIVEL_STC)
- Número de estaciones por tipo y línea: https://mapa-metro.com/es/mexico/cdmx/
- Línea 1: la parte de pasajeros es totalmente subterránea:
  https://mexicocity.cdmx.gob.mx/tag/metro-line-1/page/2/?lang=es

La asignación tramo por tramo es NUESTRA: se eligieron los tramos de forma que (i) el número de
estaciones de cada tipo coincida con los conteos y (ii) la suma de interestaciones quede por debajo
y cerca de la longitud publicada (que incluye andenes y vías de maniobra). Por verificar.
Tramos no listados = subterráneos.
"""

# (línea, estación inicial, estación final, tipo, confianza): todos los tramos consecutivos entre
# ambas estaciones (en el orden de LINEAS) reciben ese tipo.
TRAMOS_EXTERIORES = [
    ("2", "Cuatro Caminos", "Tacuba", "superficie", "media"),
    ("2", "Viaducto", "Tasqueña", "superficie", "media"),
    ("3", "Indios Verdes", "Deportivo 18 de Marzo", "superficie", "media"),
    ("3", "Miguel Ángel de Quevedo", "Universidad", "superficie", "media"),
    ("4", "Martín Carrera", "Santa Anita", "elevado", "alta"),
    ("5", "Pantitlán", "Misterios", "superficie", "alta"),
    ("5", "Misterios", "La Raza", "superficie", "media"),
    ("6", "El Rosario", "Tezozómoc", "superficie", "media"),
    ("8", "Atlalilco", "Constitución de 1917", "superficie", "media"),
    ("9", "Mixiuhca", "Pantitlán", "elevado", "alta"),
    ("A", "Agrícola Oriental", "La Paz", "superficie", "alta"),
    ("B", "Morelos", "Oceanía", "elevado", "alta"),
    ("B", "Oceanía", "Ciudad Azteca", "superficie", "alta"),
    ("12", "Atlalilco", "Tlaltenco", "elevado", "alta"),
    ("12", "Tlaltenco", "Tláhuac", "superficie", "alta"),
]

# Longitud por nivel publicada (m): subterráneo, superficial, elevado (incluye maniobras)
LONGITUD_NIVEL_STC = {
    "1": (16786, 916, 0), "2": (12550, 9456, 0), "3": (18145, 4449, 0), "4": (0, 1312, 9435),
    "5": (4951, 10724, 0), "6": (11858, 1146, 0), "7": (17754, 646, 0), "8": (14301, 5073, 0),
    "9": (9531, 0, 4931), "A": (2041, 15151, 0), "B": (5380, 12680, 4185), "12": (11400, 1700, 11533),
}
# Nota: para la línea 4 la fuente imprime "1.3412" como superficial; se interpreta como ~1,312 m.


def tipo_por_tramo(LINEAS):
    """{(línea, a, b): (tipo, confianza)} para todos los pares consecutivos, en ambos órdenes."""
    tipos = {}
    for l, seq in LINEAS.items():
        for a, b in zip(seq, seq[1:]):
            tipos[(l, a, b)] = tipos[(l, b, a)] = ("subterraneo", "alta")
    for l, ini, fin, tipo, conf in TRAMOS_EXTERIORES:
        seq = LINEAS[l]
        i, j = sorted((seq.index(ini), seq.index(fin)))
        for a, b in zip(seq[i:j], seq[i + 1:j + 1]):
            tipos[(l, a, b)] = tipos[(l, b, a)] = (tipo, conf)
    return tipos
