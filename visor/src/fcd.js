// Hueco para trayectorias microscopicas de SUMO (FCD).
// Formato esperado en public/data/fcd_<nudo>_<escenario>.json:
//   [{ "id": "veh0", "tipo": "auto"|"bus"|"camion", "path": [[lon,lat],...], "timestamps": [s,...] }]
// timestamps en segundos desde el inicio de la simulacion CTM (hora_inicio del nudo).
// Registrar el archivo en el JSON del nudo: "fcd": { "<escenario>": "fcd_<nudo>_<escenario>.json" }.
// Conversion sugerida: sumo --fcd-output fcd.xml --fcd-output.geo true  ->  script fcd_to_trips.py (pendiente).
const cache = new Map();
export async function loadFcd(base, file) {
  if (!file) return null;
  if (cache.has(file)) return cache.get(file);
  // Respaldo: la copia de GitHub Pages (CDN, sin límite de 4,5 MB) si el servidor no lo entrega.
  const PAGES = 'https://mxtiilxz.github.io/cerotaco/data/';
  const get = u => fetch(u).then(r => (r.ok ? r.json() : null));
  const p = get(`${base}${file}`).catch(() => null)
    .then(d => d || (base === PAGES ? null : get(`${PAGES}${file}`).catch(() => null)));
  cache.set(file, p);
  return p;
}
export const TRIP_COLOR = { auto: [221, 214, 254], bus: [253, 224, 140], camion: [249, 168, 212], peaton: [255, 255, 255] };
export const fcdRange = d => d && d.length ? [Math.min(...d.map(v => v.timestamps[0])), Math.max(...d.map(v => v.timestamps[v.timestamps.length - 1]))] : null;
