// Hace usable con teclado un elemento clicable que no es <button> (filas de tabla, ítems de lista).
export const teclado = fn => ({
  tabIndex: 0, role: 'button',
  onKeyDown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fn(); } },
});
