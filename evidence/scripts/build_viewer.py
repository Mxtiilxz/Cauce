"""Inline data/case*.json into viewer/template.html -> viewer/index.html (works from file://)."""
import json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

META = {
    'case1': {
        'title': 'Caso 1 · Ruta 5 × Vespucio Norte (Quilicura)', 'zoom': 14.6, 'defaultMv': 'N->E',
        'official': [
            ['Estudio de Capacidad Vial PRC Quilicura (Infracon, mayo 2020, pp. 23–25): «los ejes Américo Vespucio y Autopista Central son los que tienen mayores saturaciones» en punta mañana; Vespucio supera 15.000 veq/h y Autopista Central ~10.000 veq/h. ', 'http://prcquilicura.cl/wp-content/uploads/2021/03/ARCHIVO3_PRC_QUILICURA_EST_CAP_VIAL.pdf'],
            ['DGC MOP: acuerdo con VíasChile por el proyecto «Modificación Nudo Quilicura: Túnel Lo Ruiz», obra de UF 10 millones que «permitirá liberar tránsito al Nudo Quilicura». ', 'https://concesiones.mop.gob.cl/direccion-general-de-concesiones-y-viaschile-firman-acuerdo-para-desarrollar-el-proyecto-modificacion-nudo-quilicura-tunel-lo-ruiz/'],
            ['D.S. MOP N°217 (2021), Convenio Ad-Referéndum N°9: obras complementarias del Nudo Quilicura de cargo del MOP. ', 'https://concesiones.mop.gob.cl/uploads/sites/4/2025/01/Decreto-Supremo-N%C2%B0217-del-27.10.2021-Convenio-Ad-Referendum-N%C2%B09.pdf'],
            ['Díptico DGC Sistema Norte-Sur, marzo 2026 (demanda mensual de Autopista Central y composición vehicular). ', 'https://concesiones.mop.gob.cl/uploads/sites/4/2026/05/Diptico_SNS_2026_03.pdf'],
        ]},
    'case2': {
        'title': 'Caso 2 · Av. Kennedy × Manquehue (Las Condes)', 'zoom': 15.0, 'defaultMv': None,
        'official': [
            ['PIIMEP Las Condes, resumen ejecutivo (sept. 2025, p. 47), citando el Plan Maestro de Transporte Santiago 2025: propone «nuevos puentes caleteras para el mejoramiento del nudo Manquehue – Av. Kennedy». ', 'https://archivos.lascondes.cl/descargas/2025/landings/piimep/2025_09_10_PIIMEP_Resumen_Ejecutivo.pdf'],
            ['Costanera Norte: Tarifa de Saturación en horas punta (reconocimiento contractual de saturación en la concesión). ', 'https://www.costaneranorte.cl/pages/noticias/2006/tarifas_saturacion.htm'],
            ['Costanera Norte, obras Túnel Av. Kennedy (rediseños sucesivos del eje). ', 'https://web.costaneranorte.cl/autopista/nuevas-obras/tunel-av-kennedy/'],
        ]},
}
METHODS = [
    'Geometría: OpenStreetMap (Overpass API), dividida en tramos dirigidos de ≤300 m que cubren todos los movimientos entre los brazos del nudo.',
    'Fuente principal: Mapbox Directions (perfil driving-traffic, campo duration_typical) consultada para cada franja de 15 min de la semana, con waypoints dentro de cada tramo y restricción de rumbo (bearing) para no caer en la calzada contraria. Cada tramo se validó contra su largo en OSM.',
    'Segunda fuente independiente: TomTom Routing API (historicTrafficTravelTimeInSeconds y noTrafficTravelTimeInSeconds), asignada a la hora real de salida de cada tramo.',
    'Velocidad de flujo libre de cada tramo = percentil 95 de su velocidad en la semana (Mapbox) o tiempo sin tráfico (TomTom).',
    'Ambas fuentes son perfiles históricos típicos por día de la semana construidos con GPS de vehículos reales, no mediciones de un día puntual.',
]
LIMITS = [
    'Son velocidades y tiempos de viaje, no conteos de vehículos: muestran dónde y cuándo se pierde velocidad, no cuántos autos pasan.',
    'El perfil histórico promedia muchas semanas; no captura incidentes puntuales de un día específico.',
    'En Mapbox, cada consulta agrupa hasta 2–3 movimientos; los movimientos que van después en la consulta pueden quedar desfasados hasta ~15 min.',
    'TomTom no cubre algunos ramales (sitúa el punto en la calzada contigua); en esos tramos sólo hay dato Mapbox.',
    'Las citas textuales de los documentos oficiales se verificaron contra el PDF/página original; el estudio del PRC Quilicura usa un modelo de transporte (ESTRAUS) y datos 2012–2015, por eso se usa como respaldo y no como medición actual.',
]


def fmt(x, n=1): return f'{x:.{n}f}'.replace('.', ',')


def findings(d):
    m = d['metrics']; mv = m['movements']
    out = []
    ranked = sorted(mv.items(), key=lambda kv: -kv[1]['peak']['tti'])
    for k, v in ranked[:3]:
        p = v['peak']
        out.append(f"{v['label']}: {fmt(v['freeflow_min'])} min a flujo libre → {fmt(p['tt_min'])} min el {p['day'].lower()} a las {p['hour']} "
                   f"(×{fmt(p['tti'], 2)}, +{fmt(p['extra_min'])} min).")
    wk = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes']
    worst_h = max(mv.values(), key=lambda v: sum(v['hours_tti_ge_1_5'][x] for x in wk))
    h = sum(worst_h['hours_tti_ge_1_5'][x] for x in wk) / 5
    out.append(f"{worst_h['label']}: en promedio {fmt(h)} h por día hábil con viaje al menos 50% más lento que a flujo libre "
               f"(domingo: {fmt(worst_h['hours_tti_ge_1_5']['Domingo'])} h).")
    for hs in m['hot_segments'][:3]:
        nm = hs['name'] if hs['highway'] != hs['name'] else ('ramal' if 'link' in hs['highway'] else hs['highway'])
        dest = f" hacia {hs['destination']}" if hs['destination'] else ''
        out.append(f"Tramo crítico: {nm}{dest} — baja de {round(hs['ff_kmh'])} a {round(hs['min_kmh'])} km/h; "
                   f"{fmt(hs['weekday_hours_below_40pct'])} h por día hábil bajo 40% de su velocidad libre.")
    cs = [v['tomtom']['corr_tti_same_segments'] for v in mv.values() if v.get('tomtom') and v['tomtom']['corr_tti_same_segments'] is not None]
    if cs:
        med = m['segment_corr_mapbox_tomtom_median']
        lead = ('Las dos fuentes coinciden' if med >= 0.75 else
                'Las dos fuentes coinciden sólo parcialmente (zona urbana con semáforos; se usa Mapbox como referencia)')
        out.append(f"{lead}: correlación Mapbox–TomTom por tramo (mediana) = {fmt(med, 2)}; "
                   f"por movimiento entre {fmt(min(cs), 2)} y {fmt(max(cs), 2)}.")
    return out


cases = {}
for c in ('case1', 'case2'):
    p = f'{BASE}/data/{c}.json'
    if not os.path.exists(p): continue
    d = json.load(open(p))
    meta = META[c]
    dm = meta['defaultMv'] or max(d['metrics']['movements'], key=lambda k: d['metrics']['movements'][k]['peak']['tti'])
    cases[c] = {'title': meta['title'], 'center': d['center'], 'zoom': meta['zoom'], 'defaultMv': dm,
                'slots': d['slots'], 'features': d['features'], 'mb': d['mb'], 'tt': d['tt'],
                'movements': d['movements'], 'findings': findings(d), 'methods': METHODS,
                'official': meta['official'], 'limits': LIMITS}
html = open(f'{BASE}/viewer/template.html').read().replace('/*__DATA__*/null', json.dumps(cases, ensure_ascii=False, separators=(',', ':')))
open(f'{BASE}/viewer/index.html', 'w').write(html)   # versionado: SIN clave Carto
print('viewer/index.html', round(len(html) / 1024), 'KB; cases:', list(cases))


def carto_key():
    """VITE_CARTO_KEY del entorno o de CeroTaco/.env (no se imprime ni se versiona)."""
    k = os.environ.get('VITE_CARTO_KEY', '')
    env = os.path.join(os.path.dirname(BASE), '.env')
    if not k and os.path.exists(env):
        k = next((l.split('=', 1)[1].strip() for l in open(env) if l.startswith('VITE_CARTO_KEY=')), '')
    return k


_k = carto_key()
if _k:   # copia local con clave para abrir con doble clic (ignorada en git)
    open(f'{BASE}/viewer/index_local.html', 'w').write(html.replace("/*__CARTO_KEY__*/''", json.dumps(_k)))
    print('viewer/index_local.html con clave Carto (no se versiona)')
else:
    print('sin VITE_CARTO_KEY: el mapa base sale con marca de agua "API KEY REQUIRED"')
for c, v in cases.items():
    print(c); [print('  -', f) for f in v['findings']]
