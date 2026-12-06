import React, { useEffect } from 'react';

// Planes y precios (docs/NEGOCIO.md, sección 7). UF sin IVA. Todo lo que se vende a municipios cabe en una
// Compra Ágil (≤ 100 UTM ≈ 175 UF). Precios propuestos por el equipo: son supuestos de negocio, no cotizaciones.
const PLANES = [
  { id: 'explorar', nombre: 'Explorar', precio: 'Gratis', para: 'Municipios, vecinos, prensa',
    incluye: ['Cualquier cruce del Gran Santiago en 1–2 min', 'Actual vs reprogramación vs semáforos inteligentes, misma demanda', 'Prueba de no traslado y ficha con datos faltantes'] },
  { id: 'estudio', nombre: 'Estudio de nudo', precio: '150–170 UF', para: 'Municipio (Dirección de Tránsito)', destacado: true,
    incluye: ['Nudo calibrado con velocidades Mapbox/TomTom y fuentes oficiales', 'Actual vs 3–4 medidas con la misma demanda y Monte Carlo', 'Costo, permiso y beneficio social por medida', 'Visor del nudo por 12 meses'] },
  { id: 'anual', nombre: 'Plan anual municipal', precio: '120–170 UF/año', para: 'Municipio con un estudio hecho',
    incluye: ['Explorar privado ilimitado', 'Reevaluación semestral de los nudos estudiados', 'Apoyo para presentar a UOCT y al concejo'] },
  { id: 'imiv', nombre: 'Corrida IMIV', precio: '60–100 UF por proyecto', para: 'Consultoras, inmobiliarias, malls',
    incluye: ['Escenario con y sin proyecto', 'Prueba de no traslado lista para el expediente (Ley 20.958)'] },
  { id: 'enterprise', nombre: 'Enterprise', precio: '1.000–2.500 UF/año', para: 'Concesionarias, MOP-DGC, UOCT',
    incluye: ['Varios enlaces y escenarios tarifarios', 'Acople con datos de pórticos', 'Acuerdo de nivel de servicio'] },
];

export default function Planes({ onClose }) {
  useEffect(() => {
    const k = e => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  }, [onClose]);
  return (
    <div className="planes-fondo" onClick={onClose}>
      <div className="planes" role="dialog" aria-modal="true" aria-labelledby="planes-t" onClick={e => e.stopPropagation()}>
        <button className="planes-cerrar" onClick={onClose} aria-label="Cerrar">×</button>
        <h2 id="planes-t">Planes y precios</h2>
        <p className="planes-sub">Certeza antes de gastar: probamos la medida con la misma demanda y certificamos que el taco no se va a la calle vecina.
          Todo lo que vende a municipios cabe en una <b>Compra Ágil</b> (hasta 100 UTM ≈ 175 UF): se compra en semanas, sin licitar.</p>
        <div className="planes-grid">
          {PLANES.map(p => (
            <div key={p.id} className={`plan ${p.destacado ? 'destacado' : ''}`}>
              {p.destacado && <span className="plan-tag">Para empezar</span>}
              <h3>{p.nombre}</h3>
              <div className="plan-precio">{p.precio}</div>
              <div className="plan-para">{p.para}</div>
              <ul>{p.incluye.map(x => <li key={x}>{x}</li>)}</ul>
            </div>
          ))}
        </div>
        <p className="planes-nota">Referencia: el estudio de nudo cuesta menos que un tercio de una bahía escolar (562 UF) y mucho menos que una salida a 2 pistas (1.173 UF) que, en Kennedy × Manquehue, no cambia la demora en la punta tarde. Precios en UF sin IVA, propuestos por el equipo (docs/NEGOCIO.md).</p>
      </div>
    </div>
  );
}
