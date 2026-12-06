"""Turn raw Mapbox / TomTom collections into per-segment speed series, movement indices and evidence metrics.

usage: python3 -I scripts/analyze.py <case_dir_name>      e.g. case1
writes: data/<case>.json (viewer input) and data/<case>_metrics.json
"""
import sys, os, json, csv, gzip, math, statistics as st, collections, datetime as dt


def open_csv(path):
    """Lee <path> o, si no existe, <path>.gz (los crudos se versionan comprimidos)."""
    if os.path.exists(path): return open(path, newline='')
    return gzip.open(path + '.gz', 'rt', newline='')

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
case = sys.argv[1]
fc = json.load(open(f'{BASE}/cases/{case}/segments.geojson'))
SEG = {f['properties']['id']: f['properties'] for f in fc['features']}
DAYS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']


def pct(v, p):
    v = sorted(v); k = (len(v) - 1) * p; f = math.floor(k); c = math.ceil(k)
    return v[f] if f == c else v[f] + (v[c] - v[f]) * (k - f)


def slots_of(rows):
    return sorted({r['slot_local'][:16] for r in rows})


# ---------------- Mapbox: per segment speeds ----------------
mb_rows = list(csv.DictReader(open_csv(f'{BASE}/raw/mapbox/{case}_week.csv')))
SL = slots_of(mb_rows); IDX = {s: i for i, s in enumerate(SL)}; N = len(SL)
mb_speed = collections.defaultdict(lambda: [[] for _ in range(N)])        # seg -> slot -> [kmh]
mb_leg = {}                                                               # (mov, leg, slot) -> (dist, dur_typ)
for r in mb_rows:
    typ = float(r['duration_typical_s'] or r['duration_s'])
    d = float(r['distance_m'])
    if typ <= 0 or d <= 0: continue
    i = IDX[r['slot_local'][:16]]
    mb_speed[r['segment_id']][i].append(d / typ * 3.6)
    mb_leg[(r['movement'], int(r['leg']), i)] = (d, typ)
seg_mb = {}
for s, series in mb_speed.items():
    sp = [st.mean(x) if x else None for x in series]
    vals = [x for x in sp if x is not None]
    ff = pct(vals, 0.95)
    seg_mb[s] = {'speed': sp, 'ff': ff, 'ratio': [None if x is None else min(1.0, x / ff) for x in sp]}

# movement series (Mapbox): travel time vs free-flow time over the legs of the movement
mov_mb = {}
for mk, mv in fc['movements'].items():
    tt, fft = [], []
    legs = sorted({l for (m, l, _) in mb_leg if m == mk})
    for i in range(N):
        a = b = 0.0; ok = True
        for l in legs:
            if (mk, l, i) not in mb_leg: ok = False; break
            d, t = mb_leg[(mk, l, i)]
            s = mv['segments'][l]
            a += t; b += d / (seg_mb[s]['ff'] / 3.6)
        tt.append(round(a, 1) if ok else None); fft.append(round(b, 1) if ok else None)
    mov_mb[mk] = {'tt': tt, 'ff': fft}

# ---------------- TomTom: per leg (may span merged segments) ----------------
tt_path = f'{BASE}/raw/tomtom/{case}_week.csv'
seg_tt, mov_tt = {}, {}
tt_cov = collections.defaultdict(set)
if os.path.exists(tt_path) or os.path.exists(tt_path + '.gz'):
    acc = collections.defaultdict(lambda: [[] for _ in range(N)])
    ffacc = collections.defaultdict(list)
    mv_acc = collections.defaultdict(lambda: [[0.0, 0.0, 0] for _ in range(N)])
    def leg_slot(r):
        # bin by the leg's own departure time (the chained route reaches later legs later)
        t = dt.datetime.fromisoformat(r['departure']).replace(tzinfo=None)
        t = t.replace(second=0, microsecond=0)
        t -= dt.timedelta(minutes=t.minute % 15)
        if (r['departure'][11:13], r['departure'][14:16]) != (None, None) and int(r['departure'][14:16]) % 15 >= 8:
            t += dt.timedelta(minutes=15)
        return IDX.get(t.strftime('%Y-%m-%dT%H:%M'))
    tt_rows = [r for r in csv.DictReader(open_csv(tt_path))]
    for r in tt_rows:
        i = leg_slot(r)
        if i is None: continue
        L, h, nt = float(r['leg_len_m']), float(r['historic_s']), float(r['notraffic_s'])
        if h <= 0 or nt <= 0: continue
        for s in r['segments'].split('+'):
            acc[s][i].append((L / h * 3.6, L / nt * 3.6))
        m = mv_acc[r['movement']][i]; m[0] += h; m[1] += nt; m[2] += 1
        tt_cov[r['movement']].update(r['segments'].split('+'))
    for s, series in acc.items():
        sp = [st.mean(x[0] for x in v) if v else None for v in series]
        ff = st.mean(x[1] for v in series for x in v)
        seg_tt[s] = {'speed': sp, 'ff': ff, 'ratio': [None if x is None else min(1.0, x / ff) for x in sp]}
    for mk, series in mv_acc.items():
        mov_tt[mk] = {'tt': [round(x[0], 1) if x[2] else None for x in series],
                      'ff': [round(x[1], 1) if x[2] else None for x in series]}


# ---------------- metrics ----------------
def dow(i): return dt.datetime.fromisoformat(SL[i]).weekday()
def hour(i): return SL[i][11:16]


def corr(a, b):
    p = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(p) < 10: return None
    xs, ys = zip(*p); mx, my = st.mean(xs), st.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in p)
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return round(num / den, 3) if den else None


metrics = {'case': case, 'slots': N, 'first_slot': SL[0], 'last_slot': SL[-1], 'movements': {}}
for mk, mv in fc['movements'].items():
    m = mov_mb[mk]
    tti = [t / f if t and f else None for t, f in zip(m['tt'], m['ff'])]
    wd = [i for i in range(N) if dow(i) < 5 and tti[i] is not None]
    if not wd: continue
    worst = max(wd, key=lambda i: tti[i])
    night = [m['ff'][i] for i in range(N) if m['ff'][i]]
    # minutes per weekday with TTI >= 1.5 (each slot = 15 min)
    hrs_15 = {DAYS[d]: sum(15 for i in range(N) if dow(i) == d and tti[i] and tti[i] >= 1.5) / 60 for d in range(7)}
    hrs_20 = {DAYS[d]: sum(15 for i in range(N) if dow(i) == d and tti[i] and tti[i] >= 2.0) / 60 for d in range(7)}
    e = {'label': mv['label'], 'length_m': mv['length_m'],
         'freeflow_min': round(st.median(night) / 60, 2),
         'peak': {'slot': SL[worst], 'day': DAYS[dow(worst)], 'hour': hour(worst),
                  'tt_min': round(m['tt'][worst] / 60, 2), 'tti': round(tti[worst], 2),
                  'extra_min': round((m['tt'][worst] - m['ff'][worst]) / 60, 2)},
         'hours_tti_ge_1_5': hrs_15, 'hours_tti_ge_2_0': hrs_20}
    if mk in mov_tt:
        t2 = mov_tt[mk]; tti2 = [t / f if t and f else None for t, f in zip(t2['tt'], t2['ff'])]
        # compare on the same road: Mapbox TTI restricted to the segments TomTom covers for this movement
        shared = [s for s in mv['segments'] if s in seg_tt and s in seg_mb and s in tt_cov.get(mk, set())]
        tti_mb_sh = []
        for i in range(N):
            sp = [seg_mb[s]['speed'][i] for s in shared]
            if not shared or any(x is None for x in sp): tti_mb_sh.append(None); continue
            t = sum(SEG[s]['length_m'] / x for s, x in zip(shared, sp))
            f = sum(SEG[s]['length_m'] / seg_mb[s]['ff'] for s in shared)
            tti_mb_sh.append(t / f)
        e['tomtom'] = {'corr_tti_same_segments': corr(tti_mb_sh, tti2),
                       'shared_length_m': round(sum(SEG[s]['length_m'] for s in shared)),
                       'peak_tti': round(max(x for x in tti2 if x), 2),
                       'peak_tti_mapbox_same_segments': round(max(x for x in tti_mb_sh if x), 2) if any(tti_mb_sh) else None}
    metrics['movements'][mk] = e

# segment hot list: weekday slots with ratio < 0.4 (congested), by segment
hot = []
for s, v in seg_mb.items():
    bad = [i for i in range(N) if dow(i) < 5 and v['ratio'][i] is not None and v['ratio'][i] < 0.4]
    if bad:
        mn = min(range(N), key=lambda i: v['speed'][i] if v['speed'][i] is not None else 1e9)
        hot.append({'segment': s, 'name': SEG[s]['name'] or SEG[s]['highway'], 'destination': SEG[s]['destination'],
                    'highway': SEG[s]['highway'], 'weekday_hours_below_40pct': len(bad) * 15 / 60 / 5,
                    'ff_kmh': round(v['ff'], 1), 'min_kmh': round(v['speed'][mn], 1), 'min_at': SL[mn]})
hot.sort(key=lambda x: -x['weekday_hours_below_40pct'])
metrics['hot_segments'] = hot[:15]
both = [s for s in seg_mb if s in seg_tt]
metrics['segment_corr_mapbox_tomtom_median'] = (
    round(st.median([c for c in (corr(seg_mb[s]['ratio'], seg_tt[s]['ratio']) for s in both) if c is not None]), 3)
    if both else None)

os.makedirs(f'{BASE}/data', exist_ok=True)
json.dump(metrics, open(f'{BASE}/data/{case}_metrics.json', 'w'), ensure_ascii=False, indent=1)


# ---------------- viewer payload (compact ints) ----------------
def q(v, k=100): return [None if x is None else round(x * k) for x in v]


out = {'case': case, 'center': fc['center'], 'slots': SL,
       'features': fc['features'],
       'mb': {s: {'ff': round(v['ff'], 1), 'kmh': [None if x is None else round(x, 1) for x in v['speed']], 'r': q(v['ratio'])}
              for s, v in seg_mb.items()},
       'tt': {s: {'ff': round(v['ff'], 1), 'kmh': [None if x is None else round(x, 1) for x in v['speed']], 'r': q(v['ratio'])}
              for s, v in seg_tt.items()},
       'movements': {mk: {'label': mv['label'], 'segments': mv['segments'], 'length_m': mv['length_m'],
                          'mb': mov_mb[mk], 'tt': mov_tt.get(mk)} for mk, mv in fc['movements'].items()},
       'metrics': metrics}
json.dump(out, open(f'{BASE}/data/{case}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(f'{case}: {N} slots, {len(seg_mb)} seg mapbox, {len(seg_tt)} seg tomtom -> data/{case}.json')
