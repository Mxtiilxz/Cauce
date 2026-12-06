// Sistema visual CeroTaco compartido por el gemelo (simulación) y el visor de evidencia (dato real).
// Escala de congestión única: razón velocidad / velocidad libre, mismos cortes que evidence/viewer (0,8 / 0,6 / 0,4).
// "Fluido" es verde: funcionamiento deseado. El gris queda solo para calles sin modelo / sin dato.
export const CLASES = [
  { min: 0.8, l: 'Fluido', d: '≥ 80 % vel. libre', c: [46, 170, 110] },
  { min: 0.6, l: 'Moderado', d: '60–80 %', c: [242, 201, 76] },
  { min: 0.4, l: 'Lento', d: '40–60 %', c: [242, 140, 64] },
  { min: -1, l: 'Congestionado', d: '< 40 %', c: [235, 72, 72] },
];
export const SIN_DATO = [70, 74, 80];
export const clase = r => CLASES.find(x => r >= x.min);
export const ratioColor = (r, a = 235) => (r === null || r === undefined || Number.isNaN(r) ? [...SIN_DATO, 160] : [...clase(r).c, a]);

// CTM triangular: v = vf si k <= kc; si no v = w (kj - k) / k con w = vf kc / (kj - kc)  =>  r = kc (kj - k) / (k (kj - kc))
export function ratio(k, kc, kj) {
  if (k <= kc) return 1;
  return Math.max(0, (kc * (kj - k)) / (k * (kj - kc)));
}
export const nivel = (k, kc, kj) => clase(ratio(k, kc, kj)).l;

// Diferencia contra el escenario actual (misma demanda): verde mejora, rojo empeora, gris sin cambio.
export const DELTA = { mejora: [52, 211, 153], empeora: [235, 72, 72], igual: [92, 110, 128] };
export function deltaColor(dr) {
  if (Math.abs(dr) < 0.05) return [...DELTA.igual, 170];
  const t = Math.min(1, (Math.abs(dr) - 0.05) / 0.45);
  const c = dr > 0 ? DELTA.mejora : DELTA.empeora;
  return [...c, Math.round(150 + 105 * t)];
}
export const rgb = c => `rgb(${c[0]},${c[1]},${c[2]})`;
