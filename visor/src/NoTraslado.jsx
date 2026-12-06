import { teclado } from './teclado.js';
import React from 'react';

const fmt = (v, d = 0) => (v === null || v === undefined || Number.isNaN(v) ? 'n/d'
  : Number(v).toLocaleString('es-CL', { maximumFractionDigits: d, minimumFractionDigits: d }));
const sig = (v, d) => `${v > 0 ? '+' : ''}${fmt(v, d)}`;

// "Manquehue Norte hacia el sur (acceso norte)" -> "Manquehue Norte"
export const calle = n => n.split(/ hacia | desde | sentido | tras |,| \(/)[0].replace(/ (sur|norte|oriente|poniente)$/, '');

// Prueba de no traslado por calle aledaña: cumple si la demora no sube más que max(rel*base, abs) y la fila máx no crece más que tol_fila.
export default function NoTraslado({ S, isBase, tol, onFocus }) {
  const rows = S?.desplazamiento || [];
  const t = tol || { tolerancia_rel: 0.05, tolerancia_vehh: 5, tolerancia_fila_m: 50 };
  const criterio = `Cumple si cada calle vecina no suma más de ${fmt(t.tolerancia_vehh)} h de espera (o ${fmt(t.tolerancia_rel * 100)} %) de demora ni más de ${fmt(t.tolerancia_fila_m)} m de fila máxima, con la misma demanda.`;
  if (isBase) {
    return (
      <div className="nt nt-base">
        <div className="nt-head">Prueba de no traslado</div>
        <div className="nt-msg">El escenario actual es la referencia. Elige una propuesta para ver si mueve el taco a otra calle.</div>
      </div>
    );
  }
  if (!rows.length) return <div className="nt nt-base"><div className="nt-head">Prueba de no traslado</div><div className="nt-msg">n/d para este escenario</div></div>;
  const fails = rows.filter(r => !r.cumple);
  const ok = fails.length === 0;
  const cs = [...new Set(fails.map(r => calle(r.nombre)))];
  const calles = cs.filter(c => !cs.some(o => o !== c && c.startsWith(o + ' ')));
  const visibles = rows.filter(r => !r.cumple || Math.abs(r.delta_vehh) >= 0.5 || Math.abs(r.delta_fila_m) >= 1);
  const sinCambio = rows.length - visibles.length;
  const alivio = rows.reduce((a, r) => a + Math.min(0, r.delta_vehh), 0);
  return (
    <div className={`nt ${ok ? 'nt-ok' : 'nt-bad'}`}>
      <div className="nt-head">Prueba de no traslado</div>
      <div className="nt-verdict">{ok ? '✓ NO traslada el taco' : `✕ TRASLADA el taco a ${calles.join(' y ')}`}</div>
      <div className="nt-msg">
        {ok ? (alivio < -0.5 ? `Calles vecinas: ${sig(alivio, 0)} h de espera vs hoy.` : 'Calles vecinas sin empeorar vs hoy.')
          : `${fails.length} de ${rows.length} tramos vecinos empeoran sobre la tolerancia.`}
      </div>
      {visibles.length > 0 && (
        <table className="nt-tab">
          <thead><tr><th>Tramo vecino</th><th>Cambio demora<br />h</th><th>Cambio fila<br />m</th><th /></tr></thead>
          <tbody>
            {visibles.map(r => (
              <tr key={r.id} className={r.cumple ? '' : 'fail'} onClick={() => onFocus?.(r.id)} {...teclado(() => onFocus?.(r.id))} title="Ver en el mapa">
                <td>{r.nombre.replace(' (fila aguas arriba)', ' (fila de entrada)')}</td>
                <td className={r.delta_vehh > 0.05 ? 'neg' : r.delta_vehh < -0.05 ? 'pos' : ''}>{sig(r.delta_vehh, 1)}</td>
                <td className={r.delta_fila_m > 0 ? 'neg' : r.delta_fila_m < 0 ? 'pos' : ''}>{sig(r.delta_fila_m, 0)}</td>
                <td aria-label={r.cumple ? 'cumple' : 'no cumple'}>{r.cumple ? '✓' : '✕'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {sinCambio > 0 && <div className="nt-note">{sinCambio} tramo{sinCambio > 1 ? 's' : ''} vecino{sinCambio > 1 ? 's' : ''} sin cambio.</div>}
      <div className="nt-note">{criterio}</div>
    </div>
  );
}
