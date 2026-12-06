// Informe descargable del escenario (HTML autocontenido; desde el navegador se guarda como PDF con "Imprimir").
// Usa sólo datos ya cargados en el visor: no corre simulaciones.
// Costos de referencia: configs/catalogo_medidas.yaml (M6, precios SERVIU 2025; La Tercera para semáforos).
const COSTOS = {
  bahia_escolar: { txt: '562 UF', fuente: 'M6, precios unitarios SERVIU 2025' },
  ensanche_salida: { txt: '1.173 UF (47–1.484 UF)', fuente: 'M6, precios unitarios SERVIU 2025' },
  semaforo_adaptativo: { txt: '10–40 UF por controlador (reprogramación; equipos adaptativos n/d)', fuente: 'costos_permisos_concesion.md' },
  reprogramacion_semaforica: { txt: '10–40 UF por controlador', fuente: 'La Tercera, reconfiguración de semáforos' },
  escalonamiento_escolar: { txt: '0 UF (acuerdo de horario, sin obra)', fuente: 'supuesto del equipo' },
};

const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const n = (v, d = 0) => (v == null || Number.isNaN(+v) ? 'n/d' : (+v).toLocaleString('es-CL', { maximumFractionDigits: d, minimumFractionDigits: d }));
const pct = (v, b) => (v == null || !b ? null : ((v - b) / b) * 100);
const signo = p => (p == null ? 'n/d' : `${p > 0 ? '+' : p < 0 ? '−' : ''}${n(Math.abs(p), 1)} %`);
const sello = ok => (ok == null ? '<span class="gris">base</span>' : ok ? '<span class="ok">No traslada</span>' : '<span class="bad">Traslada</span>');

function documento(titulo, subtitulo, cuerpo) {
  const hoy = new Date().toLocaleDateString('es-CL', { day: 'numeric', month: 'long', year: 'numeric' });
  return `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>${esc(titulo)} · Cauce</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#17202a;max-width:860px;margin:32px auto;padding:0 24px}
header{display:flex;justify-content:space-between;align-items:flex-start;border-bottom:3px solid #12b886;padding-bottom:12px;margin-bottom:20px}
h1{font-size:22px;margin:0}h2{font-size:16px;margin:26px 0 8px;border-bottom:1px solid #dde3ea;padding-bottom:4px}
.marca{font-weight:800;font-size:18px;color:#0b7a5a}.sub{color:#5b6b7b;font-size:13px}
table{border-collapse:collapse;width:100%;margin:6px 0}td,th{border-bottom:1px solid #e6ebf0;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f4f7fa;font-weight:600}td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}
.ok{color:#0b7a5a;font-weight:700}.bad{color:#c0392b;font-weight:700}.gris{color:#7b8794}
.rec{background:#e9f9f2;border-left:4px solid #12b886;padding:10px 14px;margin:12px 0}
.nota{color:#5b6b7b;font-size:12px}.kpis{display:flex;gap:12px;flex-wrap:wrap}.kpi{flex:1;min-width:150px;border:1px solid #dde3ea;border-radius:8px;padding:10px}
.kpi b{display:block;font-size:20px}.imprimir{background:#12b886;color:#fff;border:0;border-radius:6px;padding:8px 14px;font-weight:600;cursor:pointer}
@media print{.imprimir{display:none}body{margin:0}}
</style></head><body>
<header><div><div class="marca">Cauce · que el taco no se desborde</div><h1>${esc(titulo)}</h1><div class="sub">${esc(subtitulo)} · ${hoy}</div></div>
<button class="imprimir" onclick="print()">Guardar como PDF</button></header>
${cuerpo}
<h2>Cómo leer este informe</h2>
<p class="nota">Todos los escenarios usan la misma demanda que la situación actual. La prueba de no traslado falla si una calle vecina gana más de 5 % (y más de 5 veh-h) de demora o más de 50 m de fila. Geometría, demanda y giros son supuestos del modelo salvo que se indique evidencia observada; ver SUPUESTOS.md del proyecto. Costos referenciales, sin diseño de ingeniería ni IVA.</p>
</body></html>`;
}

function bajar(html, nombre) {
  const url = URL.createObjectURL(new Blob([html], { type: 'text/html;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url; a.download = nombre; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
const slug = s => String(s || 'cruce').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-zA-Z0-9]+/g, '_').replace(/^_|_$/g, '').toLowerCase();

// Nudo guardado (Kennedy, Vespucio): data = JSON del visor; escId = escenario elegido.
export function informeNudo(data, escElegido) {
  // con "Actual" a la vista, el informe se centra en la propuesta (la tabla igual muestra todos)
  const escId = escElegido === 'actual' && data.escenarios.propuesta ? 'propuesta' : escElegido;
  const E = data.escenarios, A = E.actual, S = E[escId] || A;
  const ka = A.kpi, ks = S.kpi;
  const filas = Object.entries(E).map(([id, s]) => {
    const k = s.kpi, p = id === 'actual' ? null : pct(k.demora_total_vehh, ka.demora_total_vehh);
    return `<tr${id === escId ? ' style="background:#f0fbf6"' : ''}><td>${esc(s.etiqueta)}</td><td class="r">${n(k.demora_total_vehh)}</td><td class="r">${id === 'actual' ? '—' : signo(p)}</td>
<td class="r">${n(k.demora_aledanas_vehh, 1)}</td><td class="r">${n(k.completados_punta)}</td><td class="r">${n(k.pendientes_punta)}</td><td>${sello(id === 'actual' ? null : k.no_desplaza_taco)}</td></tr>`;
  }).join('');
  const p = pct(ks.demora_total_vehh, ka.demora_total_vehh);
  const desp = (S.desplazamiento || []).map(c => `<tr><td>${esc(c.nombre)}</td><td class="r">${n(c.demora_base_vehh, 1)}</td><td class="r">${n(c.demora_prop_vehh, 1)}</td>
<td class="r">${n(c.fila_max_base_m)}</td><td class="r">${n(c.fila_max_prop_m)}</td><td>${c.cumple ? '<span class="ok">cumple</span>' : '<span class="bad">no cumple</span>'}</td></tr>`).join('');
  const meds = (S.medidas_geo || []).filter((m, i, a) => a.findIndex(x => x.id === m.id) === i).map(m => {
    const c = COSTOS[m.id];
    return `<tr><td><b>${esc(m.nombre)}</b><br><span class="nota">${esc(m.descripcion || '')}</span></td><td>${c ? esc(c.txt) : 'n/d'}</td><td>${(m.permisos || []).map(esc).join('; ') || 'n/d'}</td></tr>`;
  }).join('');
  const ventana = data.ventana === 'dia' ? 'día completo (24 h)' : 'punta mañana';
  const cuerpo = `
<div class="kpis">
 <div class="kpi"><span class="nota">Demora total, ${esc(S.etiqueta)}</span><b>${n(ks.demora_total_vehh)} veh-h</b><span class="nota">actual ${n(ka.demora_total_vehh)} veh-h</span></div>
 <div class="kpi"><span class="nota">Cambio vs actual</span><b class="${p < 0 ? 'ok' : 'bad'}">${escId === 'actual' ? '—' : signo(p)}</b><span class="nota">misma demanda</span></div>
 <div class="kpi"><span class="nota">Prueba de no traslado</span><b>${escId === 'actual' ? '—' : ks.no_desplaza_taco ? '<span class="ok">Aprueba</span>' : '<span class="bad">Falla</span>'}</b><span class="nota">calles vecinas</span></div>
 <div class="kpi"><span class="nota">Inversión con costo publicado</span><b>${n(ks.capex_uf)} UF</b><span class="nota">${ks.ahorro_clp_anual > 0 ? `ahorro social ${n(ks.ahorro_clp_anual / 1e6, 1)} MM CLP/año` : 'sin ahorro social'}</span></div>
</div>
<h2>Actual vs propuestas (${ventana}, misma demanda)</h2>
<table><tr><th>Escenario</th><th class="r">Demora veh-h</th><th class="r">vs actual</th><th class="r">Demora calles vecinas</th><th class="r">Viajes completados</th><th class="r">Pendientes</th><th>Traslado</th></tr>${filas}</table>
${escId !== 'actual' && desp ? `<h2>Prueba de no traslado: ${esc(S.etiqueta)}</h2>
<table><tr><th>Calle vecina</th><th class="r">Demora actual veh-h</th><th class="r">Demora propuesta veh-h</th><th class="r">Fila actual m</th><th class="r">Fila propuesta m</th><th>Resultado</th></tr>${desp}</table>` : ''}
${meds ? `<h2>Medidas, costo y permisos</h2><table><tr><th>Medida</th><th>Costo (CAPEX)</th><th>Permisos</th></tr>${meds}</table>
<p class="nota">Referencia M6: salida a 2 pistas 1.173 UF (rango 47–1.484 UF), bahía escolar 562 UF. Fuente: configs/catalogo_medidas.yaml.</p>` : ''}`;
  bajar(documento(`Informe ${data.nombre}`, `Escenario: ${S.etiqueta}`, cuerpo), `cerotaco_${slug(data.id || data.nombre)}_${escId}.html`);
}

// Cruce de Explorar: res = respuesta de /api/analizar (o círculo precalculado).
export function informeExplorar(res, nombre) {
  const r = res.resumen || {}, f = res.ficha || {}, a = r.actual || {};
  const ids = ['actual', 'reprogramacion', 'propuesta', 'propuesta_escolar'].filter(k => r[k]);
  const filas = ids.map(k => {
    const s = r[k], p = k === 'actual' ? null : pct(s.demora_total_vehh, a.demora_total_vehh);
    return `<tr${k === r.recomendacion ? ' style="background:#f0fbf6"' : ''}><td>${esc(s.etiqueta)}${k === r.recomendacion ? ' <b class="ok">· recomendada</b>' : ''}</td><td class="r">${n(s.demora_total_vehh, 1)}</td>
<td class="r">${k === 'actual' ? '—' : signo(p)}</td><td class="r">${n(s.demora_aledanas_vehh, 1)}</td><td class="r">${n(s.completados)}</td><td>${sello(k === 'actual' ? null : s.no_traslada)}</td></tr>`;
  }).join('');
  const rec = r[r.recomendacion];
  const meds = (f.medidas || []).map(m => `<tr><td><b>${esc(m.nombre)}</b><br><span class="nota">${esc(m.descripcion || '')}</span></td>
<td>${m.capex_uf != null ? `${n(m.capex_uf)} UF` : m.capex_uf_min != null ? `${n(m.capex_uf_min)}–${n(m.capex_uf_max)} UF` : 'n/d'}</td></tr>`).join('');
  const titulo = nombre || (res.red?.contexto?.comunas?.length ? `Cruce en ${res.red.contexto.comunas.join(', ')}` : 'Cruce de Santiago');
  const cuerpo = `
${rec ? `<div class="rec"><b>Recomendación:</b> ${esc(rec.etiqueta)}: ${signo(pct(rec.demora_total_vehh, a.demora_total_vehh))} de demora en 24 h con la misma demanda, ${rec.no_traslada ? '<span class="ok">sin trasladar la fila</span>' : '<span class="bad">traslada la fila</span>'}.</div>` : ''}
<h2>Actual vs propuestas (24 h, misma demanda)</h2>
<table><tr><th>Escenario</th><th class="r">Demora veh-h</th><th class="r">vs actual</th><th class="r">Demora calles vecinas</th><th class="r">Viajes completados</th><th>Traslado</th></tr>${filas}</table>
${meds ? `<h2>Medidas y costo</h2><table><tr><th>Medida</th><th>Costo (CAPEX)</th></tr>${meds}
<tr><td><b>Total</b></td><td><b>${n(f.costos?.capex_uf_min)}${f.costos?.capex_uf_max !== f.costos?.capex_uf_min ? `–${n(f.costos?.capex_uf_max)}` : ''} UF</b></td></tr></table><p class="nota">${esc(f.costos?.nota || '')}</p>` : ''}
${f.permisos?.length ? `<h2>Permisos</h2><ul>${f.permisos.map(p => `<li><b>${esc(p.entidad)}</b>: ${esc(p.tramite)}</li>`).join('')}</ul>` : ''}
${f.texto ? `<h2>Ficha</h2><p>${esc(f.texto)}</p>` : ''}
${f.datos?.faltan?.length ? `<h2>Datos que faltan</h2><ul>${f.datos.faltan.map(d => `<li><b>${esc(d.dato)}</b>: ${esc(d.por_que)} <i>Pedir a: ${esc(d.pedir_a)}.</i></li>`).join('')}</ul>` : ''}
<p class="nota">Estudio exploratorio generado automáticamente desde OpenStreetMap: no reemplaza un estudio calibrado.</p>`;
  bajar(documento(`Informe ${titulo}`, 'Explorar Santiago · estudio exploratorio', cuerpo), `cerotaco_${slug(titulo)}.html`);
}
