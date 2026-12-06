import React from 'react';

// Marca Cauce (visor/public/brand/): dos arcos que encauzan el flujo y un punto ámbar que sigue avanzando.
export function Logo({ size = 32 }) {
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 256 256" aria-label="Cauce" role="img">
      <rect width="256" height="256" rx="56" fill="#0E1116"/><g transform="translate(28,28) scale(0.78125)"><path d="M 197.30 197.30 A 98 98 0 1 1 197.30 58.70" fill="none" stroke="#2F8CEB" strokeWidth="28" strokeLinecap="round"/><path d="M 157.70 157.70 A 42 42 0 1 1 157.70 98.30" fill="none" stroke="#2F8CEB" strokeWidth="28" strokeLinecap="round"/><circle cx="109.88" cy="60.39" r="9" fill="#F2B21B"/></g>
    </svg>
  );
}

// Etiqueta de modo: mismo componente en el gemelo y en la evidencia; solo cambia acento y texto.
// Simulación = violeta, Dato real = cian (ninguno compite con la escala de congestión).
export function ModeBadge({ tipo, small }) {
  const t = tipo === 'real' ? { c: 'real', l: 'Medición oct 2026', s: 'medido' } : { c: 'sim', l: 'Simulación', s: 'modelo' };
  return <span className={`badge ${t.c}${small ? ' sm' : ''}`}><i />{t.l}{!small && <em>{t.s}</em>}</span>;
}
