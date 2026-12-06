// Autos del gemelo macro (CTM) para animar TODA la ventana (punta AM, día completo y Explorar Santiago).
// No son trayectorias individuales: cada celda muestra tantos autos como su densidad (veh/km/pista) y los mueve
// a la velocidad del CTM en esa celda. Fuera de la zona y ventana micro (morado) son la única capa de autos.
//
// Cómo: cada pista de cada celda tiene "puestos" separados por el espaciamiento de taco (1000 / kj m) que avanzan
// con la distancia acumulada a la velocidad de la celda; un puesto se ve si su sorteo fijo es menor que k / kj.
// Así, al subir la densidad aparecen autos sin que los demás salten, y en taco van casi pegados y rojos.
import { ratio } from './colors.js';

const ANCHO_PISTA = 3.3;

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

export function colorVel(kmh) {
  return kmh >= 30 ? [150, 230, 180, 255] : kmh >= 15 ? [242, 201, 76, 255] : kmh >= 5 ? [242, 140, 64, 255] : [235, 72, 72, 255];
}

// Autos CTM en el instante tSec (s desde hora_inicio). excluir(cel) -> true para no dibujar la celda (zona micro).
export function autosCtm(data, S, celdas, rec, tSec, ti, { cajas = false, excluir = null, max = 6000 } = {}) {
  const t = data.t_min;
  let i0 = Math.max(0, Math.min(ti, t.length - 1));
  while (i0 > 0 && t[i0] * 60 > tSec) i0--;
  const out = [];
  for (let j = 0; j < celdas.length && out.length < max; j++) {
    const cel = celdas[j];
    if (excluir && excluir(cel)) continue;
    const { e, ie, c, L, n, mo } = cel;
    const k = S.dens[e.id][ti][c];
    if (!(k > 0.05)) continue;
    const occ = Math.min(1, k / e.kj), r = ratio(k, e.kc, e.kj);
    const kmh = e.vel_kmh * r, v = kmh / 3.6;
    const D = rec[j][i0] + v * Math.max(0, tSec - t[i0] * 60);
    const gap = 1000 / e.kj, ns = Math.max(1, Math.floor(L / gap));
    const color = colorVel(kmh);
    for (let l = 0; l < n; l++) {
      const off = (l - (n - 1) / 2) * ANCHO_PISTA;
      for (let s = 0; s < ns; s++) {
        if (azar(ie + 1, c * 31 + l + 1, s + 1) >= occ) continue;
        const x = (((s * gap + D + l * 1.7) % L) + L) % L;
        const [lon, lat, ux, uy] = punto(cel, x);
        const p = [lon + (uy * off) / mo, lat - (ux * off) / 111320];
        let poly = null;
        if (cajas) {
          const q = (sl, sw) => [p[0] + (ux * sl - uy * sw) / mo, p[1] + (uy * sl + ux * sw) / 111320];
          poly = [q(2.3, 0.95), q(2.3, -0.95), q(-2.3, -0.95), q(-2.3, 0.95)];
        }
        out.push({ p, tipo: 'auto', kmh, color, poly, ctm: true });
      }
    }
  }
  return out;
}
