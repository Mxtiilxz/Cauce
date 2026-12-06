"""Mapbox typical (historic-pattern) travel times per road segment.

  check:   python3 -I scripts/mapbox_collect.py check   <segments.geojson> <plan.json>
  collect: python3 -I scripts/mapbox_collect.py collect <plan.json> <out_csv> <start_iso_local> <n_slots> [slot_min=15]

Each movement is a chain of waypoints placed ~25 m inside each segment (never on a junction node) with a
bearing constraint, so Mapbox cannot snap onto the opposite carriageway or a parallel collector road.
Leg i of a movement is attributed to segment i. Movements are packed into requests of <=25 waypoints.
'check' runs one free-flow slot, drops legs whose length does not match OSM, and writes the plan.
Reads MAPBOX_TOKEN from <project>/.env. Resumable.
"""
import sys, os, json, csv, time, urllib.request, urllib.error, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm_graph as og

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOK = next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env')) if l.startswith('MAPBOX_TOKEN='))
OFF = 25.0
REF_SLOT = '2026-10-07T03:00'


def point_at(coords, dist):
    """point and bearing at distance `dist` (m) from the start of a [lon,lat] polyline"""
    acc = 0
    for a, b in zip(coords, coords[1:]):
        d = og.hav((a[1], a[0]), (b[1], b[0]))
        if acc + d >= dist and d > 0:
            t = (dist - acc) / d
            p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
            return p, og.bearing((a[1], a[0]), (b[1], b[0]))
        acc += d
    a, b = coords[-2], coords[-1]
    return b, og.bearing((a[1], a[0]), (b[1], b[0]))


def movement_points(fc, segs):
    g = {f['properties']['id']: f for f in fc['features']}
    pts = []
    for k, s in enumerate(segs):
        c = g[s]['geometry']['coordinates']; L = g[s]['properties']['length_m']
        pts.append(point_at(c, min(OFF, L / 3)))
    last = g[segs[-1]]
    pts.append(point_at(last['geometry']['coordinates'], max(last['properties']['length_m'] - min(OFF, last['properties']['length_m'] / 3), 0)))
    # legs: pts[i] -> pts[i+1] attributed to segs[i]  (last leg ends inside last segment)
    return pts


def requests_for(plan_movs):
    """pack movements into requests of <= 25 waypoints"""
    reqs, cur = [], []
    for mk, m in plan_movs.items():
        n = len(m['points'])
        if cur and sum(len(plan_movs[x]['points']) for x in cur) + n > 25:
            reqs.append(cur); cur = []
        cur.append(mk)
    if cur: reqs.append(cur)
    return reqs


def call(points, depart):
    q = ';'.join(f'{p[0]:.7f},{p[1]:.7f}' for p, _ in points)
    b = ';'.join(f'{round(h) % 360},30' for _, h in points)
    url = (f'https://api.mapbox.com/directions/v5/mapbox/driving-traffic/{q}?depart_at={depart}'
           f'&bearings={b}&overview=false&access_token={TOK}')
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                d = json.load(r)
            if d.get('code') == 'Ok': return d
            raise RuntimeError(d)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(3 * (attempt + 1)); continue
            raise RuntimeError(f'HTTP {e.code}: {e.read()[:300]}')
        except (urllib.error.URLError, TimeoutError):
            time.sleep(3 * (attempt + 1))
    raise RuntimeError('max retries')


def run_slot(plan, depart):
    """returns list of (movement, leg_index, segment, distance, duration, duration_typical)"""
    out = []
    for req in plan['requests']:
        pts, owners = [], []
        for mk in req:
            m = plan['movements'][mk]
            if pts: owners.append(None)          # connector leg between movements
            pts += [tuple(x) for x in m['points']]
            owners += [(mk, i, s) for i, s in enumerate(m['segments'])]
        d = call(pts, depart)
        legs = d['routes'][0]['legs']
        assert len(legs) == len(owners), (len(legs), len(owners))
        for o, l in zip(owners, legs):
            if o is None: continue
            out.append((o[0], o[1], o[2], l['distance'], l['duration'], l.get('duration_typical')))
    return out


def check(gj, plan_p):
    fc = json.load(open(gj))
    L = {f['properties']['id']: f['properties']['length_m'] for f in fc['features']}
    movs = {mk: {'segments': mv['segments'], 'points': movement_points(fc, mv['segments'])}
            for mk, mv in fc['movements'].items()}
    plan = {'case': fc['case'], 'movements': movs}
    plan['requests'] = requests_for(movs)
    rows = run_slot(plan, REF_SLOT)
    o = lambda s: min(OFF, L[s] / 3)
    def expected(mk, i):
        segs = movs[mk]['segments']
        if i == len(segs) - 1: return L[segs[i]] - 2 * o(segs[i])
        return L[segs[i]] - o(segs[i]) + o(segs[i + 1])
    bad = set()
    for mk, i, s, dist, dur, typ in rows:
        if abs(dist - expected(mk, i)) > max(40, 0.25 * L[s]):
            bad.add((mk, i)); print(f'  BAD {mk} {s} osm={L[s]:.0f} mapbox={dist:.0f}')
    plan['bad_legs'] = sorted([list(b) for b in bad])
    seen = {s for mk, i, s, *_ in rows if (mk, i) not in bad}
    plan['uncovered_segments'] = sorted(set(L) - seen)
    json.dump(plan, open(plan_p, 'w'), indent=1)
    print(f'{len(rows)} legs, {len(bad)} bad, {len(plan["requests"])} requests/slot, uncovered: {plan["uncovered_segments"]}')


def collect(plan_p, out, start, n_slots, step):
    plan = json.load(open(plan_p)); bad = {tuple(b) for b in plan['bad_legs']}
    done = set()
    if os.path.exists(out):
        done = {r['slot_local'] for r in csv.DictReader(open(out))}
    new = not os.path.exists(out)
    f = open(out, 'a', newline=''); w = csv.writer(f)
    if new:
        w.writerow(['slot_local', 'movement', 'leg', 'segment_id', 'distance_m', 'duration_s',
                    'duration_typical_s', 'queried_at_utc'])
    t0 = dt.datetime.fromisoformat(start)
    import threading
    from concurrent.futures import ThreadPoolExecutor
    lock = threading.Lock()
    slots = [(t0 + dt.timedelta(minutes=step * k)).strftime('%Y-%m-%dT%H:%M') for k in range(n_slots)]
    slots = [x for x in slots if x not in done]
    def work(slot):
        rows = run_slot(plan, slot)
        now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        with lock:
            for mk, i, s, dist, dur, typ in rows:
                if (mk, i) in bad: continue
                w.writerow([slot, mk, i, s, round(dist, 1), round(dur, 2), typ if typ is None else round(typ, 2), now])
            f.flush(); print(slot, 'ok', flush=True)
    with ThreadPoolExecutor(int(os.environ.get('MB_WORKERS', '4'))) as ex:
        for _ in ex.map(work, slots): pass

if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'collect':
        collect(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]),
                int(sys.argv[6]) if len(sys.argv) > 6 else 15)
