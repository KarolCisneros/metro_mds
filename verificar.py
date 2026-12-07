"""
Análisis de las matrices simuladas (asimétricas):
  1. Tiempos de referencia en ambos sentidos.
  2. Descomposición D = S + K  (S simétrica, K antisimétrica).
  3. MDS de S por periodo (no euclidianidad, estrés, comparación con geografía, escala vs forma).
  4. Asimetría: índice por estación y análisis canónico de K (Gower): SVD de K.
  5. Figuras.
Uso: python verificar.py salida
"""
import sys, warnings
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import procrustes
from sklearn.manifold import MDS
warnings.filterwarnings("ignore", category=FutureWarning)

out = sys.argv[1] if len(sys.argv) > 1 else "salida"
est = pd.read_csv(f"{out}/estaciones.csv").set_index("estacion")
PER = ["pico_am", "valle", "pico_pm"]
D = {p: pd.read_csv(f"{out}/D_{p}_media.csv", index_col=0).values for p in PER}
n = len(est)

COL = {"1": "#E5007E", "2": "#0072BC", "3": "#AF9800", "4": "#6FB6AE", "5": "#FDD200",
       "6": "#E2231A", "7": "#E87511", "8": "#00923F", "9": "#5B352E", "A": "#9E1A81",
       "B": "#9B9B9B", "12": "#B99E51"}
col = [COL[l.split("|")[0]] for l in est.lineas]
hubs = est.index[est.n_lineas >= 3]

# ------------------------------------------------------------ 1. tiempos de referencia
pares = [("La Paz", "Zócalo/Tenochtitlan"), ("Indios Verdes", "Hidalgo"), ("Ciudad Azteca", "Buenavista"),
         ("Constitución de 1917", "Bellas Artes"), ("Tláhuac", "Mixcoac"), ("Cuatro Caminos", "Tasqueña"),
         ("Observatorio", "Pantitlán")]
k = {s: i for i, s in enumerate(est.index)}
filas = []
for a, b in pares:
    fila = {"par": f"{a} -> {b}"}
    for p in PER:
        fila[f"{p} ida"] = D[p][k[a], k[b]]; fila[f"{p} regreso"] = D[p][k[b], k[a]]
    filas.append(fila)
print("Tiempo medio (min), ida = periferia/primera -> segunda:")
print(pd.DataFrame(filas).set_index("par").round(1).to_string(), "\n")

# ------------------------------------------------------------ 2. D = S + K
S = {p: (D[p] + D[p].T) / 2 for p in PER}
K = {p: (D[p] - D[p].T) / 2 for p in PER}

# ------------------------------------------------------------ 3. MDS de S
def eta_no_euclid(M):
    J = np.eye(len(M)) - 1 / len(M)
    lam = np.linalg.eigvalsh(-0.5 * J @ (M ** 2) @ J)
    return np.abs(lam[lam < 0]).sum() / np.abs(lam).sum()

def procrustes_escala(A, B):
    """Rota/refleja B hacia A. Devuelve B alineada sin escala, con escala, factor y disparidad con escala."""
    A0, B0 = A - A.mean(0), B - B.mean(0)
    U, Sv, Vt = np.linalg.svd(B0.T @ A0); Rm = U @ Vt
    s = Sv.sum() / (B0 ** 2).sum()
    Bs = s * B0 @ Rm
    return B0 @ Rm, Bs, 1 / s, ((Bs - A0) ** 2).sum() / (A0 ** 2).sum()

ref = est[["x_km", "y_km"]].values
iu = np.triu_indices(len(est), 1)

def mds_clasico(M, k=2):
    """Torgerson–Gower: doble centrado y los k eigenvalores positivos más grandes."""
    J = np.eye(len(M)) - 1 / len(M)
    lam, V = np.linalg.eigh(-0.5 * J @ (M ** 2) @ J)
    orden = np.argsort(lam)[::-1]; lam, V = lam[orden], V[:, orden]
    X = V[:, :k] * np.sqrt(np.maximum(lam[:k], 0))
    return X, lam[:k].sum() / np.abs(lam).sum()

def stress1(M, X):
    d = np.linalg.norm(X[:, None] - X[None], axis=-1)
    return np.sqrt(((M[iu] - d[iu]) ** 2).sum() / (M[iu] ** 2).sum())

X, Xc, res = {}, {}, []
for p in PER:
    M = S[p]
    Xc[p], var2 = mds_clasico(M)
    # SMACOF arrancando desde la solución clásica (determinista, sin depender de la semilla)
    X[p] = MDS(n_components=2, dissimilarity="precomputed", n_init=1, max_iter=500,
               random_state=0).fit(M, init=Xc[p]).embedding_
    _, _, disp_geo = procrustes(ref, X[p])
    res.append(dict(periodo=p, S_media=M[iu].mean(),
                    asimetria=np.linalg.norm(K[p]) / np.linalg.norm(D[p]),
                    eta_neg=eta_no_euclid(M),
                    stress1_smacof=stress1(M, X[p]), stress1_clasico=stress1(M, Xc[p]),
                    varianza_clasico_2d=var2,
                    procrustes_vs_geografia=disp_geo))
print("Parte simétrica S y tamaño de la asimetría:")
print(pd.DataFrame(res).set_index("periodo").round(4).to_string(), "\n")

Y = {}
print("Pico vs valle (MDS de S): escala y forma")
for p in PER:
    Y[p], _, fac, disp = procrustes_escala(X["valle"], X[p])
    if p != "valle":
        print(f"  {p}: factor de escala {fac:.3f}, disparidad tras quitar escala {disp:.4f}")
_, _, fac, disp = procrustes_escala(X["pico_am"], X["pico_pm"])
print(f"  pico_pm vs pico_am: factor {fac:.3f}, disparidad tras escala {disp:.5f}")
for p in PER:
    _, _, fac, disp = procrustes_escala(X[p], Xc[p])
    print(f"  {p}: MDS clásico vs SMACOF: factor {fac:.3f} (clásico más chico si > 1), disparidad tras escala {disp:.4f}")
print()

# ------------------------------------------------------------ 4. asimetría
# índice por estación: a_i = media_j K_ij  (> 0: salir de i tarda más que llegar a i)
indice = pd.DataFrame({p: K[p].mean(1) for p in PER}, index=est.index)
print("Índice de asimetría por estación (min): salir - llegar, promedio sobre destinos")
for p in ["pico_am", "pico_pm"]:
    s_ = indice[p].sort_values()
    print(f"  {p}  salir cuesta más: " + ", ".join(f"{a} ({v:+.2f})" for a, v in s_.tail(5)[::-1].items()))
    print(f"  {p}  llegar cuesta más: " + ", ".join(f"{a} ({v:+.2f})" for a, v in s_.head(5).items()))
r_c = np.corrcoef(indice.pico_am, est.r_centro_km)[0, 1]
r_amp = np.corrcoef(K["pico_am"][iu], K["pico_pm"][iu])[0, 1]
print(f"  corr(índice AM, distancia al centro) = {r_c:+.3f}")
print(f"  corr(K_AM, K_PM) sobre todos los pares = {r_amp:+.3f}  (-1 = asimetría exactamente invertida)")
# ¿La asimetría es un "potencial"? K_ij ≈ g_i - g_j; por mínimos cuadrados g_i = media_j K_ij
for p in PER:
    g = K[p].mean(1); Kg = g[:, None] - g[None, :]
    r2 = 1 - ((K[p] - Kg) ** 2).sum() / (K[p] ** 2).sum()
    print(f"  {p}: K ≈ g_i - g_j explica R² = {r2:.3f} de la asimetría")
print()

# Gower: SVD de K; los valores singulares vienen en pares iguales
gower = {}
for p in PER:
    U, sv, Vt = np.linalg.svd(K[p])
    prop = 2 * sv[0] ** 2 / (sv ** 2).sum()
    gower[p] = (np.sqrt(sv[0]) * U[:, :2], prop, sv[:4])
    print(f"Gower {p}: valores singulares {np.round(sv[:4], 2)}; el primer par explica {prop:.1%} de ||K||^2")

# ------------------------------------------------------------ 5. figuras
def etiquetar(a, Z):
    for h in hubs:
        i = est.index.get_loc(h); a.annotate(h, Z[i], fontsize=7)

# 5a. MDS de S: geografía, valle, pico AM, pico PM (alineados a valle, misma escala)
fig, ax = plt.subplots(2, 2, figsize=(14, 14)); ax = ax.ravel()
paneles = [("Geografía (km)", ref), ("MDS de S, valle (min)", Y["valle"]),
           ("MDS de S, pico AM (min); flechas: desde valle", Y["pico_am"]),
           ("MDS de S, pico PM (min); flechas: desde valle", Y["pico_pm"])]
for a, (tit, Z) in zip(ax, paneles):
    a.scatter(Z[:, 0], Z[:, 1], c=col, s=14); a.set_title(tit); etiquetar(a, Z); a.set_aspect("equal")
for a, p in zip(ax[2:], ["pico_am", "pico_pm"]):
    a.quiver(Y["valle"][:, 0], Y["valle"][:, 1], *(Y[p] - Y["valle"]).T,
             angles="xy", scale_units="xy", scale=1, width=0.002, alpha=0.5)
lim = max(np.abs(Y[p]).max() for p in PER) * 1.05
for a in ax[1:]:
    a.set_xlim(-lim, lim); a.set_ylim(-lim, lim)
plt.tight_layout(); plt.savefig(f"{out}/mds_simetrico.png", dpi=130)

# 5b. índice de asimetría por estación sobre el mapa geográfico
vmax = np.abs(indice[["pico_am", "pico_pm"]].values).max()
fig, ax = plt.subplots(1, 3, figsize=(21, 7))
for a, p in zip(ax, PER):
    sc = a.scatter(est.x_km, est.y_km, c=indice[p], cmap="RdBu_r", vmin=-vmax, vmax=vmax,
                   s=30, edgecolor="k", linewidth=0.3)
    a.set_title(f"Índice de asimetría, {p} (min)\nrojo: salir tarda más · azul: llegar tarda más")
    etiquetar(a, ref); a.set_aspect("equal")
fig.colorbar(sc, ax=ax, shrink=0.8, label="media_j K_ij (min)")
plt.savefig(f"{out}/asimetria_mapa.png", dpi=130, bbox_inches="tight")

# 5c. plano canónico de Gower para AM y PM (área del triángulo (0, i, j) proporcional a K_ij)
fig, ax = plt.subplots(1, 2, figsize=(14, 7))
for a, p in zip(ax, ["pico_am", "pico_pm"]):
    Z, prop, _ = gower[p]
    Zc = Z - Z.mean(0); _, _, Vr = np.linalg.svd(Zc, full_matrices=False)
    Z = Z @ Vr.T                       # rotación para que el eje principal quede horizontal (K no cambia)
    if np.corrcoef(Z[:, 0], est.r_centro_km)[0, 1] < 0: Z[:, 0] *= -1
    a.scatter(Z[:, 0], Z[:, 1], c=col, s=16); etiquetar(a, Z)
    a.axhline(0, c="0.7", lw=0.5); a.axvline(0, c="0.7", lw=0.5)
    a.set_title(f"Plano canónico de K (Gower), {p}: {prop:.0%} de la asimetría\n(área del triángulo (0, i, j) proporcional a K_ij)")
plt.tight_layout(); plt.savefig(f"{out}/gower_K.png", dpi=130)
print("figuras:", f"{out}/mds_simetrico.png, {out}/asimetria_mapa.png, {out}/gower_K.png")
