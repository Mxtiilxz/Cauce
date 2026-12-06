// Autos del gemelo macro (CTM) para animar TODA la ventana (punta AM, día completo y Explorar Santiago).
// No son trayectorias individuales: cada celda muestra tantos autos como su densidad (veh/km/pista) y los mueve
// a la velocidad del CTM en esa celda. Fuera de la zona y ventana micro (morado) son la única capa de autos.
//
// Cómo: una sola fila por sentido, sobre el eje del tramo y alineada con él. La densidad k (veh/km/pista) se
// expresa solo como espaciado entre autos (1000 / k m, mínimo ESPACIO_MIN para que no se toquen): más denso, más
// juntos. La fila avanza con la distancia acumulada a la velocidad de la celda.
import { ratio } from './colors.js';

const ESPACIO_MIN = 7.5;   // m entre autos (4,6 m de auto + holgura)

function azar(a, b, c) {   // hash entero -> [0, 1), fijo por (enlace, celda, pista y puesto)
  let h = (a * 374761393 + b * 668265263 + c * 2246822519) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0;
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

// Geometría por celda en metros locales (una vez por red)
export function prepararCeldas(data) {
  const lat0 = data.centro?.[1] ?? data.enlaces[0].path[0][1];
  const mo = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const out = [];
  data.enlaces.forEach((e, ie) => {
    const n = Math.max(1, Math.round(e.pistas || 1));
    e.celdas.forEach((pts, c) => {
      const cum = [0];
      for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot((pts[i][0] - pts[i - 1][0]) * mo, (pts[i][1] - pts[i - 1][1]) * 111320));
      const L = cum[cum.length - 1];
      if (L < 1) return;
      const m = pts[Math.floor(pts.length / 2)];
      out.push({ e, ie, c, pts, cum, L, n, mo, mid: pts.length > 2 ? m : [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2] });
    });
  });
  return out;
}

// Distancia recorrida acumulada (m) por celda en cada instante de t_min, a la velocidad CTM de la celda
export function recorridos(data, S, celdas) {
  const t = data.t_min, nt = t.length;
  return celdas.map(({ e, c }) => {
    const D = new Float64Array(nt), dens = S.dens[e.id];
    for (let i = 1; i < nt; i++) {
      const v = (e.vel_kmh / 3.6) * ratio(dens[i - 1][c], e.kc, e.kj);
      D[i] = D[i - 1] + v * (t[i] - t[i - 1]) * 60;
    }
    return D;
  });
}

function punto(cel, x) {   // posición y rumbo a x metros del inicio de la celda
  const { pts, cum, mo } = cel;
  let i = 1;
  while (i < cum.length - 1 && cum[i] < x) i++;
  const a = pts[i - 1], b = pts[i], seg = cum[i] - cum[i - 1] || 1, f = (x - cum[i - 1]) / seg;
  const dx = (b[0] - a[0]) * mo, dy = (b[1] - a[1]) * 111320, d = Math.hypot(dx, dy) || 1;
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, dx / d, dy / d];
}

// Autos CTM en el instante tSec (s desde hora_inicio). excluir(cel) -> true para no dibujar la celda (zona micro).
export function autosCtm(data, S, celdas, rec, tSec, ti, { excluir = null, max = 6000 } = {}) {
  const t = data.t_min;
  let i0 = Math.max(0, Math.min(ti, t.length - 1));
  while (i0 > 0 && t[i0] * 60 > tSec) i0--;
  const out = [];
  for (let j = 0; j < celdas.length && out.length < max; j++) {
    const cel = celdas[j];
    if (excluir && excluir(cel)) continue;
    const { e, ie, c, L } = cel;
    const k = S.dens[e.id][ti][c];
    if (!(k > 0.05)) continue;
    const r = ratio(k, e.kc, e.kj);
    const kmh = e.vel_kmh * r, v = kmh / 3.6;
    const D = rec[j][i0] + v * Math.max(0, tSec - t[i0] * 60);
    const gap = Math.max(ESPACIO_MIN, 1000 / k);
    const ns = Math.floor(L / gap);
    if (!ns) { if (azar(ie + 1, c + 1, 7) >= L / gap) continue; } // celda más corta que el espaciado: auto ocasional
    const fase = azar(ie + 1, c + 1, 3) * gap;
    for (let s = 0; s < Math.max(1, ns); s++) {
      const x = (((s * gap + D + fase) % L) + L) % L;
      const [lon, lat, ux, uy] = punto(cel, x);
      out.push({ p: [lon, lat], ux, uy, tipo: 'auto', kmh });
    }
  }
  return out;
}

// Ejes de calle por posición (muestras cada ~4 m en grilla de 10 m). lineas: [{ pts, ref, vel }], donde ref
// identifica el elemento dibujado (para pedir su color) y vel su velocidad libre. Devuelve el punto del eje más
// cercano, su dirección, ref y distancia.
export function grillaEje(lineas) {
  const g = new Map();
  let mo = null;
  for (const { pts, ref, vel } of lineas) {
    if (!mo) mo = 111320 * Math.cos((pts[0][1] * Math.PI) / 180);
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i];
      const dx = (b[0] - a[0]) * mo, dy = (b[1] - a[1]) * 111320, L = Math.hypot(dx, dy);
      if (L < 0.5) continue;
      const n = Math.ceil(L / 4);
      for (let k = 0; k <= n; k++) {
        const x = a[0] * mo + (dx * k) / n, y = a[1] * 111320 + (dy * k) / n;
        const key = Math.floor(x / 10) * 1048576 + Math.floor(y / 10);
        if (!g.has(key)) g.set(key, []);
        g.get(key).push([x, y, dx / L, dy / L, ref, vel]);
      }
    }
  }
  const cerca = (p, r) => {
    if (!mo) return null;
    const x = p[0] * mo, y = p[1] * 111320, ix = Math.floor(x / 10), iy = Math.floor(y / 10);
    let best = null, bd = r;
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
      for (const q of g.get((ix + dx) * 1048576 + iy + dy) || []) {
        const d = Math.hypot(q[0] - x, q[1] - y);
        if (d < bd) { bd = d; best = q; }
      }
    }
    if (!best) return null;
    const [qx, qy, ux, uy, ref, vel] = best, t = (x - qx) * ux + (y - qy) * uy;
    return { p: [(qx + ux * t) / mo, (qy + uy * t) / 111320], ux, uy, ref, vel, d: bd };
  };
  return cerca;
}

// Regla única para todos los autos (modelo, tramos reales y SUMO, en cualquier nudo o en Explorar):
// 1) cada auto se pone sobre el eje de calle más cercano (a <= SNAP_M) y alineado con él: una fila por sentido, sin
//    pistas paralelas ni autos cruzados. Ejes = tramos reales OSM + celdas del modelo válidas (ver ejeEsquema en
//    App.jsx); sin eje a esa distancia (ramal esquemático fuera de la vía), no se dibuja.
// 2) sin superposición: en orden de prioridad se descarta el que queda a menos de ESPACIO_MIN de uno ya puesto.
// 3) color = el de la calle dibujada bajo el auto en ese instante (colorCalle(ref)): nunca difieren.
const SNAP_M = 10;
export function ajustarACalles(lista, ejeReal, ejeEsquema, colorCalle, mo, cajas) {
  const g = new Map(), out = [], r = ESPACIO_MIN - 1;
  for (const v of lista) {
    let { p, ux, uy } = v, color = [255, 255, 255, 230];
    if (v.tipo !== 'peaton') {
      const er = ejeReal(p, SNAP_M), es = ejeEsquema(p, SNAP_M);
      const eje = er && (!es || er.d <= es.d) ? er : es;
      if (!eje) continue;
      const sg = ux * eje.ux + uy * eje.uy < 0 ? -1 : 1;
      p = eje.p; ux = sg * eje.ux; uy = sg * eje.uy;
      // la celda del modelo se dibuja encima del tramo real: si pasa por ahí, manda su color
      color = colorCalle(eje.ref, eje === er ? ejeEsquema(p, 9)?.ref : null); // 9 m ≈ media calzada dibujada
      const x = p[0] * mo, y = p[1] * 111320, ix = Math.floor(x / r), iy = Math.floor(y / r);
      let choca = false;
      for (let dx = -1; dx <= 1 && !choca; dx++) for (let dy = -1; dy <= 1 && !choca; dy++) {
        for (const q of g.get((ix + dx) * 1048576 + iy + dy) || []) if (Math.hypot(q[0] - x, q[1] - y) < r) { choca = true; break; }
      }
      if (choca) continue;
      const k = ix * 1048576 + iy;
      if (!g.has(k)) g.set(k, []);
      g.get(k).push([x, y]);
    }
    let poly = null;
    if (cajas && v.tipo !== 'peaton') {
      const L2 = v.tipo === 'bus' ? 6 : 2.3, W2 = v.tipo === 'bus' ? 1.3 : 0.95;
      const q = (sl, sw) => [p[0] + (ux * sl - uy * sw) / mo, p[1] + (uy * sl + ux * sw) / 111320];
      poly = [q(L2, W2), q(L2, -W2), q(-L2, -W2), q(-L2, W2)];
    }
    out.push({ p, tipo: v.tipo, kmh: v.kmh, color: [...color.slice(0, 3), 255], poly });
  }
  return out;
}
