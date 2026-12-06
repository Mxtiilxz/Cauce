import React, { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import Map, { useControl, NavigationControl } from 'react-map-gl/maplibre';
import { MapboxOverlay } from '@deck.gl/mapbox';
import { PathLayer, ColumnLayer, TextLayer } from '@deck.gl/layers';
import { TripsLayer } from '@deck.gl/geo-layers';
import { densColor, nivel, STATUS } from './colors.js';
import { loadFcd, TRIP_COLOR, fcdRange } from './fcd.js';
import Sparkline from './Sparkline.jsx';
import NoTraslado from './NoTraslado.jsx';

const BASE = `${import.meta.env.BASE_URL}data/`;
// M3: visor de evidencia real (velocidades Mapbox/TomTom medidas, evidence/viewer), copiado a public/evidencia/.
const EVIDENCIA = { kennedy_manquehue: 'case2', vespucio_norte_ruta5: 'case1' };
const evidenciaHref = id => `${import.meta.env.BASE_URL}evidencia/index.html?caso=${EVIDENCIA[id]}`
  + `&volver=${encodeURIComponent(`../index.html?nudo=${id}`)}`;
// Mapa base: Carto Dark Matter (sin API key). Cambiar con VITE_MAP_STYLE al construir.
const MAP_STYLE = import.meta.env.VITE_MAP_STYLE || 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const BLANK_STYLE = { version: 8, sources: {}, layers: [{ id: 'fondo', type: 'background', paint: { 'background-color': '#111114' } }] };
// Si el mapa base no responde (sin internet), el visor sigue funcionando sobre fondo liso.
function useMapStyle() {
  const [style, setStyle] = useState(null);
  useEffect(() => {
    const ctl = new AbortController();
    const to = setTimeout(() => ctl.abort(), 5000);
    fetch(MAP_STYLE, { signal: ctl.signal }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(setStyle).catch(() => setStyle(BLANK_STYLE)).finally(() => clearTimeout(to));
  }, []);
  return style;
}
const Z3D_IN = 15.2, Z3D_OUT = 14.4;

function DeckOverlay(props) {
  const overlay = useControl(() => new MapboxOverlay({ interleaved: true, ...props }));
  overlay.setProps(props);
  return null;
}

function addBuildings(map) {
  const style = map.getStyle();
  if (!style || map.getLayer('edificios-3d')) return;
  const src = Object.entries(style.sources).find(([, s]) => s.type === 'vector');
  if (!src) return;
  // ocultar edificios planos del estilo base
  style.layers.filter(l => l['source-layer'] === 'building' && l.type === 'fill').forEach(l => map.setLayoutProperty(l.id, 'visibility', 'none'));
  map.addLayer({
    id: 'edificios-3d', type: 'fill-extrusion', source: src[0], 'source-layer': 'building', minzoom: 14,
    paint: {
      'fill-extrusion-color': '#3a3f4a',
      'fill-extrusion-height': ['coalesce', ['get', 'render_height'], ['get', 'height'], 8],
      'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], ['get', 'min_height'], 0],
      'fill-extrusion-opacity': ['interpolate', ['linear'], ['zoom'], 14, 0, 15, 0.85],
    },
  });
}

// centro de la vista = centro del rectangulo que contiene la red (el origen del esquema no siempre es el cruce)
const vista = d => {
  const pts = d.enlaces.flatMap(e => e.path);
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
};
const fmt = (v, d = 0) => (v === null || v === undefined || Number.isNaN(v) ? 'n/d' : Number(v).toLocaleString('es-CL', { maximumFractionDigits: d, minimumFractionDigits: d }));
const clock = (h0, tmin) => {
  const m = Math.floor(h0 * 60 + tmin);
  return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
};

function Kpi({ label, value, base, d = 0, unit, better = 'lower', note }) {
  const delta = base !== undefined && base !== null && value !== null && value !== undefined ? value - base : null;
  const good = delta === null || Math.abs(delta) < 1e-6 ? null : (better === 'lower' ? delta < 0 : delta > 0);
  return (
    <div className="kpi">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{fmt(value, d)}<span className="kpi-unit">{unit}</span></div>
      {delta !== null && Math.abs(delta) > 1e-6 && (
        <div className={`kpi-delta ${good ? 'up' : 'down'}`}>{delta < 0 ? '▼' : '▲'} {delta > 0 ? '+' : ''}{fmt(delta, d)} vs actual</div>
      )}
      {note && <div className="kpi-note">{note}</div>}
    </div>
  );
}

export default function App() {
  const [index, setIndex] = useState(null);
  const [nudoId, setNudoId] = useState(null);
  const [data, setData] = useState(null);
  const [esc, setEsc] = useState('actual');
  const [tSec, setTSec] = useState(0);
  const [play, setPlay] = useState(false);
  const [speed, setSpeed] = useState(120); // segundos simulados por segundo real
  const [auto3d, setAuto3d] = useState(true);
  const [fcd, setFcd] = useState(null);
  const [err, setErr] = useState(null);
  const mapRef = useRef(null);
  const mapStyle = useMapStyle();

  useEffect(() => {
    fetch(`${BASE}index.json`).then(r => r.json()).then(ix => {
      setIndex(ix);
      const q = new URLSearchParams(location.search).get('nudo');
      setNudoId(ix.nudos.find(n => n.id === q)?.id || ix.nudos[0].id);
    }).catch(e => setErr(`No se pudo leer data/index.json (${e})`));
  }, []);

  useEffect(() => {
    if (!nudoId || !index) return;
    const f = index.nudos.find(n => n.id === nudoId).archivo;
    fetch(`${BASE}${f}`).then(r => r.json()).then(d => {
      setData(d);
      setEsc(d.escenarios.actual ? 'actual' : Object.keys(d.escenarios)[0]);
      setTSec(120 * 60);
      mapRef.current?.flyTo({ center: vista(d), zoom: 14, pitch: 0, bearing: 0, duration: 1200, offset: [180, 0] });
    });
  }, [nudoId, index]);

  useEffect(() => {
    if (!data) return;
    loadFcd(BASE, data.fcd?.[esc]).then(setFcd);
  }, [data, esc]);

  useEffect(() => {
    if (!play || !data) return;
    const tEnd = data.t_min[data.t_min.length - 1] * 60;
    let raf, last = performance.now();
    const tick = now => {
      const dt = Math.min(0.1, (now - last) / 1000); last = now;
      setTSec(t => (t + dt * speed > tEnd ? 0 : t + dt * speed));
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [play, speed, data]);

  const ti = useMemo(() => {
    if (!data) return 0;
    const i = data.t_min.findIndex(t => t * 60 >= tSec - 30);
    return i < 0 ? data.t_min.length - 1 : i;
  }, [data, tSec]);
  const setTi = useCallback(i => data && setTSec(data.t_min[i] * 60), [data]);
  const fr = useMemo(() => fcdRange(fcd), [fcd]);

  const onMoveEnd = useCallback(e => {
    if (!auto3d) return;
    const m = e.target, z = m.getZoom(), p = m.getPitch();
    if (z >= Z3D_IN && p < 20) m.easeTo({ pitch: 60, bearing: (data?.rot_deg || 0) - 25, duration: 900 });
    else if (z < Z3D_OUT && p > 5) m.easeTo({ pitch: 0, bearing: 0, duration: 700 });
  }, [auto3d, data]);

  const S = data?.escenarios[esc];
  const A = data?.escenarios.actual;

  const cells = useMemo(() => {
    if (!data) return [];
    const out = [];
    for (const e of data.enlaces) e.celdas.forEach((path, c) => out.push({ path, e, c }));
    return out;
  }, [data]);

  const failIds = useMemo(() => new Set((S?.desplazamiento || []).filter(r => !r.cumple).map(r => r.id)), [S]);
  const focusTramo = useCallback(id => {
    const e = data?.enlaces.find(x => x.id === id);
    const p = e ? e.path[Math.floor(e.path.length / 2)] : data?.origenes.find(o => o.id === id)?.pos;
    if (p) mapRef.current?.flyTo({ center: p, zoom: 16, duration: 900, offset: [180, 0] });
  }, [data]);
  const microOn = !!(fcd && fr && tSec >= fr[0] && tSec <= fr[1] + 30);
  const layers = useMemo(() => {
    if (!data || !S) return [];
    const L = [
      new PathLayer({
        id: 'casing', data: data.enlaces, getPath: e => e.path, widthUnits: 'meters',
        getWidth: e => e.pistas * 3.5 + 6, getColor: e => (e.aledana ? [170, 150, 255, 120] : [20, 20, 24, 200]),
        capRounded: true, jointRounded: true, widthMinPixels: 4,
      }),
      new PathLayer({
        id: 'traslado', data: data.enlaces.filter(e => failIds.has(e.id)), getPath: e => e.path, widthUnits: 'meters',
        getWidth: e => e.pistas * 3.5 + 22, getColor: [220, 60, 61, 200], widthMinPixels: 10, capRounded: true, jointRounded: true,
        updateTriggers: { getColor: [esc] },
      }),
      new PathLayer({
        id: 'celdas', data: cells, getPath: d => d.path, widthUnits: 'meters', widthMinPixels: 2.5,
        getWidth: d => d.e.pistas * 3.5, capRounded: false, pickable: true, autoHighlight: true,
        highlightColor: [255, 255, 255, 90],
        getColor: d => densColor(S.dens[d.e.id][ti][d.c], d.e.kc, d.e.kj),
        opacity: microOn ? 0.35 : 1,
        updateTriggers: { getColor: [esc, ti, data.id] },
      }),
      new ColumnLayer({
        id: 'cola-origen', data: data.origenes, getPosition: o => o.pos, diskResolution: 24, radius: 28,
        extruded: true, pickable: true, elevationScale: 1,
        getElevation: o => (S.cola_origen[o.id][ti] || 0) * 1.5,
        getFillColor: o => ((S.cola_origen[o.id][ti] || 0) > 1 ? [...STATUS.critical, 220] : [120, 120, 130, 160]),
        updateTriggers: { getElevation: [esc, ti, data.id], getFillColor: [esc, ti, data.id] },
      }),
      new TextLayer({
        id: 'etiquetas', data: data.origenes.map((o, i, a) => ({ ...o, k: a.slice(0, i).filter(q => Math.hypot(q.pos[0] - o.pos[0], q.pos[1] - o.pos[1]) < 0.003).length })),
        getPosition: o => o.pos, getText: o => o.nombre,
        getSize: 12, getColor: [230, 230, 235], getPixelOffset: o => (o.k % 2 ? [14, 2] : [0, -18 - 15 * o.k]), getTextAnchor: o => (o.k % 2 ? 'start' : 'middle'), fontFamily: 'system-ui, sans-serif',
        characterSet: 'auto', outlineWidth: 3, outlineColor: [20, 20, 24], fontSettings: { sdf: true },
      }),
    ];
    if (fcd) {
      L.push(new TripsLayer({
        id: 'sumo-fcd', data: fcd, getPath: d => d.path, getTimestamps: d => d.timestamps,
        getColor: d => TRIP_COLOR[d.tipo] || TRIP_COLOR.auto, getWidth: d => (d.tipo === 'peaton' ? 1 : 2),
        widthUnits: 'meters', widthMinPixels: 3, trailLength: 30, currentTime: tSec, fadeTrail: true, capRounded: true,
      }));
    }
    return L;
  }, [data, S, cells, ti, esc, fcd, tSec, microOn, failIds]);

  const getTooltip = useCallback(({ object, layer }) => {
    if (!object || !data || !S) return null;
    if (layer.id === 'celdas') {
      const { e, c } = object;
      const k = S.dens[e.id][ti][c];
      return { html: `<b>${e.nombre}</b><br/>Celda ${c + 1}/${e.celdas.length} · ${e.pistas} pistas · ${e.vel_kmh} km/h${e.aledana ? ' · calle aledaña' : ''}<br/>Densidad ${fmt(k, 1)} veh/km/pista (${nivel(k, e.kc, e.kj)})<br/>Fila del tramo ${fmt(S.fila_m[e.id][ti])} m`, className: 'tip' };
    }
    if (layer.id === 'cola-origen') {
      const v = S.cola_origen[object.id][ti];
      return { html: `<b>${object.nombre}</b><br/>Vehículos esperando para entrar: ${fmt(v)}`, className: 'tip' };
    }
    return null;
  }, [data, S, ti]);

  if (err) return <div className="error">{err}</div>;
  if (!mapStyle) return <div className="error">Cargando mapa…</div>;

  const k = S?.kpi || {}, ka = A?.kpi || {};
  const isBase = esc === 'actual';
  const fails = (S?.desplazamiento || []).filter(r => !r.cumple);
  const sys = s => s.serie.en_red.map((v, i) => v + s.serie.en_origen[i]);

  return (
    <div className="app">
      <Map
        ref={mapRef}
        initialViewState={{ longitude: data?.centro[0] ?? -70.5705, latitude: data?.centro[1] ?? -33.4035, zoom: 14, pitch: 0 }}
        mapStyle={mapStyle}
        maxPitch={70}
        onLoad={e => { window.__map = e.target; addBuildings(e.target); }}
        onStyleData={e => e.target.isStyleLoaded() && addBuildings(e.target)}
        onMoveEnd={onMoveEnd}
      >
        <NavigationControl position="top-right" visualizePitch />
        <DeckOverlay layers={layers} getTooltip={getTooltip} />
      </Map>

      {data && S && (
        <aside className="panel">
          <h1>CeroTaco</h1>
          <div className="slogan">Cero taco trasladado</div>
          <div className="sub">Gemelo digital de nudos viales · CTM macro + SUMO micro · punta AM</div>
          {EVIDENCIA[nudoId] && (
            <a className="evid" href={evidenciaHref(nudoId)}>
              <b>Evidencia real</b> · velocidades medidas, semana 5–11 oct 2026 →
            </a>
          )}

          <label className="field">Nudo
            <select value={nudoId} onChange={e => setNudoId(e.target.value)}>
              {index.nudos.map(n => <option key={n.id} value={n.id}>{n.rol === 'referencia' ? '[Referencia] ' : ''}{n.nombre}</option>)}
            </select>
          </label>
          <div className="seg">
            {Object.entries(data.escenarios).map(([id, s]) => (
              <button key={id} className={id === esc ? 'on' : ''} onClick={() => setEsc(id)}>{s.etiqueta}
                {id !== 'actual' && s.kpi?.no_desplaza_taco != null && (s.kpi.no_desplaza_taco
                  ? <span className="b-ok" title="No traslada el taco">✓</span> : <span className="b-bad" title="Traslada el taco">✕</span>)}</button>
            ))}
          </div>

          <NoTraslado S={S} isBase={isBase} tol={data.prueba_tol} onFocus={focusTramo} />

          <div className="time">
            <button className="play" onClick={() => setPlay(p => !p)} aria-label={play ? 'Pausar' : 'Reproducir'}>{play ? '❚❚' : '▶'}</button>
            <input type="range" min={0} max={data.t_min[data.t_min.length - 1] * 60} step={1} value={tSec} onChange={e => setTSec(+e.target.value)} />
            <span className="clock">{clock(data.hora_inicio, tSec / 60)}</span>
            <select value={speed} onChange={e => setSpeed(+e.target.value)} aria-label="Velocidad">
              <option value={10}>10x</option><option value={30}>30x</option><option value={120}>120x</option><option value={600}>600x</option>
            </select>
          </div>
          <div className="live">
            <span>En red <b>{fmt(S.serie.en_red[ti])}</b></span>
            <span>Esperando entrar <b>{fmt(S.serie.en_origen[ti])}</b></span>
            <span>Completados <b>{fmt(S.serie.completados[ti])}</b></span>
          </div>

          <h2>Indicadores (corrida determinista)</h2>
          <div className="kpis">
            <Kpi label="Viajes completados en punta" value={k.completados_punta} base={isBase ? null : ka.completados_punta} better="higher" />
            <Kpi label="Viajes pendientes al cierre" value={k.pendientes_punta} base={isBase ? null : ka.pendientes_punta} note={`corte ${clock(data.hora_inicio, data.fin_punta_min)}`} />
            <Kpi label="Demora total" value={k.demora_total_vehh} base={isBase ? null : ka.demora_total_vehh} unit=" veh-h"
              note={k.demora_total_mc_mediana != null ? `Monte Carlo: mediana ${fmt(k.demora_total_mc_mediana)} (p10 ${fmt(k.demora_total_p10)} – p90 ${fmt(k.demora_total_p90)})` : null} />
            <Kpi label="Demora media" value={k.demora_media_min_veh} base={isBase ? null : ka.demora_media_min_veh} d={2} unit=" min/veh" />
            <Kpi label="Demora en calles aledañas" value={k.demora_aledanas_vehh} base={isBase ? null : ka.demora_aledanas_vehh} d={1} unit=" veh-h" />
            <div className="kpi">
              <div className="kpi-label">¿Mueve el taco a otra calle?</div>
              {isBase ? <div className="kpi-value muted">–</div> : k.no_desplaza_taco
                ? <div className="kpi-value ok">✓ No</div>
                : <div className="kpi-value bad">✕ Sí</div>}
              {!isBase && fails.length > 0 && <div className="kpi-note">{fails.map(f => `${f.nombre}: +${fmt(f.delta_vehh, 1)} veh-h`).join(' · ')}</div>}
            </div>
          </div>
          {!isBase && (
            <div className="extra">
              Ahorro anual {fmt(k.ahorro_vehh_anual)} veh-h · Δ peaje punta {fmt(k.delta_ingresos_peaje_clp_punta)} CLP
              {k.medidas_sin_costo ? ` · sin costo cargado: ${k.medidas_sin_costo}` : ''}
            </div>
          )}

          <h2>Vehículos en el sistema (red + esperando)</h2>
          <Sparkline
            t={data.t_min} h0={data.hora_inicio} cursor={ti} onPick={setTi}
            series={isBase ? [{ name: 'Actual', values: sys(A), color: 'var(--series-1)' }]
              : [{ name: S.etiqueta, values: sys(S), color: 'var(--series-1)' }, { name: 'Actual', values: sys(A), color: 'var(--series-2)' }]}
          />

          <div className="legend">
            <span><i style={{ background: 'rgb(10,172,35)' }} />Fluido</span>
            <span><i style={{ background: 'rgb(251,179,21)' }} />Denso</span>
            <span><i style={{ background: 'rgb(241,138,89)' }} />Congestionado</span>
            <span><i style={{ background: 'rgb(220,60,61)' }} />Detenido</span>
            <span><i className="ale" />Calle aledaña</span>
            <span><i className="tras" />Traslada taco</span>
            <span><i className="col" />Fila fuera de red</span>
          </div>

          <label className="chk"><input type="checkbox" checked={auto3d} onChange={e => setAuto3d(e.target.checked)} /> 3D automático al acercar (edificios e inclinación)</label>
          <div className="fcd">{mapStyle === BLANK_STYLE ? 'Mapa base no disponible (sin conexión): se muestra fondo liso. ' : ''}{fcd ? <>Trayectorias SUMO: {fcd.filter(v => v.tipo !== 'peaton').length.toLocaleString('es-CL')} vehículos y {fcd.filter(v => v.tipo === 'peaton').length.toLocaleString('es-CL')} peatones, {clock(data.hora_inicio, fr[0] / 60)}–{clock(data.hora_inicio, fr[1] / 60)}{' '}
              {(tSec < fr[0] || tSec > fr[1]) && <button className="link" onClick={() => { setTSec(fr[0]); setSpeed(10); setPlay(true); mapRef.current?.flyTo({ center: vista(data), zoom: 16.3, pitch: 60, bearing: (data.rot_deg || 0) - 25, offset: [180, 0] }); }}>ver micro</button>}</>
              : (data.fcd?.[esc] ? 'Cargando trayectorias SUMO…' : 'Trayectorias SUMO (micro): no disponibles para este escenario')}</div>

          <div className="warn">
            Supuestos: {data.geometria_aproximada ? 'geometría esquemática georreferenciada a mano (no trazado real); ' : ''}
            demandas, giros y capacidades no calibrados; ver SUPUESTOS.md.
          </div>
        </aside>
      )}
    </div>
  );
}
