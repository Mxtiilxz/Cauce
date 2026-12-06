import React, { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import Map, { useControl, NavigationControl } from 'react-map-gl/maplibre';
import { MapboxOverlay } from '@deck.gl/mapbox';
import { PathStyleExtension } from '@deck.gl/extensions';
import { PathLayer, ColumnLayer, TextLayer, SolidPolygonLayer, ScatterplotLayer } from '@deck.gl/layers';
import { ratio, ratioColor, deltaColor, clase, CLASES, DELTA, SIN_DATO, rgb } from './colors.js';
import { loadFcd, TRIP_COLOR, fcdRange } from './fcd.js';
import { prepararCeldas, recorridos, autosCtm, grillaEje, ajustarACalles } from './autosCtm.js';
import Sparkline from './Sparkline.jsx';
import NoTraslado from './NoTraslado.jsx';
import { Logo, ModeBadge } from './Marca.jsx';
import Explorar, { pedirAnalisis, dentroDeSantiago, BBOX } from './Explorar.jsx';
import Planes from './Planes.jsx';
import { informeNudo } from './informe.js';
import { asignarTramos, tramosComoEnlaces, densTramos } from './asignar.js';
import { teclado } from './teclado.js';

const EXPLORAR = '__explorar';

const BASE = `${import.meta.env.BASE_URL}data/`;
// nombre corto para el selector, para cualquier cruce: sin paréntesis ni puntos cardinales al final de cada vía
// ("Vespucio Norte x Ruta 5 Norte (punta AM)" -> "Vespucio x Ruta 5")
const nombreCorto = n => (n.nombre || n.id).replace(/\s*\(.*\)\s*$/, '').split(/\s+x\s+/i)
  .map(v => v.replace(/(\s+(norte|sur|oriente|poniente))+$/i, '')).join(' x ');
// Visor de evidencia real (evidence/viewer, copiado a public/evidencia/); el caso viene del JSON de evidencia del nudo.
// Si la copia local no está, se abre la de GitHub Pages (VITE_PAGES_URL) y vuelve aquí.
const PAGES = import.meta.env.VITE_PAGES_URL || 'https://mxtiilxz.github.io/CeroTaco/';
const evidenciaHref = (id, caso, local = true) => local
  ? `${import.meta.env.BASE_URL}evidencia/index.html?caso=${caso}&volver=${encodeURIComponent(`../index.html?nudo=${id}`)}`
  : `${PAGES}evidencia/index.html?caso=${caso}&volver=${encodeURIComponent(`${location.origin}${location.pathname}?nudo=${id}`)}`;
// Mapa base: Carto Dark Matter. Desde ago 2026 Carto exige API key (gratis, carto.com/basemaps/apikey):
// VITE_CARTO_KEY en CeroTaco/.env (local) o secret CARTO_KEY (GitHub Pages). Sin clave sale con marca de agua.
// Cambiar el mapa con VITE_MAP_STYLE al construir.
const CARTO_KEY = import.meta.env.VITE_CARTO_KEY || '';
const conClaveCarto = url => (CARTO_KEY && /^https:\/\/([a-z]\.)?(tiles\.)?basemaps\.cartocdn\.com\//.test(url) && !/[?&]key=/.test(url))
  ? `${url}${url.includes('?') ? '&' : '?'}key=${encodeURIComponent(CARTO_KEY)}` : url;
const transformRequest = url => ({ url: conClaveCarto(url) });
const MAP_STYLE = import.meta.env.VITE_MAP_STYLE || 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const BLANK_STYLE = { version: 8, sources: {}, layers: [{ id: 'fondo', type: 'background', paint: { 'background-color': '#0b0f14' } }] };
function useMapStyle() {
  const [style, setStyle] = useState(null);
  useEffect(() => {
    const ctl = new AbortController();
    const to = setTimeout(() => ctl.abort(), 5000);
    fetch(conClaveCarto(MAP_STYLE), { signal: ctl.signal }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(setStyle).catch(() => setStyle(BLANK_STYLE)).finally(() => clearTimeout(to));
  }, []);
  return style;
}
const Z3D_IN = 15.6, Z3D_OUT = 14.6;
// Capas planas: sin prueba de profundidad, se dibujan en orden (evita el parpadeo de colores al acercar/inclinar).
const FLAT = { depthCompare: 'always', depthWriteEnabled: false };

// Overlay no intercalado: deck.gl dibuja en su propio canvas sobre el mapa (más estable en 3D que el modo intercalado).
function DeckOverlay(props) {
  const overlay = useControl(() => new MapboxOverlay({ interleaved: false, ...props }));
  overlay.setProps(props);
  return null;
}

function addBuildings(map) {
  try {
    const style = map.getStyle();
    if (!style || map.getLayer('edificios-3d')) return;
    const src = Object.entries(style.sources).find(([, s]) => s.type === 'vector');
    if (!src) return;
    // el mapa base puede ser OpenMapTiles (building / transportation) o Protomaps (buildings / roads)
    const capas = new Set(style.layers.map(l => l['source-layer']));
    const slEdif = capas.has('buildings') ? 'buildings' : 'building';
    const slCalles = capas.has('roads') ? 'roads' : 'transportation';
    // mapa base con siluetas: calles en gris medio, manzanas y edificios con contorno; textos discretos
    style.layers.forEach(l => {
      try {
        const sl = l['source-layer'];
        if (l.type === 'line' && sl === slCalles) { map.setPaintProperty(l.id, 'line-color', '#3a4452'); map.setPaintProperty(l.id, 'line-opacity', 0.95); }
        if (l.type === 'fill' && sl === slEdif) { map.setPaintProperty(l.id, 'fill-color', '#1b222c'); map.setPaintProperty(l.id, 'fill-outline-color', '#38424f'); map.setLayerZoomRange(l.id, 13, 14.6); }
        if (l.type === 'background') map.setPaintProperty(l.id, 'background-color', '#0d1116');
        if (l.type === 'symbol') map.setPaintProperty(l.id, 'text-opacity', 0.6);
      } catch (e) { /* capa sin esa propiedad */ }
    });
    // relieve: luz rasante y edificios extruidos desde zoom 14, más claros cuanto más altos
    try { map.setLight({ anchor: 'map', color: '#dfe7f2', intensity: 0.42, position: [1.4, 215, 35] }); } catch (e) { /* estilo sin luz */ }
    // sin altura en OSM: 9 m (3 pisos), supuesto visual
    const altura = ['coalesce', ['get', 'render_height'], ['get', 'height'], 9];
    map.addLayer({
      id: 'edificios-3d', type: 'fill-extrusion', source: src[0], 'source-layer': slEdif, minzoom: 14,
      paint: {
        'fill-extrusion-color': ['interpolate', ['linear'], altura, 0, '#262e3a', 15, '#323d4c', 40, '#435267', 90, '#5a6d86'],
        'fill-extrusion-vertical-gradient': true,
        'fill-extrusion-height': ['interpolate', ['linear'], ['zoom'], 14, 0, 14.8, altura],
        'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], ['get', 'min_height'], 0],
        'fill-extrusion-opacity': 0.9,
      },
    });
  } catch (e) { console.warn('edificios 3D no disponibles', e); }
}

const vista = d => {
  const pts = d.enlaces.flatMap(e => e.path);
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
};
// Polígono de una celda: el trazo desplazado ±ancho/2 (para extruir la densidad como "muro" en 3D).
function cellPolygon(path, wm) {
  const lat0 = path[0][1], ml = 111320, mo = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const n = path.length, L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = path[Math.max(0, i - 1)], b = path[Math.min(n - 1, i + 1)];
    let dx = (b[0] - a[0]) * mo, dy = (b[1] - a[1]) * ml;
    const len = Math.hypot(dx, dy) || 1; dx /= len; dy /= len;
    const ox = (-dy * wm) / 2 / mo, oy = (dx * wm) / 2 / ml;
    L.push([path[i][0] + ox, path[i][1] + oy]); R.push([path[i][0] - ox, path[i][1] - oy]);
  }
  return [...L, ...R.reverse()];
}
const fmt = (v, d = 0) => (v === null || v === undefined || Number.isNaN(v) ? 'n/d' : Number(v).toLocaleString('es-CL', { maximumFractionDigits: d, minimumFractionDigits: d }));
const clock = (h0, tmin) => {
  const m = Math.floor(h0 * 60 + tmin);
  return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
};
const pct = (v, b) => (b ? ((v - b) / b) * 100 : null);

// sección plegable del panel (encabezado = botón): reduce el desplazamiento y deja el mapa como protagonista
function Seccion({ titulo, nota, abierta = true, children }) {
  const [on, setOn] = useState(abierta);
  return (
    <section className={`sec ${on ? 'on' : ''}`}>
      <h2><button className="sec-t" onClick={() => setOn(v => !v)} aria-expanded={on}>
        <span className="chev" aria-hidden>▸</span>{titulo}{nota && <span className="h2-note">{nota}</span>}
      </button></h2>
      {on && children}
    </section>
  );
}

function Kpi({ label, value, base, d = 0, unit, better = 'lower', note }) {
  const delta = base !== undefined && base !== null && value !== null && value !== undefined ? value - base : null;
  const good = delta === null || Math.abs(delta) < 1e-6 ? null : (better === 'lower' ? delta < 0 : delta > 0);
  return (
    <div className="kpi">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{fmt(value, d)}<span className="kpi-unit">{unit}</span></div>
      {delta !== null && Math.abs(delta) > 1e-6 && (
        <div className={`kpi-delta ${good ? 'up' : 'down'}`}>{delta > 0 ? '+' : ''}{fmt(delta, d)} vs actual</div>
      )}
      {note && <div className="kpi-note">{note}</div>}
    </div>
  );
}

export default function App() {
  const [index, setIndex] = useState(null);
  const [nudoId, setNudoId] = useState(null);
  // ventana simulada: punta AM (YAML) o día completo 24 h (gemelo/dia.py); ?ventana=dia la abre directo
  const [ventana, setVentana] = useState(() => { const v = new URLSearchParams(location.search).get('ventana'); return v === 'dia' || v === 'pm' ? v : 'am'; });
  const [data, setData] = useState(null);
  const [ev, setEv] = useState(null);
  const [colegios, setColegios] = useState(null);
  const [esc, setEsc] = useState('actual');
  const [modo, setModo] = useState('gemelo'); // gemelo | delta | real
  const [evidLocal, setEvidLocal] = useState(true);
  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}evidencia/index.html`, { method: 'HEAD' })
      .then(r => setEvidLocal(r.ok && (r.headers.get('content-type') || '').includes('html') && r.url.includes('evidencia'))).catch(() => setEvidLocal(false));
  }, []);
  const [panelAbierto, setPanelAbierto] = useState(() => window.innerWidth > 900);
  const [tSec, setTSec] = useState(0);
  const costoCuadro = useRef(20);
  const [play, setPlay] = useState(false);
  const [speed, setSpeed] = useState(120);
  const [auto3d, setAuto3d] = useState(true);
  const [microVis, setMicroVis] = useState(true);
  const [fcd, setFcd] = useState(null);
  const [err, setErr] = useState(null);
  const [cam, setCam] = useState({ z: 14.6, p: 0 });
  const mapRef = useRef(null);
  const mapStyle = useMapStyle();
  // Explorar Santiago: círculo elegido por el usuario y respuesta de la API (api/CONTRATO.md)
  const explorar = nudoId === EXPLORAR;
  const [circulo, setCirculo] = useState({ c: null, r: 400 });
  const [resExp, setResExp] = useState(null);
  const [cargando, setCargando] = useState(false);
  const [errExp, setErrExp] = useState(null);
  const [presets, setPresets] = useState([]);
  const [nombreExp, setNombreExp] = useState(null);
  const [planes, setPlanes] = useState(false);
  useEffect(() => {
    fetch(`${BASE}explorar/index.json`).then(r => (r.ok ? r.json() : [])).then(setPresets).catch(() => setPresets([]));
  }, []);

  useEffect(() => {
    fetch(`${BASE}index.json`).then(r => r.json()).then(ix => {
      setIndex(ix);
      const q = new URLSearchParams(location.search).get('nudo');
      setNudoId(q === 'explorar' ? EXPLORAR : ix.nudos.find(n => n.id === q)?.id || ix.nudos[0].id);
    }).catch(e => setErr(`No se pudo leer data/index.json (${e})`));
  }, []);

  useEffect(() => {
    if (!nudoId || !index) return;
    setEv(null);
    if (nudoId === EXPLORAR) { setData(null); setResExp(null); setErrExp(null); return; }
    const ent = index.nudos.find(n => n.id === nudoId);
    if (ent.evidencia) fetch(`${BASE}${ent.evidencia}`).then(r => (r.ok ? r.json() : null)).then(setEv).catch(() => setEv(null));
    setColegios(null);
    fetch(`${BASE}colegios_${nudoId}.json`).then(r => (r.ok ? r.json() : null)).then(d => setColegios(d?.colegios || null)).catch(() => setColegios(null));
    const archivo = (ventana === 'dia' || ventana === 'pm') && ent.dia ? ent.dia : ent.archivo;
    fetch(`${BASE}${archivo}`).then(r => r.json()).then(d => {
      setData(d);
      setEsc(e => (d.escenarios[e] ? e : d.escenarios.actual ? 'actual' : Object.keys(d.escenarios)[0]));
      if (d.ventana === 'dia') { setTSec((17.5 - d.hora_inicio) * 3600); setSpeed(s => (ventana === 'pm' ? 120 : Math.max(s, 600))); }
      else setTSec(120 * 60);
      mapRef.current?.flyTo({ center: vista(d), zoom: 14.6, pitch: 0, bearing: 0, duration: 1200, offset: [200, 0] });
    }).catch(e => setErr(`No se pudo leer ${archivo} (${e})`));
  }, [nudoId, index, ventana]);

  // micro SUMO: teselas por hora de la jornada completa si existen (detalle permanente); si no, la ventana corta
  const teselas = data?.fcd_dia?.[esc];
  const horaAbs = data ? Math.min(23, Math.max(0, Math.floor(data.hora_inicio + tSec / 3600))) : 0;
  useEffect(() => { setFcd(null); }, [data, esc]);
  useEffect(() => {
    if (!data) return;
    if (!teselas) { loadFcd(BASE, data.fcd?.[esc]).then(setFcd); return; }
    const off = data.hora_inicio * 3600, hh = h => `${teselas}${String(h).padStart(2, '0')}.min.json`;
    let vivo = true;
    loadFcd(BASE, hh(horaAbs), off).then(d => vivo && d && setFcd(d));
    if (horaAbs < 23) loadFcd(BASE, hh(horaAbs + 1), off); // precarga la hora siguiente
    return () => { vivo = false; };
  }, [data, esc, teselas, horaAbs]);

  // franja visible del reloj: punta tarde = 16:00–20:00 del día completo
  const pm = ventana === 'pm' && data?.ventana === 'dia';
  const rango = data ? (pm ? [(16 - data.hora_inicio) * 3600, (20 - data.hora_inicio) * 3600] : [0, data.t_min[data.t_min.length - 1] * 60]) : [0, 1];
  const rel = sec => ((sec - rango[0]) / (rango[1] - rango[0])) * 100;
  useEffect(() => {
    if (!play || !data) return;
    const [t0, tEnd] = rango;
    let raf, last = performance.now();
    // cuadros/s adaptativos: cada avance del reloj se mide (cálculo de autos + dibujo, hasta el cuadro siguiente)
    // y el siguiente se agenda según ese costo: 60/s en un equipo con GPU, menos en uno lento, sin bajar la
    // resolución ni dejar la interfaz trabada.
    let pend = 0;
    const tick = now => {
      if (pend) { costoCuadro.current = costoCuadro.current * 0.8 + (now - pend) * 0.2; pend = 0; }
      const paso = Math.min(83, Math.max(15, costoCuadro.current * 1.6));
      if (now - last >= paso) {
        const dt = Math.min(0.25, (now - last) / 1000); last = now; pend = now;
        setTSec(t => (t + dt * speed > tEnd || t < t0 ? t0 : t + dt * speed));
        window.__cuadros = (window.__cuadros || 0) + 1;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [play, speed, data, rango[0], rango[1]]);

  const ti = useMemo(() => {
    if (!data) return 0;
    const i = data.t_min.findIndex(t => t * 60 >= tSec - 30);
    return i < 0 ? data.t_min.length - 1 : i;
  }, [data, tSec]);
  const setTi = useCallback(i => data && setTSec(data.t_min[i] * 60), [data]);
  // SUMO corre en la ventana AM: en el día completo sus tiempos se desplazan (fcd_desfase_s = 06:30 en s).
  // Las teselas horarias de 24 h ya vienen al reloj de la ventana (loadFcd con off), sin desfase.
  const fcdOff = teselas ? 0 : data?.fcd_desfase_s || 0;
  const fr = useMemo(() => {
    if (teselas && data) return [0, data.t_min[data.t_min.length - 1] * 60];
    const r = fcdRange(fcd); return r && [r[0] + fcdOff, r[1] + fcdOff];
  }, [fcd, fcdOff, teselas, data]);
  const slot = data ? Math.min(95, Math.floor((data.hora_inicio * 60 + tSec / 60) / 15)) : 0;

  const onMove = useCallback(e => {
    const z = Math.round(e.viewState.zoom * 4) / 4, p = e.viewState.pitch > 25 ? 1 : 0;
    setCam(c => (c.z === z && c.p === p ? c : { z, p }));
  }, []);
  // inclinar al acercar: solo tras un gesto del usuario, con un estudio cargado y cuando la cámara quedó quieta
  // 300 ms. Sin esto el easeTo peleaba con la rueda, el arrastre y los flyTo del visor, y la cámara se trababa.
  const gesto = useRef({ usuario: false, timer: null });
  const onMoveStart = useCallback(e => {
    clearTimeout(gesto.current.timer);
    if (e.originalEvent) gesto.current.usuario = true;
  }, []);
  const onMoveEnd = useCallback(e => {
    const g = gesto.current;
    clearTimeout(g.timer);
    if (!auto3d || !data || !g.usuario) return;
    const m = e.target;
    g.timer = setTimeout(() => {
      g.usuario = false;
      if (m.isMoving()) return;
      const z = m.getZoom(), p = m.getPitch();
      if (z >= Z3D_IN && p < 20) m.easeTo({ pitch: 55, bearing: (data?.rot_deg || 0) - 25, duration: 900 });
      else if (z < Z3D_OUT && p > 5) m.easeTo({ pitch: 0, bearing: 0, duration: 700 });
    }, 300);
  }, [auto3d, data]);

  const cargarResultado = useCallback(r => {
    setResExp(r);
    if (r?.visor) {
      const d = r.visor;
      setData(d);
      setEsc(d.escenarios[r.resumen?.recomendacion] ? r.resumen.recomendacion : Object.keys(d.escenarios).find(k => k !== 'actual') || 'actual');
      setTSec(d.ventana === 'dia' ? (8 - d.hora_inicio) * 3600 : 60 * 60);
    } else setData(null);
    const c = r?.visor ? vista(r.visor) : r?.red?.centro || circulo.c;
    if (c) mapRef.current?.flyTo({ center: c, zoom: 15.2, pitch: 0, duration: 1200, offset: [200, 0] });
  }, [circulo.c]);
  const [profundo, setProfundo] = useState(false);
  const ctlExp = useRef(null);
  const generar = useCallback(() => {
    setCargando(true); setErrExp(null); setPlay(false); setNombreExp(null);
    ctlExp.current = new AbortController();
    pedirAnalisis(circulo.c, circulo.r, profundo, ctlExp.current)
      .then(r => {
        if (r.estado === 'error') throw new Error(r.detalle);
        if (r.estado === 'calibrado' && r.nudo) { setResExp(null); setNudoId(r.nudo); return; }   // nudo propio calibrado
        cargarResultado(r);
      })
      .catch(e => setErrExp(e.name === 'AbortError' ? (ctlExp.current?.cancelado ? 'cancelado' : 'tiempo de espera agotado') : String(e.message || e)))
      .finally(() => { setCargando(false); ctlExp.current = null; });
  }, [circulo, cargarResultado, profundo]);
  const cancelar = useCallback(() => {
    if (ctlExp.current) { ctlExp.current.cancelado = true; ctlExp.current.abort(); }
  }, []);
  // vuelve al paso 1 desde cualquier resultado (éxito, no soportado o error): limpia capas y aplana la cámara
  const nuevaZona = useCallback(() => {
    cancelar(); setPlay(false); setResExp(null); setData(null); setErrExp(null); setFcd(null);
    setCirculo(x => ({ ...x, c: null }));
    mapRef.current?.easeTo({ pitch: 0, bearing: 0, zoom: Math.min(mapRef.current.getZoom(), 14.5), duration: 600 });
  }, [cancelar]);
  const elegirPreset = useCallback(p => {
    setCirculo({ c: [p.lon, p.lat], r: p.radio_m }); setNombreExp(p.nombre); setErrExp(null);
    if (!p.archivo) {   // cruce guardado sin precalculado (El Cortijo): se analiza en vivo con la API
      setCargando(true);
      pedirAnalisis([p.lon, p.lat], p.radio_m, false)
        .then(r => { if (r.estado === 'error') throw new Error(r.detalle); cargarResultado(r); })
        .catch(e => setErrExp(String(e.message || e)))
        .finally(() => setCargando(false));
      return;
    }
    fetch(`${BASE}explorar/${p.archivo}`).then(r => r.json()).then(cargarResultado).catch(e => setErrExp(String(e)));
  }, [cargarResultado]);
  // enlace directo a un cruce de ejemplo para la demo: ?nudo=explorar&caso=22b1f4bd2c (id) o &caso=apoquindo (parte del nombre)
  const casoUsado = useRef(false);
  useEffect(() => {
    const q = new URLSearchParams(location.search).get('caso');
    if (!q || casoUsado.current || !explorar || !presets.length || !mapStyle) return;
    const norm = x => x.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const p = presets.find(x => x.id === q) || presets.find(x => norm(x.nombre).includes(norm(q)));
    if (p) { casoUsado.current = true; elegirPreset(p); }
  }, [explorar, presets, mapStyle, elegirPreset]);
  const onMapClick = useCallback(e => {
    if (!explorar || cargando || data) return;     // con un estudio a la vista, "Elegir nueva zona" vuelve a marcar
    const c = [e.lngLat.lng, e.lngLat.lat];
    if (!dentroDeSantiago(c)) { setErrExp('el punto está fuera de Gran Santiago'); return; }
    setErrExp(null); setResExp(null); setCirculo(x => ({ ...x, c }));
  }, [explorar, cargando, data]);

  const S = data?.escenarios[esc];
  const A = data?.escenarios.actual;
  const isBase = esc === 'actual';
  const modoEf = modo === 'delta' && isBase ? 'gemelo' : modo;

  const cells = useMemo(() => {
    if (!data) return [];
    const out = [];
    for (const e of data.enlaces) e.celdas.forEach((path, c) => out.push({ path, poly: cellPolygon(path, e.pistas * 3.5), losa: cellPolygon(path, e.pistas * 3.5 + 4), e, c }));
    return out;
  }, [data]);

  // razón v/vlibre media por enlace (gemelo) para colorear los tramos reales (lazos y ramales) mapeados a cada enlace
  const linkR = useCallback((Sx, lid) => {
    const e = data.enlaces.find(x => x.id === lid);
    const ks = Sx.dens[lid][ti];
    return ks.reduce((a, k) => a + ratio(k, e.kc, e.kj), 0) / ks.length;
  }, [data, ti]);
  // cada tramo real (lazos, retornos, salidas) hereda el estado de su enlace del gemelo: misma geometría en todas las vistas
  const asig = useMemo(() => asignarTramos(ev, data?.enlaces), [ev, data]);
  const tramoEnlace = useMemo(() => Object.fromEntries(Object.entries(asig).map(([t, a]) => [t, a.lid])), [asig]);

  const failIds = useMemo(() => new Set((S?.desplazamiento || []).filter(r => !r.cumple).map(r => r.id)), [S]);
  const focusTramo = useCallback(id => {
    const e = data?.enlaces.find(x => x.id === id);
    const p = e ? e.path[Math.floor(e.path.length / 2)] : data?.origenes.find(o => o.id === id)?.pos;
    if (p) mapRef.current?.flyTo({ center: p, zoom: 16, duration: 900, offset: [200, 0] });
  }, [data]);
  const microOn = !!(microVis && fcd?.length && fr && tSec >= fr[0] && tSec <= fr[1] + 30);
  const zonaRef = useRef(null);
  const microZona = useMemo(() => {
    if (!fcd?.length || !data) return null;
    if (zonaRef.current?.k === `${data.id}|${esc}`) return zonaRef.current.z; // estable entre teselas horarias
    const c = vista(data), mo = 111320 * Math.cos((c[1] * Math.PI) / 180), ds = [];
    for (let i = 0; i < fcd.length; i += Math.max(1, Math.floor(fcd.length / 400))) for (const p of fcd[i].path) ds.push(Math.hypot((p[0] - c[0]) * mo, (p[1] - c[1]) * 111320));
    ds.sort((a, b) => a - b);
    const z = { c, r: Math.min(700, ds[Math.floor(ds.length * 0.8)] || 300) };
    if (fcd.length > 200) zonaRef.current = { k: `${data.id}|${esc}`, z };
    return z;
  }, [fcd, data, esc]);

  const cellColor = useCallback(d => {
    const k = S.dens[d.e.id][ti][d.c];
    if (modoEf === 'delta') return deltaColor(ratio(k, d.e.kc, d.e.kj) - ratio(A.dens[d.e.id][ti][d.c], d.e.kc, d.e.kj));
    if (modoEf === 'real') return [...SIN_DATO, 90];
    return ratioColor(ratio(k, d.e.kc, d.e.kj));
  }, [S, A, ti, modoEf]);

  // autos del gemelo (CTM) en toda la ventana; geometría por red y recorrido acumulado por escenario
  const celdasCtm = useMemo(() => (data ? prepararCeldas(data) : []), [data]);
  const recCtm = useMemo(() => (data && S ? recorridos(data, S, celdasCtm) : []), [data, S, celdasCtm]);

  // autos también en lazos, retornos y salidas reales (densidad del enlace del que heredan el color)
  const redTr = useMemo(() => tramosComoEnlaces(ev, data, asig), [ev, data, asig]);
  const celdasTr = useMemo(() => (redTr ? prepararCeldas(redTr) : []), [redTr]);
  const Str = useMemo(() => (redTr && S ? densTramos(redTr, S) : null), [redTr, S]);
  const recTr = useMemo(() => (Str ? recorridos(redTr, Str, celdasTr) : []), [redTr, Str, celdasTr]);

  // medidas escolares ubicadas en los colegios reales (OSM) junto a las calles modeladas
  const medidas = useMemo(() => {
    const ms = S?.medidas_geo || [];
    const cerca = (colegios || []).filter(c => c.cerca);
    if (!cerca.length || !data) return ms;
    const mo = 111320 * Math.cos((data.centro[1] * Math.PI) / 180);
    const d2 = (a, b) => Math.hypot((a[0] - b[0]) * mo, (a[1] - b[1]) * 111320);
    const proyectar = (p, path) => { // punto del trazado más cercano a p
      let best = path[0], bd = Infinity;
      for (let i = 1; i < path.length; i++) for (let k = 0; k <= 10; k++) {
        const q = [path[i - 1][0] + ((path[i][0] - path[i - 1][0]) * k) / 10, path[i - 1][1] + ((path[i][1] - path[i - 1][1]) * k) / 10];
        const d = d2(p, q); if (d < bd) { bd = d; best = q; }
      }
      return best;
    };
    return ms.map(m => {
      if (m.id === 'escalonamiento_escolar') return { ...m, pos: cerca.map(c => c.pos), colegios: cerca.map(c => c.nombre) };
      if (m.id === 'bahia_escolar' && m.pos.length) {
        // la bahía va en la calle donde estaba, frente al colegio real más cercano
        const p0 = m.pos[0];
        const e = data.enlaces.reduce((b, x) => { const d = Math.min(...x.path.map(q => d2(q, p0))); return d < b.d ? { d, x } : b; }, { d: Infinity, x: null }).x;
        const c = cerca.reduce((b, x) => (d2(x.pos, p0) < d2(b.pos, p0) ? x : b), cerca[0]);
        return e ? { ...m, pos: [proyectar(c.pos, e.path)], colegios: [c.nombre] } : m;
      }
      return m;
    });
  }, [S, colegios, data]);

  // ejes de calles: tramos reales (OSM) y, donde no hay, el trazado del modelo
  const ejeReal = useMemo(() => grillaEje((ev?.tramos || []).filter(t => tramoEnlace[t.id] && t.path.length > 1)
    .map(t => ({ pts: t.path, ref: { lid: tramoEnlace[t.id], t } }))), [ev, tramoEnlace]);
  // celdas del modelo válidas como calle: las de enlaces sin tramo real, las que coinciden con uno (<= 15 m) y las que
  // quedan fuera de la cobertura real (> 60 m). Se descarta la franja intermedia: un ramal esquemático desplazado
  // de su versión real, que ya dibuja y anima el tramo OSM.
  const ejeEsquema = useMemo(() => {
    const conReal = new Set(Object.values(tramoEnlace));
    return grillaEje((data?.enlaces || []).flatMap(e => e.celdas.map((pts, c) => ({ pts, ref: { e, c } })).filter(({ pts }) => {
      if (!conReal.has(e.id)) return true;
      const h = ejeReal(pts[Math.floor(pts.length / 2)], 60);
      return !h || h.d <= 15;
    })));
  }, [data, tramoEnlace, ejeReal]);
  // color de la calle bajo cada auto: el mismo que pintan las capas de calles (celda del modelo o tramo real)
  const colorCalle = useCallback((ref, celda) => {
    if (celda && modoEf !== 'real') return cellColor(celda); // la celda del modelo se dibuja encima del tramo real
    if (ref.e) return cellColor(ref);
    if (modoEf === 'real') return ratioColor(ref.t.r?.[slot], 250);
    if (modoEf === 'delta') return deltaColor(linkR(S, ref.lid) - linkR(A, ref.lid));
    return ratioColor(linkR(S, ref.lid), 240);
  }, [cellColor, modoEf, slot, linkR, S, A]);
  const autos = useMemo(() => {
    if (!data || !S || cam.z < 14.75) return [];
    const cajas = cam.p && cam.z >= 16;
    const out = [], lat0 = vista(data)[1], mo = 111320 * Math.cos((lat0 * Math.PI) / 180);
    // en la ventana y zona micro mandan los autos SUMO; fuera de ellas, los del CTM
    const excluir = microOn && microZona ? cel => Math.hypot((cel.mid[0] - microZona.c[0]) * mo, (cel.mid[1] - microZona.c[1]) * 111320) < microZona.r : null;
    // prioridad al quitar superpuestos: SUMO (auto por auto) > tramos reales OSM > trazado del modelo
    const ctm = [];
    if (Str) ctm.push(...autosCtm(redTr, Str, celdasTr, recTr, tSec, ti, { max: 3000 }));
    ctm.push(...autosCtm(data, S, celdasCtm, recCtm, tSec, ti, { excluir }));
    if (microOn) {
      const tF = tSec - fcdOff;
      for (const v of fcd) {
        const ts = v.timestamps;
        if (tF < ts[0] || tF > ts[ts.length - 1]) continue;
        let lo = 0, hi = ts.length - 1;
        while (hi - lo > 1) { const m = (lo + hi) >> 1; if (ts[m] <= tF) lo = m; else hi = m; }
        const a = v.path[lo], b = v.path[Math.min(hi, v.path.length - 1)], dt = ts[hi] - ts[lo] || 1;
        const f = Math.min(1, Math.max(0, (tF - ts[lo]) / dt));
        const dx = (b[0] - a[0]) * mo, dy = (b[1] - a[1]) * 111320, dist = Math.hypot(dx, dy);
        out.push({ p: [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], ux: dist > 0.1 ? dx / dist : 1, uy: dist > 0.1 ? dy / dist : 0, tipo: v.tipo, kmh: (dist / dt) * 3.6 });
      }
    }
    const res = ajustarACalles([...out, ...ctm], ejeReal, ejeEsquema, colorCalle, mo, cajas);
    return res;
  }, [fcd, fcdOff, microOn, microZona, tSec, ti, data, S, celdasCtm, recCtm, cam, redTr, Str, celdasTr, recTr, ejeReal, ejeEsquema, colorCalle]);


  const capasExplorar = useMemo(() => {
    if (!explorar) return [];
    const L = [];
    const enl = !data && resExp?.red?.enlaces;
    if (enl) L.push(new PathLayer({
      id: 'red-osm', data: enl, getPath: e => e.coords, widthUnits: 'pixels', getWidth: e => (e.principal ? 7 : 5),
      getColor: e => (e.principal ? [167, 139, 250, 230] : [150, 162, 178, 200]), capRounded: true, jointRounded: true, parameters: FLAT,
    }));
    if (circulo.c) L.push(new ScatterplotLayer({
      id: 'circulo', data: [circulo], getPosition: d => d.c, getRadius: d => d.r, radiusUnits: 'meters', stroked: true, filled: true,
      getFillColor: [198, 244, 50, cargando ? 30 : 14], getLineColor: [198, 244, 50, 220], lineWidthMinPixels: 2,
      parameters: FLAT, updateTriggers: { getRadius: [circulo.r], getFillColor: [cargando] },
    }));
    return L;
  }, [explorar, circulo, data, resExp, cargando]);

  const capasBase = useMemo(() => {
    if (!data || !S) return capasExplorar;
    const L = [...capasExplorar];
    // tramos reales OSM (lazos, retornos, salidas) en todas las vistas: dato real o estado heredado del enlace del gemelo
    if (ev) {
      const tr = ev.tramos;
      L.push(new PathLayer({
        id: 'real-halo', data: tr, getPath: t => t.path, widthUnits: 'pixels', getWidth: t => (modoEf === 'real' || tramoEnlace[t.id] ? 11 : 0), capRounded: true, jointRounded: true,
        getColor: modoEf === 'real' ? [56, 189, 248, 45] : [110, 122, 138, 70], updateTriggers: { getColor: [modoEf], getWidth: [modoEf, tramoEnlace] }, parameters: FLAT,
      }));
      L.push(new PathLayer({
        id: 'real', data: tr, getPath: t => t.path, widthUnits: 'pixels', capRounded: true, jointRounded: true, pickable: true,
        getWidth: t => (modoEf !== 'real' && !tramoEnlace[t.id] ? 2.5 : t.tipo.startsWith('motorway') && !t.tipo.endsWith('link') ? 6 : 5),
        getColor: t => {
          if (modoEf === 'real') return ratioColor(t.r?.[slot], 250);
          const lid = tramoEnlace[t.id];
          if (!lid) return [120, 132, 148, 120]; // sentido o calle no simulada por el gemelo
          if (modoEf === 'delta') return deltaColor(linkR(S, lid) - linkR(A, lid));
          return ratioColor(linkR(S, lid), 240);
        },
        updateTriggers: { getColor: [modoEf, slot, esc, ti, data.id, tramoEnlace], getWidth: [modoEf, tramoEnlace] },
        parameters: FLAT,
      }));
    }
    if (cam.p && modoEf !== 'real') {
      // relieve de las calles modeladas en 3D: losa de calzada con solera (0,7 m), bajo las celdas planas
      L.push(new SolidPolygonLayer({
        id: 'losa', data: cells, getPolygon: d => d.losa, extruded: true, getElevation: 0.7,
        getFillColor: d => (d.e.aledana ? [70, 80, 94, 255] : [58, 66, 78, 255]),
        material: { ambient: 0.45, diffuse: 0.7, shininess: 6 }, opacity: 1,
      }));
    }
    if (modoEf !== 'real') {
      // calles modeladas: halo claro uniforme + borde oscuro, para que se lean sobre el mapa base atenuado
      L.push(new PathLayer({
        id: 'halo', data: data.enlaces, getPath: e => e.path, widthUnits: 'pixels', getWidth: e => (e.pistas > 1 ? 14 : 11),
        getColor: e => (e.aledana ? [150, 162, 178, 110] : [110, 122, 138, 90]), capRounded: true, jointRounded: true, parameters: FLAT,
      }));
      L.push(new PathLayer({
        id: 'casing', data: data.enlaces, getPath: e => e.path, widthUnits: 'pixels', getWidth: e => (e.pistas > 1 ? 10 : 7.5),
        getColor: [24, 29, 37, 255], capRounded: true, jointRounded: true, parameters: FLAT,
      }));
      L.push(new PathLayer({
        id: 'celdas', data: cells, getPath: d => d.path, widthUnits: 'pixels',
        getWidth: d => (d.e.pistas > 1 ? 7 : 5), pickable: true, autoHighlight: true, highlightColor: [255, 255, 255, 90],
        getColor: cellColor, opacity: 1, parameters: FLAT,
        updateTriggers: { getColor: [esc, ti, data.id, modoEf] },
      }));
      // densidad: color de la calle (macro) y autos (micro); sin muro 3D para no tapar el modelo
    }
    L.push(new ColumnLayer({
      id: 'cola-origen', data: data.origenes, getPosition: o => o.pos, diskResolution: 24, radius: 26,
      extruded: true, pickable: true,
      getElevation: o => (S.cola_origen[o.id][ti] || 0) * 1.5,
      getFillColor: o => ((S.cola_origen[o.id][ti] || 0) > 1 ? [235, 72, 72, 220] : [92, 110, 128, 150]),
      updateTriggers: { getElevation: [esc, ti, data.id], getFillColor: [esc, ti, data.id] },
    }));
    L.push(new TextLayer({
      id: 'etiquetas', data: data.origenes.map((o, i, a) => ({ ...o, k: a.slice(0, i).filter(q => Math.hypot(q.pos[0] - o.pos[0], q.pos[1] - o.pos[1]) < 0.003).length })),
      getPosition: o => o.pos, getText: o => o.nombre,
      getSize: 12, getColor: [220, 226, 232], getPixelOffset: o => (o.k % 2 ? [14, 2] : [0, -18 - 15 * o.k]), getTextAnchor: o => (o.k % 2 ? 'start' : 'middle'), fontFamily: 'Inter, system-ui, sans-serif',
      characterSet: 'auto', outlineWidth: 3, outlineColor: [11, 15, 20], fontSettings: { sdf: true }, parameters: FLAT,
    }));
    if (fcd && microVis) {
      if (microZona) {
        L.push(new ScatterplotLayer({
          id: 'zona-micro', data: [microZona], getPosition: z => z.c, getRadius: z => z.r, radiusUnits: 'meters',
          stroked: true, filled: true, getFillColor: [167, 139, 250, microOn ? 14 : 6], getLineColor: [167, 139, 250, microOn ? 200 : 90],
          lineWidthMinPixels: 1.5, parameters: FLAT,
        }));
        L.push(new TextLayer({
          id: 'zona-micro-txt', data: [microZona], getPosition: z => [z.c[0], z.c[1] - z.r / 111320], getText: () => 'VISTA DETALLADA: cada auto simulado uno a uno', characterSet: 'auto',
          getSize: 11.5, getColor: [196, 181, 253], getPixelOffset: [0, 14], fontFamily: 'Inter, system-ui, sans-serif', fontWeight: 600,
          outlineWidth: 3, outlineColor: [11, 15, 20], fontSettings: { sdf: true }, parameters: FLAT,
        }));
      }
    }
    return L;
  }, [data, S, A, ev, cells, ti, esc, fcd, microOn, microVis, microZona, modoEf, slot, tramoEnlace, linkR, cellColor, cam.p, capasExplorar]);

  // Autos: única capa que cambia en cada cuadro. Va aparte para que deck.gl no reconstruya el resto de las capas
  // 24 veces por segundo. Sin picking mientras corre la animación (el picking redibuja un búfer extra por cuadro).
  const capasAutos = useMemo(() => {
    if (!data || !S || !autos.length) return [];
    const L = [];
    if (autos.length) {
      {
        // autos (SUMO en la zona y ventana micro, CTM en el resto) como objetos: caja orientada según su rumbo, color = velocidad
        if (cam.p && cam.z >= 16) L.push(new SolidPolygonLayer({
          id: 'autos', data: autos.filter(v => v.poly), getPolygon: v => v.poly, extruded: true,
          getElevation: v => (v.tipo === 'bus' ? 3.2 : 1.6), getFillColor: v => v.color, pickable: !play,
          material: { ambient: 0.7, diffuse: 0.5 },
        }));
        else L.push(new ScatterplotLayer({
          id: 'autos-punto', data: autos, getPosition: v => v.p, getRadius: v => (v.tipo === 'peaton' ? 0.6 : 2.4), radiusUnits: 'meters',
          radiusMinPixels: 2, radiusMaxPixels: 4, getFillColor: v => (v.tipo === 'peaton' ? [255, 255, 255, 220] : v.color),
          parameters: FLAT,
        }));
      }
    }
    return L;
  }, [data, S, autos, cam.p, cam.z, play]);

  const capasSup = useMemo(() => {
    if (!data || !S) return [];
    const L = [];
    // tramos que trasladan el taco: encima de las calles (antes quedaban tapados), bajo los pines de medidas
    L.push(new PathLayer({
      id: 'traslado', data: data.enlaces.filter(e => failIds.has(e.id)), getPath: e => e.path, widthUnits: 'pixels',
      getWidth: 22, getColor: [235, 72, 72, 120], capRounded: true, jointRounded: true, parameters: FLAT,
    }));
    // segunda señal además del color: borde punteado sobre cada tramo que traslada el taco
    L.push(new PathLayer({
      id: 'traslado-trazo', data: data.enlaces.filter(e => failIds.has(e.id)), getPath: e => e.path, widthUnits: 'pixels',
      getWidth: 3, getColor: [255, 214, 214, 230], getDashArray: [3, 2], dashJustified: true,
      extensions: [new PathStyleExtension({ dash: true })], parameters: FLAT,
    }));
    if (colegios?.length) {
      // colegios reales: destacados los que están junto a una calle modelada (su entrada y salida frena esa calle)
      L.push(new ScatterplotLayer({
        id: 'colegios', data: colegios, getPosition: c => [...c.pos, 3], getRadius: c => (c.cerca ? 8 : 4.5), radiusUnits: 'pixels',
        stroked: true, getFillColor: c => (c.cerca ? [96, 165, 250, 255] : [96, 165, 250, 110]), getLineColor: [11, 15, 20, 255],
        lineWidthUnits: 'pixels', getLineWidth: c => (c.cerca ? 2 : 1), pickable: true, parameters: { depthCompare: 'always' },
      }));
      if (cam.z >= 15) L.push(new TextLayer({
        id: 'colegios-txt', data: colegios.filter(c => c.cerca), getPosition: c => [...c.pos, 3], getText: c => c.nombre.replace(/\s*\(.*\)$/, ''),
        getSize: 11, getColor: [191, 219, 254], getPixelOffset: [0, -16], fontFamily: 'Inter, system-ui, sans-serif', fontWeight: 600,
        characterSet: 'auto', outlineWidth: 3, outlineColor: [11, 15, 20], fontSettings: { sdf: true }, parameters: { depthCompare: 'always' },
      }));
    }
    if (!isBase && medidas.length) {
      const pins = medidas.flatMap((m, i) => m.pos.map(p => ({ p, n: i + 1, m })));
      L.push(new ScatterplotLayer({
        id: 'medidas', data: pins, getPosition: d => [...d.p, 6], getRadius: 12, radiusUnits: 'pixels', stroked: true,
        getFillColor: [198, 244, 50, 255], getLineColor: [11, 15, 20, 255], lineWidthUnits: 'pixels', getLineWidth: 2.5,
        pickable: true, parameters: { depthCompare: 'always' },
      }));
      L.push(new TextLayer({
        id: 'medidas-n', data: pins, getPosition: d => [...d.p, 6], getText: d => String(d.n), getSize: 13, fontWeight: 800,
        getColor: [11, 15, 20], fontFamily: 'Inter, system-ui, sans-serif', parameters: { depthCompare: 'always' },
      }));
    }
    return L;
  }, [data, S, failIds, colegios, cam.z, isBase, medidas]);
  const layers = useMemo(() => [...capasBase, ...capasAutos, ...capasSup], [capasBase, capasAutos, capasSup]);

  const getTooltip = useCallback(({ object, layer }) => {
    if (!object || !data || !S) return null;
    if (layer.id === 'celdas' || layer.id === 'muros') {
      const { e, c } = object;
      const k = S.dens[e.id][ti][c], r = ratio(k, e.kc, e.kj);
      const ra = ratio(A.dens[e.id][ti][c], e.kc, e.kj);
      const obs = ev?.enlaces?.[e.id]?.r?.[slot];
      return {
        html: `<div class="tt-tag sim">SIMULACIÓN · ${S.etiqueta}</div><b>${e.nombre}</b><br/>Celda ${c + 1}/${e.celdas.length} · ${e.pistas} pistas · ${e.vel_kmh} km/h${e.aledana ? ' · calle vecina' : ''}`
          + `<br/>${clase(r).l}: ${fmt(r * 100)} % de la vel. libre · ${fmt(k, 1)} veh/km/pista`
          + (isBase ? '' : `<br/>Actual: ${fmt(ra * 100)} % (${r - ra >= 0 ? '+' : ''}${fmt((r - ra) * 100)} pts)`)
          + `<br/>Fila del tramo ${fmt(S.fila_m[e.id][ti])} m`
          + (obs != null ? `<div class="tt-tag real">DATO REAL · Mapbox</div>${fmt(obs * 100)} % de la vel. libre a esta hora` : ''),
        className: 'tip',
      };
    }
    if (layer.id === 'real') {
      const r = object.r?.[slot];
      const lid = tramoEnlace[object.id];
      return {
        html: `<div class="tt-tag real">DATO REAL · ${object.fuente === 'tomtom' ? 'TomTom' : 'Mapbox'}</div><b>${object.nombre}</b><br/>${r != null ? `${clase(r).l}: ${fmt(r * 100)} % de la vel. libre (${fmt(r * object.ff_kmh)} km/h)` : 'Sin dato en esta franja'}<br/>${fmt(object.largo_m)} m · promedio lun–vie`
          + (lid ? `<div class="tt-tag sim">SIMULACIÓN · ${S.etiqueta}</div>${data.enlaces.find(e => e.id === lid)?.nombre || lid}: ${fmt(linkR(S, lid) * 100)} % de la vel. libre`
            + `<br/><span style="color:#8a97a6">${asig[object.id].metodo === 'mapeo' ? 'Tramo calibrado contra este enlace' : 'Toma el estado del tramo simulado más cercano en el mismo sentido'}</span>`
            : `<div class="tt-tag sim">SIMULACIÓN</div><span style="color:#8a97a6">Sentido o calle que no simulamos</span>`),
        className: 'tip',
      };
    }
    if (layer.id === 'colegios') {
      const c = object;
      return { html: `<div class="tt-tag">COLEGIO · OpenStreetMap</div><b>${c.nombre}</b><br/>${c.cerca ? `A ${fmt(c.d_calle_m)} m de ${c.calle}: su entrada y salida de alumnos frena esa calle (variable física del entorno que el modelo considera).` : `A ${fmt(c.d_calle_m)} m de la calle modelada más cercana: contexto, no afecta directamente el cruce.`}`, className: 'tip' };
    }
    if (layer.id === 'medidas') {
      const m = object.m;
      return { html: `<div class="tt-tag sim">MEDIDA ${object.n} · ${S.etiqueta}</div><b>${m.nombre}</b><br/>${m.descripcion}${m.permisos?.length ? `<br/><span style="color:#8a97a6">Permisos: ${m.permisos.join('; ')}</span>` : ''}`, className: 'tip' };
    }
    if (layer.id === 'autos') {
      return { html: `<div class="tt-tag sim">VISTA DETALLADA</div>${object.tipo === 'bus' ? 'Bus' : 'Auto'} a ${fmt(object.kmh)} km/h`, className: 'tip' };
    }
    if (layer.id === 'cola-origen') {
      return { html: `<b>${object.nombre}</b><br/>Vehículos esperando para entrar: ${fmt(S.cola_origen[object.id][ti])}`, className: 'tip' };
    }
    return null;
  }, [data, S, A, ti, ev, slot, isBase, tramoEnlace, asig, linkR]);

  if (err) return <div className="error">{err}</div>;
  const selector = index && (
    <label className="field">Cruces guardados
      <select value={nudoId || ''} onChange={e => setNudoId(e.target.value)}>
        {explorar && <option value={EXPLORAR}>Otro cruce (análisis con IA)</option>}
        <optgroup label="Cruces guardados">
          {index.nudos.map(n => <option key={n.id} value={n.id} title={n.nombre}>{nombreCorto(n)}</option>)}
        </optgroup>
      </select>
    </label>
  );
  // función destacada, fuera de la lista: analizar cualquier cruce de Santiago con IA
  const botonExplorar = index && !explorar && (
    <button className="cta-explorar" onClick={() => setNudoId(EXPLORAR)}>
      <span className="cta-ia">IA</span>
      <span><b>Analizar otro cruce de Santiago</b><small>Marca un cruce en el mapa: arma la red, simula hoy vs propuesta y redacta la ficha</small></span>
      <b aria-hidden="true">→</b>
    </button>
  );
  const explorarPanel = (
    <Explorar circulo={circulo} setRadio={r => setCirculo(x => ({ ...x, r }))} onGenerar={generar} cargando={cargando}
      profundo={profundo} setProfundo={setProfundo} error={errExp} res={resExp} presets={presets} onPreset={elegirPreset}
      onNueva={nuevaZona} onCancelar={cancelar} nombre={nombreExp} />
  );
  if (!mapStyle) return <div className="loading"><Logo size={40} /><span>Cargando…</span></div>;

  const k = S?.kpi || {}, ka = A?.kpi || {};
  const sys = s => s.serie.en_red.map((v, i) => v + s.serie.en_origen[i]);
  const ver3d = () => {
    setAuto3d(true);
    mapRef.current?.flyTo({ center: microZona?.c || vista(data), zoom: 16.6, pitch: 62, bearing: (data.rot_deg || 0) - 35, duration: 1600, offset: [200, 40] });
  };
  const focusMedida = m => m.pos[0] && mapRef.current?.flyTo({ center: m.pos[0], zoom: 16.8, pitch: 50, duration: 1000, offset: [200, 0] });
  const verMicro = () => {
    if (!fr) return;
    setMicroVis(true); if (!teselas) setTSec(fr[0]); setSpeed(10); setPlay(true);
    mapRef.current?.flyTo({ center: microZona?.c || vista(data), zoom: 16.4, pitch: 58, bearing: (data.rot_deg || 0) - 25, offset: [200, 0] });
  };
  // gemelo vs real por enlace a la hora actual (escenario actual = lo que debería parecerse a lo medido)
  const calib = ev && A && Object.keys(ev.enlaces || {}).length ? data.enlaces.filter(e => ev.enlaces[e.id]).map(e => {
    const g = linkR(A, e.id), o = ev.enlaces[e.id].r[slot];
    return { id: e.id, nombre: e.nombre, g, o, d: o == null ? null : g - o };
  }) : null;
  const mae = calib ? calib.filter(c => c.d != null).reduce((a, c, _, arr) => a + Math.abs(c.d) / arr.length, 0) : null;

  return (
    <div className={`app ${data && S && !panelAbierto ? 'panel-min' : ''}`}>
      <Map
        ref={mapRef}
        initialViewState={{ longitude: data?.centro[0] ?? (BBOX.lon[0] + BBOX.lon[1]) / 2, latitude: data?.centro[1] ?? (BBOX.lat[0] + BBOX.lat[1]) / 2, zoom: 14.6, pitch: 0 }}
        mapStyle={mapStyle}
        transformRequest={transformRequest}
        maxPitch={65}
        onLoad={e => { window.__map = e.target; addBuildings(e.target); }}
        onStyleData={e => e.target.isStyleLoaded() && addBuildings(e.target)}
        onMove={onMove}
        onMoveStart={onMoveStart}
        onMoveEnd={onMoveEnd}
        onClick={onMapClick}
        cursor={explorar && !data ? 'crosshair' : undefined}
      >
        <NavigationControl position="bottom-right" visualizePitch />
        <DeckOverlay layers={layers} getTooltip={getTooltip} />
      </Map>
      <button className="planes-btn" onClick={() => setPlanes(true)}>Planes y precios</button>
      {planes && <Planes onClose={() => setPlanes(false)} />}

      {explorar && !data && (
        <aside className="panel">
          <header className="brand">
            <Logo size={34} />
            <div><h1>Cauce</h1><div className="slogan">Que el taco no se desborde</div></div>
            <ModeBadge tipo="sim" />
          </header>
          {selector}
          {explorarPanel}
        </aside>
      )}
      {data && S && (<>
        <aside className={`panel ${panelAbierto ? '' : 'min'}`}>
          <header className="brand">
            <Logo size={34} />
            <div>
              <h1>Cauce</h1>
              <div className="slogan">Que el taco no se desborde</div>
            </div>
            <button className="plegar" onClick={() => setPanelAbierto(v => !v)} aria-expanded={panelAbierto}
              title={panelAbierto ? 'Plegar panel: más mapa' : 'Abrir panel'}>{panelAbierto ? '‹' : '›'}</button>
          </header>
          <div className="seg mode" role="group" aria-label="Colorear el mapa por">
            <button className={modoEf === 'gemelo' ? 'on sim' : ''} aria-pressed={modoEf === 'gemelo'} onClick={() => setModo('gemelo')} title="Velocidad simulada en cada calle"><i className="dot sim" />Simulación</button>
            {!isBase && <button className={modo === 'delta' ? 'on delta' : ''} aria-pressed={modo === 'delta'} onClick={() => setModo('delta')} title="Verde: la calle mejora con la propuesta; rojo: empeora">Comparar con hoy</button>}
            {ev && <button className={modoEf === 'real' ? 'on real' : ''} aria-pressed={modoEf === 'real'} onClick={() => setModo('real')} title="Velocidades medidas por Mapbox, promedio de días hábiles del 5 al 9 de octubre de 2026 (no son de hoy)"><i className="dot real" />Mediciones oct 2026</button>}
          </div>
          {!panelAbierto && <div className="min-resumen" onClick={() => setPanelAbierto(true)} {...teclado(() => setPanelAbierto(true))} aria-label="Abrir panel">
            <b>{S.etiqueta}</b>{!isBase && <span className={`num ${pct(k.demora_total_vehh, ka.demora_total_vehh) < 0 ? 'good' : 'bad'}`}> {fmt(pct(k.demora_total_vehh, ka.demora_total_vehh))} % demora</span>}
          </div>}
          {panelAbierto && <>
          {selector}
          {botonExplorar}
          {explorar && explorarPanel}
          <div className="seg ventana" role="group" aria-label="Ventana simulada">
            <button className={data.ventana !== 'dia' ? 'on' : ''} aria-pressed={data.ventana !== 'dia'} onClick={() => setVentana('am')}>Punta mañana <small>06:30–09:30</small></button>
            <button className={pm ? 'on' : ''} aria-pressed={pm} disabled={!index.nudos.find(n => n.id === nudoId)?.dia}
              onClick={() => { setVentana('pm'); setTSec(t => (data.ventana === 'dia' ? (17.5 - data.hora_inicio) * 3600 : t)); }} title="Misma simulación del día completo, de 16:00 a 20:00">Punta tarde <small>16:00–20:00</small></button>
            <button className={data.ventana === 'dia' && !pm ? 'on' : ''} aria-pressed={data.ventana === 'dia' && !pm} disabled={!index.nudos.find(n => n.id === nudoId)?.dia}
              onClick={() => setVentana('dia')} title="Misma simulación de 00:00 a 24:00">Día completo <small>24 h</small></button>
          </div>

          <Seccion titulo="Escenario" nota={`mismos autos que hoy, ${pm ? 'punta tarde' : data.ventana === 'dia' ? 'día completo' : 'punta mañana'}`}>
          <div className="escs">
            {Object.entries(data.escenarios).map(([id, s]) => {
              // en punta tarde: cifras del periodo 16–20 h del día completo
              const per = pm ? (x => data.resumen_periodos?.find(f => f.periodo === 'punta_pm' && f.escenario === x)) : null;
              const kx = per ? { demora_total_vehh: per(id)?.demora_total_vehh, completados_punta: per(id)?.completados } : s.kpi;
              const kb = per ? { demora_total_vehh: per('actual')?.demora_total_vehh } : ka;
              const p = id === 'actual' ? null : pct(kx.demora_total_vehh, kb.demora_total_vehh);
              const ok = per ? per(id)?.no_traslada : s.kpi?.no_desplaza_taco;
              const dh = kx.demora_total_vehh - kb.demora_total_vehh;            // horas de espera, todos los autos
              const dv = kx.completados_punta ? (dh * 3600) / kx.completados_punta : null; // segundos por viaje
              const viable = id === 'actual' ? null : p < -0.5 && ok !== false;
              const motivo = ok === false ? 'traslada el taco a calles vecinas' : p > 0.5 ? 'aumenta la demora' : 'no cambia la demora en este horario';
              return (
                <button key={id} className={`esc ${id === esc ? 'on' : ''} ${viable === false ? 'noviable' : ''}`} aria-pressed={id === esc} onClick={() => setEsc(id)}>
                  <span className="esc-name">{s.etiqueta}</span>
                  <span className="esc-meta">
                    {id === 'actual' ? <span className="chip">hoy, sin cambios</span> : <>
                      <span className={`num ${p < 0 ? 'good' : 'bad'}`}>{p > 0 ? '+' : ''}{fmt(p)} % demora</span>
                      <span className="esc-t">{dh > 0 ? '+' : dh < 0 ? '−' : '±'}{fmt(Math.abs(dh))} h de espera{dv != null ? ` · ${dv > 0 ? '+' : '−'}${fmt(Math.abs(dv), 1)} s por viaje` : ''}</span>
                    </>}
                  </span>
                  {viable != null && <span className={`viab ${viable ? 'ok' : 'bad'}`}>{viable ? 'Viable: baja la demora sin trasladar el taco' : `No viable: ${motivo}`}</span>}
                </button>
              );
            })}
          </div>
          </Seccion>

          <div className={`prop ${isBase ? 'prop-base' : ''}`}>
            <div className="prop-head">{isBase ? 'Situación actual' : 'Qué cambia en este escenario'}</div>
            {isBase ? <div className="prop-msg">Sin medidas: así opera hoy el nudo con la demanda de {data.ventana === 'dia' ? 'un día hábil completo' : 'punta AM'}. Es la base contra la que se compara cada propuesta.</div> : (
              <ol className="prop-list">
                {medidas.map((m, i) => (
                  <li key={m.id} onClick={() => focusMedida(m)} {...teclado(() => focusMedida(m))} title={m.descripcion}>
                    <span className="pin">{i + 1}</span>
                    <span><b>{m.nombre}</b><small>{m.descripcion}</small></span>
                  </li>
                ))}
              </ol>
            )}
            {!isBase && <div className="prop-note">Los números están marcados en el mapa. Misma demanda que el actual.</div>}
          </div>

          <NoTraslado S={S} isBase={isBase} tol={data.prueba_tol} onFocus={focusTramo} />
          {!explorar && <button className="informe-btn" onClick={() => informeNudo(data, esc)}>Descargar informe <small>{isBase && data.escenarios.propuesta ? data.escenarios.propuesta.etiqueta : S.etiqueta}: demora, no traslado y costo en UF</small></button>}

          <Seccion titulo="Indicadores" nota={data.ventana === 'dia' ? 'día completo 00–24 h, determinista' : 'punta AM, determinista'}>
          <div className="kpis">
            <Kpi label="Demora total (horas de espera)" value={k.demora_total_vehh} base={isBase ? null : ka.demora_total_vehh} unit=" h"
              note={k.demora_total_mc_mediana != null ? `Monte Carlo p10–p90: ${fmt(k.demora_total_p10)}–${fmt(k.demora_total_p90)}` : null} />
            <Kpi label="Demora en calles vecinas" value={k.demora_aledanas_vehh} base={isBase ? null : ka.demora_aledanas_vehh} d={1} unit=" h" />
            <Kpi label="Viajes completados" value={k.completados_punta} base={isBase ? null : ka.completados_punta} better="higher" />
            <Kpi label="Viajes pendientes" value={k.pendientes_punta} base={isBase ? null : ka.pendientes_punta} note={`al cierre ${clock(data.hora_inicio, data.fin_punta_min)}`} />
          </div>
          {!isBase && (
            <div className="extra">
              Ahorro anual {fmt(k.ahorro_vehh_anual)} horas de espera · cambio en peajes de la punta {fmt(k.delta_ingresos_peaje_clp_punta)} CLP
              {k.medidas_sin_costo ? ` · sin costo cargado: ${k.medidas_sin_costo}` : ''}
            </div>
          )}
          </Seccion>

          {data.resumen_periodos && (<Seccion titulo="Por periodo del día" nota={isBase ? 'actual' : 'vs actual'}>
            <table className="calib periodos">
              <thead><tr><th>Periodo</th><th>Demora</th>{!isBase && <th>vs hoy</th>}{!isBase && <th>Traslado</th>}</tr></thead>
              <tbody>
                {data.periodos.map(p => {
                  const x = data.resumen_periodos.find(f => f.periodo === p.id && f.escenario === esc);
                  const b = data.resumen_periodos.find(f => f.periodo === p.id && f.escenario === 'actual');
                  if (!x) return null;
                  const dv = b && b.demora_total_vehh >= 5 ? pct(x.demora_total_vehh, b.demora_total_vehh) : null;
                  return (
                    <tr key={p.id} onClick={() => setTSec((p.desde_h - data.hora_inicio) * 3600)} {...teclado(() => setTSec((p.desde_h - data.hora_inicio) * 3600))} title={x.calles_con_traslado ? `Traslado en: ${x.calles_con_traslado}` : ''}>
                      <td>{p.id.replace('_', ' ')} <small>{clock(0, p.desde_h * 60)}–{clock(0, p.hasta_h * 60)}</small></td>
                      <td>{fmt(Math.max(0, x.demora_total_vehh))} h</td>
                      {!isBase && <td className={dv != null && dv > 0 ? 'bad' : ''}>{dv == null ? '–' : `${dv > 0 ? '+' : ''}${fmt(dv)} %`}</td>}
                      {!isBase && <td className={x.no_traslada === false ? 'bad' : ''}>{x.no_traslada == null ? '–' : x.no_traslada ? 'no' : 'sí'}</td>}
                    </tr>
                  );
                })}
              </tbody>
            </table>
            <div className="kpi-note">Fuera de 06:30–09:30 la demanda es un perfil horario [SUPUESTO] (configs/dia/). Clic en un periodo para ir a esa hora.</div>
          </Seccion>)}

          <Seccion titulo="Vehículos en el sistema" abierta={false}>
          <Sparkline
            t={data.t_min} h0={data.hora_inicio} cursor={ti} onPick={setTi}
            series={isBase ? [{ name: 'Actual', values: sys(A), color: 'var(--sim)' }]
              : [{ name: S.etiqueta, values: sys(S), color: 'var(--sim)' }, { name: 'Actual', values: sys(A), color: 'var(--muted)' }]}
          />
          </Seccion>

          {calib && (<Seccion titulo="Simulación vs mediciones" nota={`a las ${clock(data.hora_inicio, tSec / 60)}`} abierta={false}>
            <div className="calib-head"><ModeBadge tipo="sim" small /> escenario actual <span className="vs">vs</span> <ModeBadge tipo="real" small /> promedio lun–vie</div>
            <table className="calib">
              <thead><tr><th>Tramo</th><th>Simulado</th><th>Medido</th><th>Dif.</th></tr></thead>
              <tbody>
                {calib.map(c => (
                  <tr key={c.id} onClick={() => focusTramo(c.id)} {...teclado(() => focusTramo(c.id))} title={c.nombre}>
                    <td>{c.nombre.replace(/\s*\(.*\)$/, '')}</td>
                    <td><i style={{ background: rgb(ratioColor(c.g)) }} />{fmt(c.g * 100)} %</td>
                    <td><i style={{ background: rgb(ratioColor(c.o)) }} />{fmt(c.o == null ? null : c.o * 100)} %</td>
                    <td className={c.d != null && Math.abs(c.d) > 0.25 ? 'bad' : ''}>{c.d == null ? 'n/d' : `${c.d > 0 ? '+' : ''}${fmt(c.d * 100)}`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="kpi-note">% de la velocidad libre. Error medio {fmt(mae * 100)} pts. Dif. &gt; 25 pts en rojo: ahí la simulación todavía no reproduce lo medido (sin conteos de autos; ver SUPUESTOS.md).</div>
          </Seccion>)}

          {!explorar && ev?.caso && <a className="evid" href={evidenciaHref(nudoId, ev.caso, evidLocal)}>
            <ModeBadge tipo="real" small /> <span>Ver velocidades medidas · semana 5–11 oct 2026</span><b>→</b>
          </a>}
          <div className="warn">
            Supuestos: demandas, giros y capacidades no calibrados con conteos; ver SUPUESTOS.md.
            {mapStyle === BLANK_STYLE ? ' Mapa base no disponible (sin conexión).' : ''}
          </div>
          </>}
        </aside>

        <div className="topbar">
          <div className="seg">
            <button onClick={ver3d} title="Acerca la cámara al cruce en 3D: edificios y cada auto simulado">Ver en 3D</button>
            <button className={auto3d ? 'on' : ''} aria-pressed={auto3d} onClick={() => setAuto3d(v => !v)} title="Inclina el mapa al acercar y lo aplana al alejar">Inclinar al acercar</button>
          </div>
        </div>

        <div className="timebar">
          <button className="play" onClick={() => setPlay(p => !p)} aria-label={play ? 'Pausar' : 'Reproducir'}>
            <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" fill="currentColor">{play ? <><rect x="3" y="2" width="3.6" height="12" rx="1" /><rect x="9.4" y="2" width="3.6" height="12" rx="1" /></> : <path d="M4 2.2v11.6a.8.8 0 0 0 1.2.7l9.6-5.8a.8.8 0 0 0 0-1.4L5.2 1.5A.8.8 0 0 0 4 2.2z" />}</svg>
          </button>
          <div className="clock-big">{clock(data.hora_inicio, tSec / 60)}</div>
          <div className="tl">
            <input type="range" min={rango[0]} max={rango[1]} step={1} value={Math.min(rango[1], Math.max(rango[0], tSec))} onChange={e => setTSec(+e.target.value)} aria-label="Hora" />
            <div className="tl-ticks">{(() => { const paso = (rango[1] - rango[0]) / 60 > 300 ? 180 : 60; const out = []; for (let m = Math.ceil(rango[0] / 60 / paso) * paso; m <= rango[1] / 60; m += paso) out.push(m); return out; })().map(m => <span key={m} style={{ left: `${rel(m * 60)}%` }}>{clock(data.hora_inicio, m)}</span>)}
              {!pm && data.fin_punta_min && data.fin_punta_min < data.t_min[data.t_min.length - 1] && <span className="tl-vaciado" aria-hidden="true" style={{ left: `${rel(data.fin_punta_min * 60)}%`, right: 0 }} title="Después del cierre de la punta: los autos que quedan terminan de salir" ><em>vaciado</em></span>}
            </div>
          </div>
          <div className="live">
            <span><b>{fmt(S.serie.en_red[ti])}</b> en red</span>
            <span><b>{fmt(S.serie.en_origen[ti])}</b> esperando</span>
            <span><b>{fmt(S.serie.completados[ti])}</b> completados</span>
          </div>
          <select value={speed} onChange={e => setSpeed(+e.target.value)} aria-label="Velocidad">
            <option value={10}>10x</option><option value={30}>30x</option><option value={120}>120x</option><option value={600}>600x</option>
          </select>
        </div>

        <details className="legend-box" open>
          <summary>Leyenda</summary>
          {modoEf === 'delta' ? (<>
            <div className="lg-title"><ModeBadge tipo="sim" small /> {S.etiqueta} vs actual</div>
            <div className="lg-row"><span><i style={{ background: rgb(DELTA.mejora) }} />Mejora</span><span><i style={{ background: rgb(DELTA.igual) }} />Sin cambio</span><span><i style={{ background: rgb(DELTA.empeora) }} />Empeora</span></div>
            <div className="lg-note">Color de la calle = cambio de velocidad vs actual</div>
          </>) : (<>
            <div className="lg-title"><ModeBadge tipo={modoEf === 'real' ? 'real' : 'sim'} small /> % de la velocidad libre</div>
            <div className="lg-row">{CLASES.map(c => <span key={c.l}><i style={{ background: rgb(c.c) }} />{c.l}</span>)}</div>
            <div className="lg-note">{modoEf === 'real' ? 'Mapbox, promedio lun–vie 5–9 oct 2026, franja de 15 min' : 'Color de la calle = velocidad simulada · autos = vehículos simulados · mismos cortes que lo medido'}</div>
          </>)}
          <div className="lg-row lg-extra">
            {modoEf !== 'real' && <span><i className="mod" />Calle modelada (halo claro = calle vecina vigilada)</span>}
            {modoEf !== 'real' && <span><i className="nosim" />Sentido no simulado</span>}
            {!isBase && <span><i className="pinl">1</i>Medida de la propuesta</span>}
            <span><i className="tras" />Traslada taco</span>
            {fcd && <span><i className="mic" />Vista detallada (auto por auto)</span>}
            {autos.length > 0 && <span><i className="auto-lg" />Autos: mismo color que la calle (según su velocidad)</span>}
            {colegios?.some(c => c.cerca) && <span title="Colegios reales (OpenStreetMap). Los grandes están a menos de 200 m de una calle modelada."><i className="cole" />Colegio junto a la calle</span>}
          </div>
          <div className="lg-note">{cam.z < 14.75 ? 'Acerca el mapa para ver los autos' : microOn ? 'Dentro del círculo, cada auto simulado uno a uno; fuera, autos según la densidad de cada calle' : 'Autos según la densidad y velocidad simuladas de cada calle'}
          </div>
        </details>
      </>)}
    </div>
  );
}
