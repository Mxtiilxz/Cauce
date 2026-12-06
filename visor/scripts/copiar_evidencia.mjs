// M3: copia el visor de evidencia real (Oscar, evidence/viewer/index.html, datos incrustados)
// a public/evidencia/ para que quede dentro del sitio (dev y dist/). No se versiona la copia.
import { copyFileSync, existsSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const origen = resolve(aqui, '../../evidence/viewer/index.html');
const destino = resolve(aqui, '../public/evidencia/index.html');
if (existsSync(origen)) {
  mkdirSync(dirname(destino), { recursive: true });
  copyFileSync(origen, destino);
  console.log('evidencia: copiado', origen, '->', destino);
} else if (existsSync(destino)) {
  console.log('evidencia: uso la copia existente en public/evidencia/');
} else {
  console.warn('evidencia: no encontré evidence/viewer/index.html; el enlace "Evidencia real" quedará roto');
}
