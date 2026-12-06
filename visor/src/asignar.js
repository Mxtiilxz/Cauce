// Asigna cada tramo OSM real (lazos, retornos, ramales, salidas) a un enlace del gemelo, para que la simulación
// y el Δ dibujen la misma geometría detallada que el dato real.
// 1) mapeo explícito de Oscar (evidence/scripts/calibrar_ctm.py, exportado en evidencia.enlaces);
// 2) si no hay mapeo: enlace más cercano con sentido compatible (voto por puntos muestreados del tramo).
// Tramos a más de MAX_M del gemelo quedan sin asignar (se dibujan en gris tenue: fuera del modelo).
const MAX_M = 120;
// familia de vía por nombre (vale para cualquier cruce): evita asignar un tramo de una vía a un enlace de otra solo
// por cercanía. Se quitan prefijos genéricos y se toma la primera palabra significativa; ALIAS une nombres
// comerciales y de ruta de una misma vía.
const GENERICAS = new Set(['avenida', 'av', 'autopista', 'calle', 'caletera', 'costanera', 'enlace', 'salida', 'ramal', 'lazo',
  'acceso', 'entrada', 'retorno', 'paso', 'bajo', 'sobre', 'tras', 'de', 'del', 'la', 'el', 'a', 'presidente', 'general', 'expresa', 'local']);
const ALIAS = { central: 'ruta', panamericana: 'ruta', americo: 'vespucio' };
function familia(n = '') {
  const w = n.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9 ]/g, ' ').split(/\s+/)
    .find(x => x && !GENERICAS.has(x));
  return w ? ALIAS[w] || w : null;
}

function segInfo(p, a, b, mx) {
  const ax = (a[0] - p[0]) * mx, ay = (a[1] - p[1]) * 111320, bx = (b[0] - p[0]) * mx, by = (b[1] - p[1]) * 111320;
  const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1;
  const t = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L2));
  return { d: Math.hypot(ax + t * dx, ay + t * dy), ux: dx / Math.sqrt(L2), uy: dy / Math.sqrt(L2) };
}

export function asignarTramos(ev, enlaces) {
  const out = {};
  if (!ev || !enlaces?.length) return out;
  for (const [lid, v] of Object.entries(ev.enlaces || {})) for (const s of v.tramos) out[s] = { lid, metodo: 'mapeo' };
  const lat = enlaces[0].path[0][1], mx = 111320 * Math.cos((lat * Math.PI) / 180);
  for (const t of ev.tramos) {
    if (out[t.id] || t.path.length < 2) continue;
    const votos = {}, dist = {}, ft = familia(t.nombre);
    // jerarquía: autopista solo hereda de enlaces expresos (>= 70 km/h); calle de superficie solo de enlaces urbanos o ramales
    const jer = t.tipo.endsWith('link') ? null : t.tipo.startsWith('motorway') ? 'expresa' : 'urbana';
    const n = t.path.length - 1, paso = Math.max(1, Math.floor(n / 8));
    for (let i = 0; i < n; i += paso) {
      const a = t.path[i], b = t.path[i + 1];
      const p = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      const tx = (b[0] - a[0]) * mx, ty = (b[1] - a[1]) * 111320, tl = Math.hypot(tx, ty) || 1;
      let best = null;
      for (const e of enlaces) {
        for (let j = 0; j < e.path.length - 1; j++) {
          const s = segInfo(p, e.path[j], e.path[j + 1], mx);
          const dot = (s.ux * tx + s.uy * ty) / tl;
          const fe = familia(e.nombre);
          // sentido contrario (calzada opuesta) o vía distinta: penaliza
          const score = s.d + (dot < -0.3 ? 200 : 0) + (ft && fe && ft !== fe ? 150 : 0)
            + (jer && (jer === 'expresa') !== (e.vel_kmh >= 70) ? 150 : 0);
          if (!best || score < best.score) best = { score, d: s.d, lid: e.id };
        }
      }
      if (best && best.score <= MAX_M) {
        votos[best.lid] = (votos[best.lid] || 0) + 1;
        dist[best.lid] = Math.min(dist[best.lid] ?? Infinity, best.d);
      }
    }
    const lid = Object.keys(votos).sort((x, y) => votos[y] - votos[x] || dist[x] - dist[y])[0];
    if (lid) out[t.id] = { lid, metodo: 'cercania', d: Math.round(dist[lid]) };
  }
  return out;
}

// distancia media (m) de los puntos de un tramo al trazado de un enlace: ~0 si el tramo es el mismo trazado
export function distMedia(path, epath) {
  const mx = 111320 * Math.cos((path[0][1] * Math.PI) / 180);
  let s = 0;
  for (const p of path) {
    let d = Infinity;
    for (let j = 0; j < epath.length - 1; j++) d = Math.min(d, segInfo(p, epath[j], epath[j + 1], mx).d);
    s += d;
  }
  return s / path.length;
}

// Autos en todos los tramos coloreados: cada tramo real que no coincide con el trazado de su enlace (lazos,
// retornos, salidas) se vuelve un "enlace" de una pista con la densidad media del enlace del que hereda.
export function tramosComoEnlaces(ev, data, asig) {
  if (!ev || !data) return null;
  const enlaces = [];
  for (const t of ev.tramos) {
    const a = asig[t.id], e = a && data.enlaces.find(x => x.id === a.lid);
    if (!e || t.path.length < 2 || distMedia(t.path, e.path) < 12) continue;
    enlaces.push({ id: `t_${t.id}`, lid: e.id, vel_kmh: e.vel_kmh, kc: e.kc, kj: e.kj, pistas: 1, celdas: [t.path] });
  }
  return { centro: data.centro, t_min: data.t_min, enlaces };
}
export function densTramos(red, S) {
  const dens = {};
  for (const e of red.enlaces) dens[e.id] = S.dens[e.lid].map(f => [f.reduce((a, b) => a + b, 0) / f.length]);
  return { dens };
}
