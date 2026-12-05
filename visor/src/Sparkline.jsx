import React, { useState } from 'react';

const W = 320, H = 110, P = { l: 34, r: 8, t: 8, b: 20 };
const hhmm = (h0, m) => { const x = Math.round(h0 * 60 + m); return `${Math.floor(x / 60)}:${String(x % 60).padStart(2, '0')}`; };

export default function Sparkline({ t, h0, series, cursor, onPick }) {
  const [hover, setHover] = useState(null);
  const max = Math.max(1, ...series.flatMap(s => s.values));
  const x = i => P.l + (i / (t.length - 1)) * (W - P.l - P.r);
  const y = v => H - P.b - (v / max) * (H - P.t - P.b);
  const path = vals => vals.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const idx = ev => {
    const r = ev.currentTarget.getBoundingClientRect();
    const px = ((ev.clientX - r.left) / r.width) * W;
    return Math.max(0, Math.min(t.length - 1, Math.round(((px - P.l) / (W - P.l - P.r)) * (t.length - 1))));
  };
  const ticks = [0, 60, 120, 180, 240].filter(m => m <= t[t.length - 1]);
  const hi = hover ?? cursor;
  return (
    <div className="spark">
      {series.length > 1 && (
        <div className="spark-legend">{series.map(s => <span key={s.name}><i style={{ background: s.color }} />{s.name}</span>)}</div>
      )}
      <svg viewBox={`0 0 ${W} ${H}`} onMouseMove={e => setHover(idx(e))} onMouseLeave={() => setHover(null)} onClick={e => onPick(idx(e))}>
        {[0, 0.5, 1].map(f => (
          <g key={f}>
            <line x1={P.l} x2={W - P.r} y1={y(max * f)} y2={y(max * f)} className="grid" />
            <text x={P.l - 4} y={y(max * f) + 3} className="ax" textAnchor="end">{Math.round(max * f).toLocaleString('es-CL')}</text>
          </g>
        ))}
        {ticks.map(m => {
          const i = t.findIndex(v => v >= m);
          return <text key={m} x={x(i)} y={H - 5} className="ax" textAnchor="middle">{hhmm(h0, m)}</text>;
        })}
        {series.slice().reverse().map(s => <path key={s.name} d={path(s.values)} fill="none" stroke={s.color} strokeWidth="2" strokeLinejoin="round" />)}
        <line x1={x(hi)} x2={x(hi)} y1={P.t} y2={H - P.b} className="cursor" />
        {series.map(s => <circle key={s.name} cx={x(hi)} cy={y(s.values[hi])} r="4" fill={s.color} stroke="var(--surface-1)" strokeWidth="2" />)}
      </svg>
      <div className="spark-tip">
        {hhmm(h0, t[hi])} · {series.map(s => `${s.name}: ${Math.round(s.values[hi]).toLocaleString('es-CL')} veh`).join(' · ')}
      </div>
    </div>
  );
}
