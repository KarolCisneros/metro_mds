/* Motor del mapa MDS del Metro CDMX: mismo modelo determinista que simular.py.
   Uso en el navegador: window.Motor; en Node: require('./motor.js'). */
(function (root) {
  "use strict";

  // ---------------------------------------------------------------- red
  function preparar(red) {
    const T = red.tramos, B = red.transbordos;
    const nT = T.u.length, nB = B.u.length;
    const porLinea = {};
    for (let i = 0; i < nT; i++) (porLinea[T.linea[i]] = porLinea[T.linea[i]] || []).push(i);
    return Object.assign({}, red, { nT, nB, nNodos: red.nodos.length, nEst: red.estaciones.length, porLinea });
  }

  // ¿el tramo i está cerrado por algún cierre del escenario?
  function abiertos(R, esc) {
    const T = R.tramos, ab = new Uint8Array(R.nT).fill(1);
    for (const c of esc.cierres || []) {
      if (typeof c === "string") {
        for (const i of R.porLinea[c] || []) ab[i] = 0;
      } else {
        const [l, a, b] = c, seq = R.lineas[l];
        const ix = x => typeof x === "number" ? x : R.estaciones.findIndex(e => e.n === x);
        const ia = seq.indexOf(ix(a)), ib = seq.indexOf(ix(b));
        const lo = Math.min(ia, ib), hi = Math.max(ia, ib);
        for (const i of R.porLinea[l] || []) {
          const p = T.par[i], m = Math.min(p[0], p[1]), M = Math.max(p[0], p[1]);
          if (m >= lo && M <= hi) ab[i] = 0;
        }
      }
    }
    return ab;
  }

  function componentes(R, esc) {
    const cfg = R.config, P = cfg.periodos[esc.periodo], nl = cfg.no_lineal, T = R.tramos, B = R.transbordos;
    const ab = abiertos(R, esc);
    const dem = P.demanda * (esc.demanda == null ? 1 : esc.demanda);
    const alpha = cfg.lluvia.alpha * (esc.lluvia ? 1 : 0);
    const sigma = esc.sigma || {};
    const c = new Float64Array(R.nT), base = new Float64Array(R.nT), inc = new Float64Array(R.nT);
    const nAb = {};
    for (let i = 0; i < R.nT; i++) if (ab[i]) nAb[T.linea[i]] = (nAb[T.linea[i]] || 0) + 1;
    for (let i = 0; i < R.nT; i++) {
      const f = T.ent[i] ? P.phi : 1 - P.phi;
      let ci = Math.min(1, dem * f * T.F[i] / R.L_ref);
      const s = +(sigma[T.linea[i]] || 0);
      ci = ci + s * (1 - ci);
      c[i] = ci;
      const v = cfg.velocidad_kmh * (1 - alpha * T.ext[i]);
      base[i] = 60 * T.km[i] / v * (1 + nl.rho_marcha * ci)
              + cfg.dwell_base_s * (1 + nl.kappa_parada * ci * ci) * T.hub[i] / 60;
      inc[i] = ab[i] ? P.p_inc * P.media_inc_min / Math.max(1, nAb[T.linea[i]] || 0) : 0;
    }
    const cNodo = new Float64Array(R.nNodos);          // qué tan lleno llega el tren a ese andén
    for (let i = 0; i < R.nT; i++) if (ab[i]) cNodo[T.v[i]] = c[i];
    const cam = new Float64Array(R.nB), pAb = new Float64Array(R.nB), H = new Float64Array(R.nB);
    for (let k = 0; k < R.nB; k++) {
      const c1 = cNodo[B.u[k]], c2 = cNodo[B.v[k]], mx = Math.max(c1, c2);
      cam[k] = B.cam[k] * (1 + nl.beta_transbordo * mx * mx);
      pAb[k] = 1 / (1 + nl.kappa_abordar * c2 * c2);
      H[k] = cfg.headway_pico_min[B.l2[k]] * P.headway_mult;
    }
    return { ab, c, base, inc, cNodo, cam, pAb, H };
  }

  // ---------------------------------------------------------------- Dijkstra (todos los pares)
  function caminosMinimos(n, u, v, w) {
    const head = new Int32Array(n).fill(-1), next = new Int32Array(u.length);
    for (let e = 0; e < u.length; e++) { next[e] = head[u[e]]; head[u[e]] = e; }
    const D = new Float64Array(n * n).fill(Infinity);
    const heapN = new Int32Array(u.length + n), heapD = new Float64Array(u.length + n);
    for (let s = 0; s < n; s++) {
      const off = s * n; D[off + s] = 0;
      let sz = 0;
      const push = (node, d) => {
        let i = sz++; heapN[i] = node; heapD[i] = d;
        while (i > 0) { const p = (i - 1) >> 1; if (heapD[p] <= heapD[i]) break;
          [heapN[p], heapN[i]] = [heapN[i], heapN[p]]; [heapD[p], heapD[i]] = [heapD[i], heapD[p]]; i = p; }
      };
      const pop = () => {
        const node = heapN[0], d = heapD[0]; sz--;
        if (sz > 0) { heapN[0] = heapN[sz]; heapD[0] = heapD[sz]; let i = 0;
          for (;;) { const l = 2 * i + 1, r = l + 1; let m = i;
            if (l < sz && heapD[l] < heapD[m]) m = l; if (r < sz && heapD[r] < heapD[m]) m = r;
            if (m === i) break; [heapN[m], heapN[i]] = [heapN[i], heapN[m]]; [heapD[m], heapD[i]] = [heapD[i], heapD[m]]; i = m; } }
        return [node, d];
      };
      push(s, 0);
      while (sz > 0) {
        const [x, d] = pop();
        if (d > D[off + x]) continue;
        for (let e = head[x]; e !== -1; e = next[e]) {
          const y = v[e], nd = d + w[e];
          if (nd < D[off + y]) { D[off + y] = nd; push(y, nd); }
        }
      }
    }
    return D;
  }

  // matriz de estaciones (fila = origen, columna = destino), mínimo sobre los nodos de cada estación
  function colapsar(R, Dn) {
    const n = R.nNodos, m = R.nEst, cortes = R.cortes.concat([n]);
    const D = new Float64Array(m * m);
    for (let a = 0; a < m; a++) for (let b = 0; b < m; b++) {
      if (a === b) { D[a * m + b] = 0; continue; }
      let best = Infinity;
      for (let i = cortes[a]; i < cortes[a + 1]; i++) for (let j = cortes[b]; j < cortes[b + 1]; j++) {
        const x = Dn[i * n + j]; if (x < best) best = x;
      }
      D[a * m + b] = best;
    }
    return D;
  }

  function matrizTiempos(R, esc) {
    const k = componentes(R, esc), T = R.tramos, B = R.transbordos;
    const u = [], v = [], w = [];
    for (let i = 0; i < R.nT; i++) if (k.ab[i]) { u.push(T.u[i]); v.push(T.v[i]); w.push(k.base[i] + k.inc[i]); }
    for (let j = 0; j < R.nB; j++) { u.push(B.u[j]); v.push(B.v[j]); w.push(k.cam[j] + k.H[j] * (1 / k.pAb[j] - 0.5)); }
    const D = colapsar(R, caminosMinimos(R.nNodos, Int32Array.from(u), Int32Array.from(v), Float64Array.from(w)));
    // estaciones activas: con al menos un tramo abierto
    const nodoOk = new Uint8Array(R.nNodos);
    for (let i = 0; i < R.nT; i++) if (k.ab[i]) { nodoOk[T.u[i]] = 1; nodoOk[T.v[i]] = 1; }
    const activa = new Uint8Array(R.nEst), cortes = R.cortes.concat([R.nNodos]);
    for (let a = 0; a < R.nEst; a++) for (let i = cortes[a]; i < cortes[a + 1]; i++) if (nodoOk[i]) activa[a] = 1;
    return { D, activa, comp: k };
  }

  // ---------------------------------------------------------------- álgebra
  // Eigen de matriz simétrica (tred2 + tql2, adaptado de JAMA). A: array de filas. Devuelve {d, V} con columnas en V.
  function eigSim(Ain) {
    const n = Ain.length, V = Ain.map(r => Float64Array.from(r)), d = new Float64Array(n), e = new Float64Array(n);
    for (let j = 0; j < n; j++) d[j] = V[n - 1][j];
    for (let i = n - 1; i > 0; i--) {
      let scale = 0, h = 0;
      for (let k = 0; k < i; k++) scale += Math.abs(d[k]);
      if (scale === 0) { e[i] = d[i - 1]; for (let j = 0; j < i; j++) { d[j] = V[i - 1][j]; V[i][j] = 0; V[j][i] = 0; } }
      else {
        for (let k = 0; k < i; k++) { d[k] /= scale; h += d[k] * d[k]; }
        let f = d[i - 1], g = Math.sqrt(h); if (f > 0) g = -g;
        e[i] = scale * g; h -= f * g; d[i - 1] = f - g;
        for (let j = 0; j < i; j++) e[j] = 0;
        for (let j = 0; j < i; j++) {
          f = d[j]; V[j][i] = f; g = e[j] + V[j][j] * f;
          for (let k = j + 1; k <= i - 1; k++) { g += V[k][j] * d[k]; e[k] += V[k][j] * f; }
          e[j] = g;
        }
        f = 0; for (let j = 0; j < i; j++) { e[j] /= h; f += e[j] * d[j]; }
        const hh = f / (h + h);
        for (let j = 0; j < i; j++) e[j] -= hh * d[j];
        for (let j = 0; j < i; j++) { f = d[j]; g = e[j];
          for (let k = j; k <= i - 1; k++) V[k][j] -= (f * e[k] + g * d[k]);
          d[j] = V[i - 1][j]; V[i][j] = 0; }
      }
      d[i] = h;
    }
    for (let i = 0; i < n - 1; i++) {
      V[n - 1][i] = V[i][i]; V[i][i] = 1; const h = d[i + 1];
      if (h !== 0) { for (let k = 0; k <= i; k++) d[k] = V[k][i + 1] / h;
        for (let j = 0; j <= i; j++) { let g = 0; for (let k = 0; k <= i; k++) g += V[k][i + 1] * V[k][j];
          for (let k = 0; k <= i; k++) V[k][j] -= g * d[k]; } }
      for (let k = 0; k <= i; k++) V[k][i + 1] = 0;
    }
    for (let j = 0; j < n; j++) { d[j] = V[n - 1][j]; V[n - 1][j] = 0; }
    V[n - 1][n - 1] = 1; e[0] = 0;
    // tql2
    for (let i = 1; i < n; i++) e[i - 1] = e[i];
    e[n - 1] = 0;
    let f = 0, tst1 = 0; const eps = Math.pow(2, -52);
    for (let l = 0; l < n; l++) {
      tst1 = Math.max(tst1, Math.abs(d[l]) + Math.abs(e[l]));
      let m = l; while (m < n) { if (Math.abs(e[m]) <= eps * tst1) break; m++; }
      if (m > l) {
        do {
          let g = d[l], p = (d[l + 1] - g) / (2 * e[l]), r = Math.hypot(p, 1); if (p < 0) r = -r;
          d[l] = e[l] / (p + r); d[l + 1] = e[l] * (p + r);
          const dl1 = d[l + 1]; let h = g - d[l];
          for (let i = l + 2; i < n; i++) d[i] -= h;
          f += h; p = d[m];
          let c = 1, c2 = c, c3 = c, el1 = e[l + 1], s = 0, s2 = 0;
          for (let i = m - 1; i >= l; i--) {
            c3 = c2; c2 = c; s2 = s; g = c * e[i]; h = c * p; r = Math.hypot(p, e[i]);
            e[i + 1] = s * r; s = e[i] / r; c = p / r; p = c * d[i] - s * g; d[i + 1] = h + s * (c * g + s * d[i]);
            for (let k = 0; k < n; k++) { h = V[k][i + 1]; V[k][i + 1] = s * V[k][i] + c * h; V[k][i] = c * V[k][i] - s * h; }
          }
          p = -s * s2 * c3 * el1 * e[l] / dl1; e[l] = s * p; d[l] = c * p;
        } while (Math.abs(e[l]) > eps * tst1);
      }
      d[l] = d[l] + f; e[l] = 0;
    }
    return { d, V };
  }

  // submatriz simétrica S (n x n, arreglo plano) de las estaciones idx
  function sub(Dflat, m, idx) {
    const n = idx.length, out = new Float64Array(n * n);
    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) out[a * n + b] = Dflat[idx[a] * m + idx[b]];
    return out;
  }
  function simetrica(D, n) {
    const S = new Float64Array(n * n), K = new Float64Array(n * n);
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      S[i * n + j] = (D[i * n + j] + D[j * n + i]) / 2; K[i * n + j] = (D[i * n + j] - D[j * n + i]) / 2;
    }
    return { S, K };
  }

  // MDS clásico: X (n x 2), eigenvalores, varianza 2D = (l1 + l2) / sum|l|, eta = sum|l<0| / sum|l|
  function mdsClasico(S, n) {
    const rm = new Float64Array(n); let tm = 0;
    const Q = new Float64Array(n * n);
    for (let i = 0; i < n * n; i++) Q[i] = S[i] * S[i];
    for (let i = 0; i < n; i++) { let s = 0; for (let j = 0; j < n; j++) s += Q[i * n + j]; rm[i] = s / n; tm += rm[i]; }
    tm /= n;
    const Bm = [];
    for (let i = 0; i < n; i++) { const row = new Float64Array(n);
      for (let j = 0; j < n; j++) row[j] = -0.5 * (Q[i * n + j] - rm[i] - rm[j] + tm); Bm.push(row); }
    const { d, V } = eigSim(Bm);
    const orden = Array.from(d.keys()).sort((a, b) => d[b] - d[a]);
    let sAbs = 0, sNeg = 0; for (const x of d) { sAbs += Math.abs(x); if (x < 0) sNeg -= x; }
    const X = new Float64Array(n * 2);
    for (let k = 0; k < 2; k++) { const col = orden[k], sc = Math.sqrt(Math.max(d[col], 0));
      for (let i = 0; i < n; i++) X[i * 2 + k] = V[i][col] * sc; }
    return { X, varianza2: (d[orden[0]] + d[orden[1]]) / sAbs, eta: sNeg / sAbs };
  }

  function stress1(S, X, n) {
    let num = 0, den = 0;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const dx = X[i * 2] - X[j * 2], dy = X[i * 2 + 1] - X[j * 2 + 1], d = Math.hypot(dx, dy), s = S[i * n + j];
      num += (s - d) * (s - d); den += s * s;
    }
    return Math.sqrt(num / den);
  }

  // SMACOF con pesos unitarios (transformada de Guttman)
  function smacof(S, n, X0, maxIter = 300, tol = 1e-6) {
    let X = Float64Array.from(X0), prev = Infinity, it = 0;
    const Y = new Float64Array(n * 2);
    for (; it < maxIter; it++) {
      Y.fill(0); let raw = 0;
      for (let i = 0; i < n; i++) {
        let bii = 0;
        for (let j = 0; j < n; j++) {
          if (i === j) continue;
          const dx = X[i * 2] - X[j * 2], dy = X[i * 2 + 1] - X[j * 2 + 1], d = Math.hypot(dx, dy), s = S[i * n + j];
          if (j > i) raw += (s - d) * (s - d);
          const b = d > 1e-12 ? -s / d : 0;
          bii -= b; Y[i * 2] += b * X[j * 2]; Y[i * 2 + 1] += b * X[j * 2 + 1];
        }
        Y[i * 2] += bii * X[i * 2]; Y[i * 2 + 1] += bii * X[i * 2 + 1];
      }
      for (let i = 0; i < n * 2; i++) X[i] = Y[i] / n;
      if (prev - raw < tol * prev) break;
      prev = raw;
    }
    return { X, iter: it };
  }

  // Procrustes ortogonal en 2D: alinea B a A. Devuelve B rotada (sin escala), con escala, factor 1/s y disparidad.
  function procrustes(A, B, n) {
    let ax = 0, ay = 0, bx = 0, by = 0;
    for (let i = 0; i < n; i++) { ax += A[2 * i]; ay += A[2 * i + 1]; bx += B[2 * i]; by += B[2 * i + 1]; }
    ax /= n; ay /= n; bx /= n; by /= n;
    let a = 0, b = 0, c = 0, d = 0, nb = 0, na = 0;    // M = B0' A0
    for (let i = 0; i < n; i++) {
      const p = B[2 * i] - bx, q = B[2 * i + 1] - by, r = A[2 * i] - ax, s = A[2 * i + 1] - ay;
      a += p * r; b += p * s; c += q * r; d += q * s; nb += p * p + q * q; na += r * r + s * s;
    }
    // SVD 2x2 de M = [[a,b],[c,d]]
    const E = (a + d) / 2, F = (a - d) / 2, G = (c + b) / 2, Hh = (c - b) / 2;
    const Q = Math.hypot(E, Hh), Rr = Math.hypot(F, G);
    const s1 = Q + Rr; let s2 = Q - Rr;
    const a1 = Math.atan2(G, F), a2 = Math.atan2(Hh, E);
    const th = (a2 - a1) / 2, ph = (a2 + a1) / 2;
    // M = Rot(ph) diag(s1, s2) Rot(th);  U = Rot(ph) [diag(1,-1) si s2<0],  V' = Rot(th)
    const rot = t => [Math.cos(t), -Math.sin(t), Math.sin(t), Math.cos(t)];
    let U = rot(ph); const Vt = rot(th);
    if (s2 < 0) { U = [U[0], -U[1], U[2], -U[3]]; s2 = -s2; }
    const Rm = [U[0] * Vt[0] + U[1] * Vt[2], U[0] * Vt[1] + U[1] * Vt[3], U[2] * Vt[0] + U[3] * Vt[2], U[2] * Vt[1] + U[3] * Vt[3]];
    const sc = (s1 + s2) / nb;
    const Brot = new Float64Array(2 * n), Bsc = new Float64Array(2 * n); let res = 0;
    for (let i = 0; i < n; i++) {
      const p = B[2 * i] - bx, q = B[2 * i + 1] - by;
      const x = p * Rm[0] + q * Rm[2], y = p * Rm[1] + q * Rm[3];
      Brot[2 * i] = x + ax; Brot[2 * i + 1] = y + ay;
      Bsc[2 * i] = sc * x + ax; Bsc[2 * i + 1] = sc * y + ay;
      res += (sc * x - (A[2 * i] - ax)) ** 2 + (sc * y - (A[2 * i + 1] - ay)) ** 2;
    }
    return { Brot, Bsc, factor: 1 / sc, disparidad: res / na };
  }

  const api = { preparar, componentes, matrizTiempos, eigSim, sub, simetrica, mdsClasico, stress1, smacof, procrustes };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Motor = api;
})(typeof window !== "undefined" ? window : globalThis);
