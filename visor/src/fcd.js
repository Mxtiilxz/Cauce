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
  const p = fetch(`${base}${file}`).then(r => (r.ok ? r.json() : null)).catch(() => null);
  cache.set(file, p);
  return p;
}
export const TRIP_COLOR = { auto: [120, 200, 255], bus: [255, 220, 120], camion: [255, 140, 200], peaton: [255, 255, 255] };
export const fcdRange = d => d && d.length ? [Math.min(...d.map(v => v.timestamps[0])), Math.max(...d.map(v => v.timestamps[v.timestamps.length - 1]))] : null;
