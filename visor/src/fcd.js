// Hueco para trayectorias microscopicas de SUMO (FCD).
// Formato esperado en public/data/fcd_<nudo>_<escenario>.json:
//   [{ "id": "veh0", "tipo": "auto"|"bus"|"camion", "path": [[lon,lat],...], "timestamps": [s,...] }]
// timestamps en segundos desde el inicio de la simulacion CTM (hora_inicio del nudo).
// Registrar el archivo en el JSON del nudo: "fcd": { "<escenario>": "fcd_<nudo>_<escenario>.json" }.
// Conversion sugerida: sumo --fcd-output fcd.xml --fcd-output.geo true  ->  script fcd_to_trips.py (pendiente).
// Día completo: teselas por hora fcd_dia/<nudo>/<esc>/<HH>.min.json con tiempos desde las 00:00;
// off (s) las lleva al reloj de la ventana del visor (t = 0 en hora_inicio).
const TIPOS = ['auto', 'peaton', 'bus'];
// tesela compacta (gemelo/export_web.py codificar_tesela) -> [{tipo, path, timestamps}]
function decodificar(d, off) {
  const out = new Array(d.v.length);
  for (let i = 0; i < d.v.length; i++) {
    const [tp, t0, xs, ys, dts] = d.v[i];
    let x = d.o[0], y = d.o[1], t = t0 - off;
    const path = new Array(xs.length), ts = new Array(xs.length);
    for (let j = 0; j < xs.length; j++) {
      x += xs[j]; y += ys[j];
      if (j) t += parseInt(dts[j - 1], 36);
      path[j] = [x / 1e5, y / 1e5]; ts[j] = t;
    }
    out[i] = { tipo: TIPOS[tp] || 'auto', path, timestamps: ts };
  }
  return out;
}
const cache = new Map();
export async function loadFcd(base, file, off = 0) {
  if (!file) return null;
  const key = `${file}@${off}`;
  if (cache.has(key)) return cache.get(key);
  // Respaldo: la copia de GitHub Pages (CDN, sin límite de 4,5 MB) si el servidor no lo entrega.
  const PAGES = `${import.meta.env.VITE_PAGES_URL || 'https://mxtiilxz.github.io/CeroTaco/'}data/`;
  const get = u => fetch(u).then(r => (r.ok ? r.json() : null));
  const p = get(`${base}${file}`).catch(() => null)
    .then(d => d || (base === PAGES ? null : get(`${PAGES}${file}`).catch(() => null)))
    .then(d => (d && d.v ? decodificar(d, off) : d && off ? d.map(v => ({ ...v, timestamps: v.timestamps.map(t => t - off) })) : d));
  cache.set(key, p);
  if (cache.size > 12) cache.delete(cache.keys().next().value); // teselas: memoria acotada
  return p;
}
export const TRIP_COLOR = { auto: [221, 214, 254], bus: [253, 224, 140], camion: [249, 168, 212], peaton: [255, 255, 255] };
export const fcdRange = d => d && d.length ? [Math.min(...d.map(v => v.timestamps[0])), Math.max(...d.map(v => v.timestamps[v.timestamps.length - 1]))] : null;
