// M3: copia el visor de evidencia real (Oscar, evidence/viewer/index.html, datos incrustados)
// a public/evidencia/ para que quede dentro del sitio (dev y dist/). No se versiona la copia.
// También copia MapLibre desde node_modules y reemplaza el CDN (unpkg): la evidencia funciona sin internet.
// Y le inyecta la clave Carto (VITE_CARTO_KEY) sólo en esta copia no versionada.
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const origen = resolve(aqui, '../../evidence/viewer/index.html');
const dir = resolve(aqui, '../public/evidencia');
const destino = resolve(dir, 'index.html');
const ml = resolve(aqui, '../node_modules/maplibre-gl/dist');
if (existsSync(origen)) {
  mkdirSync(dir, { recursive: true });
  // Clave Carto: del entorno (GitHub Actions) o de CeroTaco/.env.
  let clave = process.env.VITE_CARTO_KEY || '';
  const env = resolve(aqui, '../../.env');
  if (!clave && existsSync(env)) {
    const l = readFileSync(env, 'utf8').split(/\r?\n/).find(x => x.startsWith('VITE_CARTO_KEY='));
    clave = l ? l.slice('VITE_CARTO_KEY='.length).trim() : '';
  }
  let html = readFileSync(origen, 'utf8').replace("/*__CARTO_KEY__*/''", JSON.stringify(clave));
  if (existsSync(resolve(ml, 'maplibre-gl.js'))) {
    copyFileSync(resolve(ml, 'maplibre-gl.js'), resolve(dir, 'maplibre-gl.js'));
    copyFileSync(resolve(ml, 'maplibre-gl.css'), resolve(dir, 'maplibre-gl.css'));
    html = html.replace(/https:\/\/unpkg\.com\/maplibre-gl@[^/]+\/dist\/(maplibre-gl\.(js|css))/g, './$1');
  }
  writeFileSync(destino, html);
  console.log('evidencia: copiado', origen, '->', destino, clave ? '(con clave Carto)' : '(SIN clave Carto: mapa con marca de agua)');
} else if (existsSync(destino)) {
  console.log('evidencia: uso la copia existente en public/evidencia/');
} else {
  console.warn('evidencia: no encontré evidence/viewer/index.html; el enlace "Evidencia real" quedará roto');
}
