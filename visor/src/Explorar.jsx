import React from 'react';

// Modo "Explorar Santiago": círculo en el mapa -> POST /api/analizar (api/CONTRATO.md).
// Sin API (GitHub Pages) ofrece los círculos precalculados de data/explorar/index.json.
export const API = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
export const RADIO_MIN = 150, RADIO_MAX = 800;
export const BBOX = { lon: [-70.85, -70.45], lat: [-33.65, -33.30] };
export const dentroDeSantiago = ([lon, lat]) => lon >= BBOX.lon[0] && lon <= BBOX.lon[1] && lat >= BBOX.lat[0] && lat <= BBOX.lat[1];

export async function pedirAnalisis(c, r) {
  const ctl = new AbortController();
  const to = setTimeout(() => ctl.abort(), 280000);
  try {
    const res = await fetch(`${API}/api/analizar`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ctl.signal,
      body: JSON.stringify({ lon: c[0], lat: c[1], radio_m: r }),
    });
    const j = await res.json().catch(() => null);
    if (!res.ok) throw new Error(j?.detail || `HTTP ${res.status}`);
    return j;
  } finally { clearTimeout(to); }
}

const uf = v => (v == null ? 'n/d' : `${Number(v).toLocaleString('es-CL')} UF`);
const FUENTE_IA = { gemini: 'redactado por Gemini con cifras del catálogo', groq: 'redactado por Groq con cifras del catálogo', plantilla: 'plantilla automática' };

export default function Explorar({ circulo, setRadio, onGenerar, cargando, error, res, presets, onPreset }) {
  const f = res?.ficha;
  return (
    <div className="explorar">
      <h2>Explorar Santiago <span className="h2-note">cualquier cruce</span></h2>
      {!res && <div className="prop-msg">Haz clic en el mapa sobre un cruce semaforizado y elige el radio. El gemelo arma la red desde OpenStreetMap, simula 24 h actual vs propuesta con la misma demanda y prueba que la fila no se traslade.</div>}
      <label className="field">Radio <b>{circulo.r} m</b>
        <input type="range" min={RADIO_MIN} max={RADIO_MAX} step={50} value={circulo.r} onChange={e => setRadio(+e.target.value)} />
      </label>
      <button className="generar" disabled={!circulo.c || cargando} onClick={onGenerar}>
        {cargando ? 'Analizando… (hasta 1 min)' : circulo.c ? 'Generar análisis' : 'Marca un punto en el mapa'}
      </button>
      {error && <div className="warn">No se pudo analizar: {error}{presets?.length ? '. Prueba un círculo precalculado:' : ''}</div>}
      {!!presets?.length && (error || !API) && (
        <div className="presets">{presets.map(p => <button key={p.id} onClick={() => onPreset(p)}>{p.nombre}</button>)}</div>
      )}
      {res && (<>
        <div className={`sello ${res.estado}`}>
          {res.estado === 'demo' ? 'MODO DEMOSTRACIÓN · red de ejemplo y resultados de Kennedy precalculados'
            : res.estado === 'no_soportado' ? `RED LEÍDA, SIN SIMULAR · ${res.detalle || 'tipo de nudo no soportado aún'}`
              : 'EXPLORATORIO · sin calibrar con conteos'}
        </div>
        {f && (
          <div className="ficha">
            <p>{f.texto}</p>
            <div className="kpi-note">{FUENTE_IA[f.generado_por] || f.generado_por}</div>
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
        {!!res.supuestos?.length && <div className="warn">Supuestos: {res.supuestos.join(' ')}</div>}
      </>)}
    </div>
  );
}
