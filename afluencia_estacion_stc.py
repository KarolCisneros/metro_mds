"""
Afluencia (entradas registradas) por estación y línea, enero–junio 2026 (suma de los
trimestres ene–mar y abr–jun). Fuente: STC Metro,
https://metro.cdmx.gob.mx/operacion/mas-informacion/afluencia-de-estacion-por-linea
(consultado 2026-12-01). Nombres tal como aparecen en la página; NOMBRE_STC los
traduce a los nombres de red_metro.py. Los transbordos gratuitos no se registran.
"""
AFLUENCIA_EST_2026H1 = {
    "1": {"Pantitlán": 6113536, "Zaragoza": 4533630, "Gómez Farías": 3758029, "Blvd. Puerto Aéreo": 3074170,
          "Balbuena": 1417778, "Moctezuma": 3158433, "San Lázaro": 3810787, "Candelaria": 3027380,
          "Merced": 6230437, "Pino Suárez": 4720574, "Isabel la Católica": 2850459, "Salto del Agua": 2442210,
          "Balderas": 2834288, "Cuauhtémoc": 2532236, "Insurgentes": 6908712, "Sevilla": 4041743,
          "Chapultepec": 7618306, "Juanacatlán": 1041812, "Tacubaya": 3597135, "Observatorio": 7088659},
    "2": {"Cuatro Caminos": 16450702, "Panteones": 1725366, "Tacuba": 5028396, "Cuitláhuac": 2183990,
          "Popotla": 1345447, "Colegio Militar": 2216142, "Normal": 4469687, "San Cosme": 3069461,
          "Revolución": 4341552, "Hidalgo": 3276681, "Bellas Artes": 3406556, "Allende": 4418706,
          "Zócalo": 4740631, "Pino Suárez": 4924191, "San Antonio Abad": 1371206, "Chabacano": 3281801,
          "Viaducto": 2239463, "Xola": 3088026, "Villa de Cortés": 2657841, "Nativitas": 2188591,
          "Portales": 2127471, "Ermita": 2041691, "General Anaya": 3041871, "Tasqueña": 8043252},
    "3": {"Indios Verdes": 14743513, "Deptvo. 18 de Marzo": 4308447, "Potrero": 2180907, "La Raza": 4784189,
          "Tlatelolco": 2558763, "Guerrero": 1253079, "Hidalgo": 2949033, "Juárez": 2261903,
          "Balderas": 1382630, "Niños Héroes/PJCDMX": 3024366, "Hospital General": 2805012,
          "Centro Médico": 2715523, "Etiopía/Plaza de la Trans.": 3820184, "Eugenia": 2041210,
          "División del Norte": 2270421, "Zapata": 2605424, "Coyoacán": 4287519,
          "Viveros/Derechos Humanos": 2921219, "Miguel A. de Quevedo": 5161808, "Copilco": 5798450,
          "Universidad": 9076256},
    "4": {"Santa Anita": 328528, "Jamaica": 1091792, "Fray Servando": 1248032, "Candelaria": 1315070,
          "Morelos": 1099264, "Canal del Norte": 1071720, "Consulado": 578625, "Bondojito": 916257,
          "Talismán": 535976, "Martín Carrera": 3709385},
    "5": {"Politécnico": 4288865, "Inst. del Petróleo": 876924, "Autobuses del Norte": 3124764,
          "La Raza": 1438174, "Misterios": 1183842, "Valle Gómez": 686514, "Consulado": 726613,
          "Eduardo Molina": 1059936, "Aragón": 1105936, "Oceanía": 1319088, "Terminal Aérea": 2812810,
          "Hangares": 763757, "Pantitlán": 7942477},
    "6": {"El Rosario": 2384829, "Tezozómoc": 893760, "Azcapotzalco": 1194899, "Ferrería/Arena CDMX": 3263977,
          "Norte 45": 916579, "Vallejo": 1138453, "Inst. del Petróleo": 459032, "Lindavista": 2498111,
          "Deptvo. 18 de Marzo": 223208, "La Villa-Basilica": 1758000, "Martín Carrera": 3599024},
    "7": {"El Rosario": 4689158, "Aquiles Serdán": 2055906, "Camarones": 2189364, "Refinería": 1564283,
          "Tacuba": 1308789, "San Joaquín": 4511004, "Polanco": 7200074, "Auditorio": 1006647,
          "Constituyentes": 2419056, "Tacubaya": 1006069, "San Pedro los Pinos": 1903623,
          "San Antonio": 1916617, "Mixcoac": 2950135, "Barranca del Muerto": 5939137},
    "8": {"Garibaldi/Lagunilla": 2657244, "Bellas Artes": 2781846, "San Juan Letrán": 3746404,
          "Salto del Agua": 2248777, "Doctores": 1695488, "Obrera": 1916926, "Chabacano": 834811,
          "La Viga": 1142529, "Santa Anita": 700948, "Coyuya": 4247464, "Iztacalco": 2643403,
          "Apatlaco": 1921626, "Aculco": 1383688, "Escuadrón 201": 3306273, "Atlalilco": 2275554,
          "Iztapalapa": 1742807, "Cerro de la Estrella": 1771660, "U A M  I": 3760193,
          "Constitución de 1917": 16764006},
    "9": {"Pantitlán": 8103311, "Puebla": 4275923, "Ciudad Deportiva": 1164393, "Velódromo": 1376154,
          "Mixiuhca": 3440087, "Jamaica": 1880568, "Chabacano": 1964335, "Lázaro Cárdenas": 1972753,
          "Centro Médico": 2313215, "Chilpancingo": 6212024, "Patriotismo": 2697101, "Tacubaya": 7887670},
    "12": {"Tláhuac": 9604792, "Tlaltenco": 876545, "Zapotitlán": 2162181, "Nopalera": 4035664,
           "Olivos": 2652094, "Tezonco": 3766472, "Periférico Oriente": 5573835, "Calle 11": 2172774,
           "Lomas Estrella": 1676835, "San Andrés Tomatlán": 1802950, "Culhuacán": 2822705,
           "Atlalilco": 2099035, "Mexicaltzingo": 2652777, "Ermita": 1482881, "Eje Central": 2018368,
           "Parque de los Venados": 1751669, "Zapata": 2185139, "20 de Noviembre": 1701406,
           "Insurgentes Sur": 5747681, "Mixcoac": 2590355},
    "A": {"Pantitlán": 5254542, "Agrícola Oriental": 1814427, "Canal de San Juan": 1949588,
          "Tepalcates": 4100802, "Guelatao": 3242263, "Peñón Viejo": 2107901, "Acatitla": 2536038,
          "Santa Marta": 7143521, "Los Reyes": 3595717, "La Paz": 7475010},
    "B": {"Buenavista": 8415849, "Guerrero": 1050911, "Garibaldi/Lagunilla": 1053147, "Lagunilla": 2993491,
          "Tepito": 3042376, "Morelos": 760725, "San Lázaro": 2389196, "Ricardo Flores Magón": 921118,
          "Romero Rubio": 2402877, "Oceanía": 1280247, "Deportivo Oceanía": 2002353,
          "Bosque de Aragón": 888096, "Villa de Aragón": 2168724, "Nezahualcóyotl": 3282861,
          "Impulsora": 3518110, "Río de los Remedios": 2614573, "Múzquiz": 4249000, "Ecatepec": 3753063,
          "Olímpica": 2484364, "Plaza Aragón": 2814276, "Ciudad Azteca": 7611976},
}

NOMBRE_STC = {
    "Blvd. Puerto Aéreo": "Boulevard Puerto Aéreo", "Zócalo": "Zócalo/Tenochtitlan",
    "Deptvo. 18 de Marzo": "Deportivo 18 de Marzo", "Niños Héroes/PJCDMX": "Niños Héroes",
    "Etiopía/Plaza de la Trans.": "Etiopía/Plaza de la Transparencia",
    "Miguel A. de Quevedo": "Miguel Ángel de Quevedo", "Inst. del Petróleo": "Instituto del Petróleo",
    "Azcapotzalco": "UAM-Azcapotzalco", "Ferrería/Arena CDMX": "Ferrería/Arena Ciudad de México",
    "La Villa-Basilica": "La Villa-Basílica", "San Juan Letrán": "San Juan de Letrán",
    "San Pedro los Pinos": "San Pedro de los Pinos", "U A M  I": "UAM-I",
    "20 de Noviembre": "Hospital 20 de Noviembre",
}

# Total por línea publicado (ene–jun 2026), para validar la transcripción
TOTAL_LINEA_2026H1 = {"1": 80800314, "2": 91678721, "3": 82949856, "4": 11894649, "5": 27329700,
                      "6": 18329872, "7": 40659862, "8": 57541647, "9": 43287534, "12": 59376158,
                      "A": 39219809, "B": 59697333}


def afluencia_por_estacion_linea():
    """{(estacion, linea): entradas ene–jun 2026} con nombres de red_metro.py."""
    return {(NOMBRE_STC.get(n, n), l): v for l, d in AFLUENCIA_EST_2026H1.items() for n, v in d.items()}
