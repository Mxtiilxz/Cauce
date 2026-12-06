import React from 'react';

// Marca CeroTaco: un "0" que es a la vez rotonda y lazo de la mariposa; el punto es un vehículo que sigue fluyendo.
export function Logo({ size = 32 }) {
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 40 40" aria-label="CeroTaco" role="img">
      <rect width="40" height="40" rx="10" fill="#c6f432" />
      <ellipse cx="20" cy="20" rx="9" ry="12" fill="none" stroke="#0b0f14" strokeWidth="4.5" strokeDasharray="56 8" transform="rotate(-20 20 20)" />
      <circle cx="29.5" cy="11" r="3.2" fill="#0b0f14" />
    </svg>
  );
}

// Etiqueta de modo: mismo componente en el gemelo y en la evidencia; solo cambia acento y texto.
// Simulación = violeta, Dato real = cian (ninguno compite con la escala de congestión).
export function ModeBadge({ tipo, small }) {
  const t = tipo === 'real' ? { c: 'real', l: 'Medición oct 2026', s: 'medido' } : { c: 'sim', l: 'Simulación', s: 'modelo' };
  return <span className={`badge ${t.c}${small ? ' sm' : ''}`}><i />{t.l}{!small && <em>{t.s}</em>}</span>;
}
