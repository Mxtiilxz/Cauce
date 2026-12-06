import React from 'react';

// Modo "Explorar Santiago": círculo en el mapa -> POST /api/analizar (api/CONTRATO.md).
// Sin API (GitHub Pages) ofrece los círculos precalculados de data/explorar/index.json.
export const API = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
export const RADIO_MIN = 150, RADIO_MAX = 800;
export const BBOX = { lon: [-70.85, -70.45], lat: [-33.65, -33.30] };
export const dentroDeSantiago = ([lon, lat]) => lon >= BBOX.lon[0] && lon <= BBOX.lon[1] && lat >= BBOX.lat[0] && lat <= BBOX.lat[1];

export async function pedirAnalisis(c, r, profundo = false, ctl = new AbortController()) {
  const to = setTimeout(() => ctl.abort(), 280000);
  try {
    const res = await fetch(`${API}/api/analizar`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ctl.signal,
      body: JSON.stringify({ lon: c[0], lat: c[1], radio_m: r, profundo }),
    });
    const j = await res.json().catch(() => null);
    if (!res.ok) throw new Error(j?.detail || `HTTP ${res.status}`);
    return j;
  } finally { clearTimeout(to); }
}

const uf = v => (v == null ? 'n/d' : `${Number(v).toLocaleString('es-CL')} UF`);
const FUENTE_IA = { gemini: 'redactado por Gemini con cifras del catálogo', groq: 'redactado por Groq con cifras del catálogo', plantilla: 'plantilla automática' };

const SELLO = {
  demo: 'MODO DEMOSTRACIÓN · red de ejemplo y resultados de Kennedy precalculados',
  no_soportado: 'NO SE PUDO SIMULAR',
  ok: 'ESTUDIO EXPLORATORIO',
};

export default function Explorar({ circulo, setRadio, onGenerar, cargando, profundo, setProfundo, error, res, presets, onPreset, onNueva, onCancelar }) {
  const f = res?.ficha;
  const ev = res?.resumen?.evidencia;
  const calibrada = ev?.estado === 'ok';
  const sel = res?.resumen?.seleccion;
  return (
    <div className="explorar">
      <h2>Explorar Santiago <span className="h2-note">cualquier cruce</span></h2>
      {(res || error) && !cargando && (
        <button className="nueva" onClick={onNueva}>Elegir nueva zona <small>nuevo estudio</small></button>
      )}
      {!res && (<>
        <ol className="pasos">
          <li className={circulo.c ? 'hecho' : 'actual'}>Haz clic en el mapa sobre un cruce de avenidas con semáforo.</li>
          <li className={circulo.c ? 'actual' : ''}>Ajusta el radio para que el círculo cubra solo ese cruce.</li>
          <li className={cargando ? 'actual' : ''}>Genera el estudio: red OSM, 24 h actual vs propuesta con la misma demanda y prueba de no traslado.</li>
        </ol>
        <label className="field">Radio <b>{circulo.r} m</b>
          <input type="range" min={RADIO_MIN} max={RADIO_MAX} step={50} value={circulo.r} disabled={cargando} onChange={e => setRadio(+e.target.value)} />
        </label>
        <label className="field check" title="Prueba más ciclos y variantes del semáforo y, si no hay cruce en el círculo, busca el más cercano">
          <input type="checkbox" checked={!!profundo} disabled={cargando} onChange={e => setProfundo(e.target.checked)} /> Estudio profundo (1 a 3 min)
        </label>
        <button className="generar" disabled={!circulo.c || cargando} onClick={onGenerar}>
          {cargando ? (profundo ? 'Estudiando el cruce… (hasta 3 min)' : 'Analizando… (hasta 1 min)') : circulo.c ? 'Generar estudio' : 'Marca un cruce en el mapa'}
        </button>
        {cargando && <button className="cancelar" onClick={onCancelar}>Cancelar</button>}
      </>)}
      {error && <div className="warn">No se pudo analizar: {error}{presets?.length ? '. Prueba un círculo precalculado:' : ''}</div>}
      {!!presets?.length && !res && !cargando && (error || !API) && (
        <div className="presets">{presets.map(p => <button key={p.id} onClick={() => onPreset(p)}>{p.nombre}</button>)}</div>
      )}
      {res && (<>
        <div className={`sello ${res.estado}`}>
          {SELLO[res.estado] || res.estado}{res.estado === 'ok' ? (calibrada ? ' · demanda calibrada con velocidades observadas' : ' · demanda supuesta, sin velocidades observadas') : ''}
        </div>
        {res.detalle && <div className="prop-msg"><b>Por qué:</b> {res.detalle}</div>}
        {res.estado === 'no_soportado' && <div className="kpi-note">Haz clic en otro punto del mapa o usa "Elegir nueva zona" para probar otro cruce.</div>}
        {!!res.avisos?.length && <div className="prop-msg">{res.avisos.join(' ')}</div>}
        {!!sel?.calles?.length && (
          <div className="ficha">
            <h3>Calles simuladas</h3>
            <table className="calib"><tbody>
              {sel.calles.map(c => (
                <tr key={c.calle} title={c.por_que}><td>{c.calle}</td><td>{c.rol}</td></tr>
              ))}
            </tbody></table>
            {!!sel.fuera?.length && <div className="kpi-note">Fuera del cruce simulado: {sel.fuera.map(c => c.calle).join(', ')}. Para estudiarlas, centra el círculo en su cruce.</div>}
            {sel.entorno && <div className="kpi-note">{sel.entorno}</div>}
            <details><summary>Cómo se eligen las calles</summary>
              <ul>{sel.calles.map(c => <li key={c.calle}><b>{c.calle}</b>: {c.por_que}.</li>)}</ul>
              <ol>{sel.criterios.map((x, i) => <li key={i}>{x}</li>)}</ol>
            </details>
          </div>
        )}
        {f && res.estado !== 'no_soportado' && (
          <div className="ficha">
            <p>{f.texto}</p>
            <div className="kpi-note">{FUENTE_IA[f.generado_por] || f.generado_por}</div>
            {calibrada && (<>
              <h3>Evidencia por acceso</h3>
              <table className="calib"><thead><tr><td>Acceso</td><td>km/h libre</td><td>km/h punta</td><td>veh/h</td></tr></thead><tbody>
                {ev.accesos.map(a => (
                  <tr key={a.enlace} title={`demora ${a.demora_s_veh} s/veh · ${a.estado}`}><td>{a.nombre || a.enlace}</td>
                    <td>{a.v_libre_kmh}</td><td>{a.v_punta_kmh}</td><td>{a.despues_vehh}</td></tr>
                ))}
              </tbody></table>
              <div className="kpi-note">{ev.fuente}. Demanda despejada con la demora de Webster (ciclo supuesto).</div>
            </>)}
            {!!f.medidas?.length && (<>
              <h3>Costos</h3>
              <table className="calib"><tbody>
                {f.medidas.map(m => (
                  <tr key={m.id} title={m.fuente || 'sin fuente'}><td>{m.nombre}</td>
                    <td>{m.capex_uf != null ? uf(m.capex_uf) : m.capex_uf_min != null ? `${uf(m.capex_uf_min)}–${uf(m.capex_uf_max)}` : 'n/d'}</td></tr>
                ))}
                <tr><td><b>Total</b></td><td><b>{uf(f.costos.capex_uf_min)}{f.costos.capex_uf_max !== f.costos.capex_uf_min ? `–${uf(f.costos.capex_uf_max)}` : ''}</b></td></tr>
              </tbody></table>
              <div className="kpi-note">{f.costos.nota}. Pasa el cursor por una medida para ver la fuente.</div>
            </>)}
            {!!f.permisos?.length && (<>
              <h3>Permisos</h3>
              <ul>{f.permisos.map((p, i) => <li key={i}><b>{p.entidad}</b>: {p.tramite}</li>)}</ul>
            </>)}
            {!!f.incentivos?.length && (<>
              <h3>Incentivos y concesión</h3>
              <ul>{f.incentivos.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </>)}
            {!!f.riesgos?.length && (<>
              <h3>Riesgos</h3>
              <ul>{f.riesgos.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </>)}
          </div>
        )}
        {!!f?.datos?.faltan?.length && (
          <div className="ficha">
            <h3>Datos que faltan y mejorarían el estudio</h3>
            <ul>{f.datos.faltan.map((d, i) => <li key={i}><b>{d.dato}</b>: {d.por_que} <i>Pedir a: {d.pedir_a}.</i></li>)}</ul>
            <details><summary>De dónde salió cada dato</summary>
              <ul>{f.datos.usados.map((d, i) => <li key={i}><b>{d.dato}</b>: {d.fuente}</li>)}</ul>
            </details>
          </div>
        )}
        {!!res.supuestos?.length && (
          <details className="supuestos"><summary>Supuestos del modelo ({res.supuestos.length})</summary>
            <ul>{res.supuestos.map((x, i) => <li key={i}>{x}</li>)}</ul>
          </details>
        )}
      </>)}
    </div>
  );
}
