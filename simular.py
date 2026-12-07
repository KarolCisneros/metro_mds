"""
Simulación DIRIGIDA de tiempos de viaje en el Metro CDMX por escenario.

Uso:
    python simular.py --R 300 --seed 2026 --out salida

Un ESCENARIO combina:
    periodo   "pico_am" | "valle" | "pico_pm"   (sentido del flujo phi, demanda del periodo, intervalos)
    demanda   multiplicador global de demanda m (1 = la del periodo)
    lluvia    0 | 1   (reduce la velocidad en tramos de superficie o elevados)
    sigma     {línea: s en [0, 1]}   saturación extra inyectada en esas líneas
    cierres   ["1", ...] líneas cerradas completas y/o [["1", "Tacubaya", "Balderas"], ...] tramos cerrados

Dos modos:
    determinista  pesos = tiempos esperados (sin ruido; incidente como retraso esperado). Es lo que
                  replica la página interactiva.
    estocastico   R réplicas con ruido, incidentes y esperas aleatorias; se guardan media, mediana y sd.

Modelo por arista (c = saturación efectiva del tramo en ese sentido, en [0, 1]):
    tramo a->b:   60*km / (v*(1 - alpha*lluvia*exterior)) * (1 + rho*c)  +  dwell*(1 + kappa*c^2)*hub_a/60
                  (+ ruido multiplicativo e incidente en modo estocástico)
    transbordo (s,l1,d1)->(s,l2,d2):
                  caminata_s*(1 + beta_tr*max(c_nodo1, c_nodo2)^2)  +  H_l2*(1/p - 1/2),
                  p = 1/(1 + kappa_ab*c_nodo2^2)    (probabilidad de abordar el primer tren que llega)
    F_e   = entradas (afluencia ene–jun 2026) de las estaciones de la línea más alejadas del centro que el tramo:
            la gente que vive "más allá" del tramo. En la mañana la mayoría va al centro y en la tarde regresa
            por el mismo camino (la afluencia no registra transbordos, así que no se usa la de las estaciones
            céntricas para el regreso).
    c_e,d = min(1, demanda_periodo*m*f_d*F_e / L_ref),  f = phi (entrante) o 1-phi (saliente),
            luego c <- c + sigma_l*(1 - c) en líneas con saturación inyectada.
    nodo = (estación, línea, sentido de marcha); c_nodo = c del tramo por el que llega el tren a ese andén
            (qué tan lleno llega); 0 si el tren empieza ahí su recorrido en ese sentido.
D[s,t] = camino mínimo dirigido, mínimo sobre líneas de origen y destino; inf si no hay camino.
"""
import argparse, json, os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path

from red_metro import COORDS, LINEAS, CAMINATA_TRANSBORDO_MIN, CAMINATA_DEFAULT_MIN
from interestaciones_stc import INTERESTACION_M, ANDEN_M
from afluencia_estacion_stc import afluencia_por_estacion_linea
from superficie import tipo_por_tramo


def cargar_config(ruta=None):
    ruta = Path(ruta) if ruta else Path(__file__).with_name("config.json")
    return json.load(open(ruta, encoding="utf-8"))


ESCENARIO_BASE = dict(periodo="valle", demanda=1.0, lluvia=0, sigma={}, cierres=[])


def escenario(**kw):
    e = dict(ESCENARIO_BASE); e.update(kw); return e


# ------------------------------------------------------------------ red (no depende del escenario)
def construir_red(cfg):
    estaciones = sorted({s for seq in LINEAS.values() for s in seq})
    lineas_de = {s: sorted(l for l, seq in LINEAS.items() if s in seq) for s in estaciones}
    # nodo = (estación, línea, sentido de marcha): +1 hacia el final de la secuencia de la línea, -1 hacia el inicio
    nodos = [(s, l, d) for s in estaciones for l in lineas_de[s] for d in (1, -1)]   # ordenados por estación
    idx = {n: k for k, n in enumerate(nodos)}
    oficial = {(l, frozenset((a, b))): m for l, rows in INTERESTACION_M.items() for a, b, m in rows}
    km = {(l, a, b): (oficial[(l, frozenset((a, b)))] + ANDEN_M) / 1000
          for l, seq in LINEAS.items() for a, b in zip(seq, seq[1:])}
    tipos = tipo_por_tramo(LINEAS)
    A = afluencia_por_estacion_linea()

    # distancia al centro por la red (km, transbordos = 0)
    ie = {s: i for i, s in enumerate(estaciones)}
    G = csr_matrix(([k for k in km.values()], ([ie[a] for _, a, _ in km], [ie[b] for _, _, b in km])),
                   shape=(len(estaciones),) * 2)
    dc = shortest_path(G, method="D", directed=False, indices=[ie[c] for c in cfg["centro"]]).min(0)
    r = dict(zip(estaciones, dc))

    tramos = []
    for l, seq in LINEAS.items():
        m = int(np.argmin([r[s] for s in seq]))                             # estación más céntrica
        ent = [A[(s, l)] for s in seq]
        for i, (a, b) in enumerate(zip(seq, seq[1:])):
            if i < m:
                arriba = sum(ent[:i + 1]); pares = [(a, b, "entrante"), (b, a, "saliente")]
            else:
                arriba = sum(ent[i + 1:]); pares = [(b, a, "entrante"), (a, b, "saliente")]
            tipo, conf = tipos[(l, a, b)]
            for o, d, sentido in pares:
                marcha = 1 if seq.index(d) > seq.index(o) else -1
                tramos.append(dict(u=idx[(o, l, marcha)], v=idx[(d, l, marcha)], est_u=o, est_v=d, linea=l,
                                   marcha=marcha, sentido=sentido,
                                   km=km[(l, a, b)], F=arriba,
                                   tipo=tipo, exterior=int(tipo != "subterraneo"), confianza=conf,
                                   hub_u=1 + cfg["hub_dwell"] * (len(lineas_de[o]) - 1)))
    tramos = pd.DataFrame(tramos)
    transbordos = pd.DataFrame([dict(u=idx[(s, l1, d1)], v=idx[(s, l2, d2)], est=s, l1=l1, l2=l2,
                                     caminata=CAMINATA_TRANSBORDO_MIN.get(s, CAMINATA_DEFAULT_MIN))
                                for s in estaciones for l1 in lineas_de[s] for l2 in lineas_de[s] if l1 != l2
                                for d1 in (1, -1) for d2 in (1, -1)])
    # carga de referencia: máxima carga direccional sobre todos los periodos (sin demanda)
    L_ref = max(max(P["phi"], 1 - P["phi"]) for P in cfg["periodos"].values()) * tramos.F.max()
    cortes = np.flatnonzero([k == 0 or nodos[k][0] != nodos[k - 1][0] for k in range(len(nodos))])
    return dict(estaciones=estaciones, lineas_de=lineas_de, nodos=nodos, idx=idx, r=r,
                tramos=tramos, transbordos=transbordos, L_ref=float(L_ref), cortes=cortes)


# ------------------------------------------------------------------ pesos por escenario
def tramos_abiertos(red, esc):
    t = red["tramos"]; ab = np.ones(len(t), bool)
    for c in esc.get("cierres", []):
        if isinstance(c, str):
            ab &= t.linea.values != c
        else:
            l, a, b = c; seq = LINEAS[l]; i, j = sorted((seq.index(a), seq.index(b)))
            cerr = {frozenset(p) for p in zip(seq[i:j], seq[i + 1:j + 1])}
            ab &= ~np.array([(li == l) and (frozenset((x, y)) in cerr)
                             for li, x, y in zip(t.linea, t.est_u, t.est_v)])
    return ab


def saturacion(red, esc, cfg):
    t, P = red["tramos"], cfg["periodos"][esc["periodo"]]
    f = np.where(t.sentido == "entrante", P["phi"], 1 - P["phi"])
    c = np.minimum(1.0, P["demanda"] * esc.get("demanda", 1.0) * f * t.F.values / red["L_ref"])
    s = t.linea.map(lambda l: float(esc.get("sigma", {}).get(l, 0.0))).values
    return c + s * (1 - c)


def componentes(red, esc, cfg):
    """Partes deterministas de los pesos: base de tramos, saturación, abiertos, c por nodo, transbordos."""
    t, tb, P, nl = red["tramos"], red["transbordos"], cfg["periodos"][esc["periodo"]], cfg["no_lineal"]
    ab = tramos_abiertos(red, esc)
    c = saturacion(red, esc, cfg)
    alpha = cfg["lluvia"]["alpha"] * float(esc.get("lluvia", 0))
    v = cfg["velocidad_kmh"] * (1 - alpha * t.exterior.values)
    base = (60 * t.km.values / v * (1 + nl["rho_marcha"] * c)
            + cfg["dwell_base_s"] * (1 + nl["kappa_parada"] * c ** 2) * t.hub_u.values / 60)
    n_nodos = len(red["nodos"])
    c_nodo = np.zeros(n_nodos)        # qué tan lleno llega el tren a ese andén = c del tramo que entra en ese sentido
    c_nodo[t.v.values[ab]] = c[ab]    # (0 en el primer andén de un sentido: el tren sale vacío)
    c1, c2 = c_nodo[tb.u.values], c_nodo[tb.v.values]
    caminata = tb.caminata.values * (1 + nl["beta_transbordo"] * np.maximum(c1, c2) ** 2)
    p_ab = 1 / (1 + nl["kappa_abordar"] * c2 ** 2)
    H = tb.l2.map(cfg["headway_pico_min"]).values * P["headway_mult"]
    n_abiertos = pd.Series(ab).groupby(t.linea.values).sum()
    inc_esp = np.where(ab, P["p_inc"] * P["media_inc_min"] / t.linea.map(n_abiertos).clip(lower=1).values, 0)
    return dict(abiertos=ab, c=c, base=base, inc_esp=inc_esp, c_nodo=c_nodo,
                caminata=caminata, p_abordar=p_ab, H=H)


def estaciones_activas(red, esc):
    """Estaciones con al menos un tramo abierto (las demás quedan fuera del análisis)."""
    t, ab = red["tramos"], tramos_abiertos(red, esc)
    nodos_ok = set(t.u.values[ab]) | set(t.v.values[ab])
    return np.array([any(red["idx"][(s, l, d)] in nodos_ok for l in red["lineas_de"][s] for d in (1, -1))
                     for s in red["estaciones"]])


def _distancias(red, pesos_tr, pesos_tb, ab):
    t, tb, n = red["tramos"], red["transbordos"], len(red["nodos"])
    u = np.r_[t.u.values[ab], tb.u.values]; v = np.r_[t.v.values[ab], tb.v.values]
    G = csr_matrix((np.r_[pesos_tr[ab], pesos_tb], (u, v)), shape=(n, n))
    Dn = shortest_path(G, method="D", directed=True)
    A = np.minimum.reduceat(np.minimum.reduceat(Dn, red["cortes"], axis=0), red["cortes"], axis=1)
    np.fill_diagonal(A, 0.0)
    return A


def D_determinista(red, esc, cfg):
    k = componentes(red, esc, cfg)
    w_tr = k["base"] + k["inc_esp"]
    w_tb = k["caminata"] + k["H"] * (1 / k["p_abordar"] - 0.5)
    return _distancias(red, w_tr, w_tb, k["abiertos"])


def D_replica(red, esc, cfg, rng, k=None):
    k = k or componentes(red, esc, cfg)
    t, P = red["tramos"], cfg["periodos"][esc["periodo"]]
    ln = lambda s, size=None: rng.lognormal(-s ** 2 / 2, s, size)            # media 1
    lineas = list(LINEAS)
    eta = dict(zip(lineas, ln(P["sigma_linea"], len(lineas))))
    w_tr = k["base"] * ln(P["sigma_arista"], len(t)) * t.linea.map(eta).values
    for l in lineas:
        cand = np.flatnonzero((t.linea.values == l) & k["abiertos"])
        if len(cand) and rng.random() < P["p_inc"]:
            w_tr[rng.choice(cand)] += rng.exponential(P["media_inc_min"])
    n_tb = len(k["H"])
    espera = rng.uniform(0, k["H"]) + (rng.geometric(k["p_abordar"]) - 1) * k["H"]
    w_tb = k["caminata"] * ln(P["sigma_arista"], n_tb) + espera
    return _distancias(red, w_tr, w_tb, k["abiertos"])


def D_estocastica(red, esc, cfg, R=300, seed=2026):
    rng = np.random.default_rng(seed)
    k = componentes(red, esc, cfg)
    n = len(red["estaciones"])
    reps = np.empty((R, n, n), dtype=np.float32)
    for i in range(R):
        reps[i] = D_replica(red, esc, cfg, rng, k)
    return reps


# ------------------------------------------------------------------ salidas
def guardar_tablas(red, cfg, out):
    os.makedirs(out, exist_ok=True)
    est = red["estaciones"]
    lat0 = np.mean([COORDS[s][0] for s in est]); lon0 = np.mean([COORDS[s][1] for s in est])
    df = pd.DataFrame({"estacion": est, "lat": [COORDS[s][0] for s in est], "lon": [COORDS[s][1] for s in est],
                       "lineas": ["|".join(red["lineas_de"][s]) for s in est],
                       "n_lineas": [len(red["lineas_de"][s]) for s in est],
                       "r_centro_km": [round(red["r"][s], 3) for s in est]})
    df["x_km"] = (df.lon - lon0) * 111.320 * np.cos(np.radians(lat0))
    df["y_km"] = (df.lat - lat0) * 110.574
    df.to_csv(f"{out}/estaciones.csv", index=False)
    t = red["tramos"].copy()
    for p in cfg["periodos"]:
        k = componentes(red, escenario(periodo=p), cfg)
        t[f"saturacion_{p}"] = k["c"].round(4); t[f"t_esperado_{p}"] = (k["base"] + k["inc_esp"]).round(4)
    t.drop(columns=["u", "v"]).to_csv(f"{out}/tramos.csv", index=False)
    return df


def exportar_red_json(red, cfg, ruta, est_df):
    """Datos que necesita la página interactiva (mismo modelo, modo determinista)."""
    t, tb = red["tramos"], red["transbordos"]
    data = dict(
        config=cfg,
        estaciones=[dict(n=s, x=round(float(x), 4), y=round(float(y), 4), l=red["lineas_de"][s], r=round(red["r"][s], 3))
                    for s, x, y in zip(est_df.estacion, est_df.x_km, est_df.y_km)],
        nodos=[[red["estaciones"].index(s), l, d] for s, l, d in red["nodos"]],
        cortes=red["cortes"].tolist(),
        L_ref=red["L_ref"],
        lineas={l: [red["estaciones"].index(s) for s in seq] for l, seq in LINEAS.items()},
        tramos=dict(u=t.u.tolist(), v=t.v.tolist(), linea=t.linea.tolist(),
                    ent=(t.sentido == "entrante").astype(int).tolist(), km=t.km.round(4).tolist(),
                    F=t.F.astype(int).tolist(), ext=t.exterior.tolist(), tipo=t.tipo.tolist(),
                    hub=t.hub_u.round(4).tolist(),
                    par=[[LINEAS[l].index(a), LINEAS[l].index(b)] for l, a, b in zip(t.linea, t.est_u, t.est_v)]),
        transbordos=dict(u=tb.u.tolist(), v=tb.v.tolist(), l2=tb.l2.tolist(), cam=tb.caminata.tolist()),
    )
    json.dump(data, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def resumir(reps, est, nombre, out):
    for etiqueta, M in [("media", reps.mean(0)), ("mediana", np.median(reps, 0)), ("sd", reps.std(0))]:
        pd.DataFrame(M, index=est, columns=est).round(4).to_csv(f"{out}/D_{nombre}_{etiqueta}.csv")


def main(R=300, seed=2026, out="salida", cfg=None):
    cfg = cfg or cargar_config()
    red = construir_red(cfg)
    est_df = guardar_tablas(red, cfg, out)
    exportar_red_json(red, cfg, f"{out}/red.json", est_df)
    json.dump(cfg, open(f"{out}/parametros.json", "w"), ensure_ascii=False, indent=2)
    est = red["estaciones"]
    ss = np.random.SeedSequence(seed)
    for p, sub in zip(cfg["periodos"], ss.spawn(len(cfg["periodos"]))):
        esc = escenario(periodo=p)
        Dd = D_determinista(red, esc, cfg)
        pd.DataFrame(Dd, index=est, columns=est).round(4).to_csv(f"{out}/D_{p}_determinista.csv")
        reps = D_estocastica(red, esc, cfg, R, int(sub.generate_state(1)[0]))
        resumir(reps, est, p, out)
        M = reps.mean(0)
        print(f"{p}: media D = {M.mean():.1f} min (determinista {Dd.mean():.1f}), "
              f"asimetría ||K||/||D|| = {np.linalg.norm(M - M.T) / np.linalg.norm(M) / 2:.4f}")
    return red


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--R", type=int, default=300)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default="salida")
    a = ap.parse_args()
    main(a.R, a.seed, a.out)
