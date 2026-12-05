// Estado de congestion (paleta de estado: good / warning / serious / critical)
export const STATUS = { good: [10, 172, 35], warning: [251, 179, 21], serious: [241, 138, 89], critical: [220, 60, 61] };
const lerp = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
// k: veh/km/pista; kc: critica; kj: congestion total
export function densColor(k, kc, kj) {
  if (k <= 0.5) return [90, 90, 90, 140];
  if (k < kc * 0.7) return [...STATUS.good, 230];
  if (k < kc) return [...lerp(STATUS.good, STATUS.warning, (k - kc * 0.7) / (kc * 0.3)), 235];
  const t = Math.min(1, (k - kc) / (kj - kc));
  return [...(t < 0.35 ? lerp(STATUS.warning, STATUS.serious, t / 0.35) : lerp(STATUS.serious, STATUS.critical, (t - 0.35) / 0.65)), 245];
}
export function nivel(k, kc, kj) {
  if (k < kc * 0.7) return 'Fluido';
  if (k < kc) return 'Denso';
  return (k - kc) / (kj - kc) < 0.35 ? 'Congestionado' : 'Detenido';
}
