"""TomTom historic travel times per road segment, one request per time slot.

  calibrate: python3 -I scripts/tomtom_chain.py calibrate <segments.geojson> <plan.json>
  collect:   python3 -I scripts/tomtom_chain.py collect <plan.json> <out_csv> <start_iso_local> <n_slots> [slot_min=15]

All movements of a case are chained in a single route (TomTom allows 150 waypoints); each leg between
consecutive waypoints is one segment (or a few merged segments). Calibration drops waypoints that TomTom
snaps onto the wrong carriageway (detected because the leg length does not match the OSM length).
Collection is resumable: slots already present in the CSV are skipped.
Reads TOMTOM_KEY from <project>/.env.
"""
import sys, os, json, csv, time, urllib.request, urllib.error, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEY = next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env')) if l.startswith('TOMTOM_KEY='))
REF_SLOT = '2026-10-07T03:00:00'   # free-flow reference used for calibration


def query(wps, depart):
    loc = ':'.join(f'{lat:.7f},{lon:.7f}' for lon, lat in wps)
    url = (f'https://api.tomtom.com/routing/1/calculateRoute/{loc}/json?departAt={depart}'
           f'&computeTravelTimeFor=all&traffic=true&routeType=fastest&travelMode=car&key={KEY}')
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(3 * (attempt + 1)); continue
            raise RuntimeError(f'HTTP {e.code}: {e.read()[:300]}')
        except (urllib.error.URLError, TimeoutError):
            time.sleep(3 * (attempt + 1))
    raise RuntimeError('max retries')


def build(fc, mvs):
    """mvs: {movement: [[seg ids of leg 1], [leg 2], ...]} -> waypoints, legs"""
    seg = {f['properties']['id']: f['geometry']['coordinates'] for f in fc['features']}
    wps, legs = [], []
    for mk, groups in mvs.items():
        if not groups: continue
        if wps: legs.append(None)
        wps.append(seg[groups[0][0]][0])
        for g in groups:
            wps.append(seg[g[-1]][-1]); legs.append({'movement': mk, 'segments': g})
    return wps, legs


def calibrate(gj, plan_p):
    fc = json.load(open(gj))
    L = {f['properties']['id']: f['properties']['length_m'] for f in fc['features']}
    mvs = {mk: [[s] for s in mv['segments']] for mk, mv in fc['movements'].items()}
    dropped = []
    for rnd in range(12):
        wps, legs = build(fc, mvs)
        d = query(wps, REF_SLOT)
        rl = d['routes'][0]['legs']
        assert len(rl) == len(legs)
        bad = {}
        for leg, r in zip(legs, rl):
            if leg is None: continue
            exp = sum(L[s] for s in leg['segments']); got = r['summary']['lengthInMeters']
            if abs(got - exp) > max(60, 0.3 * exp):
                bad.setdefault(leg['movement'], []).append((leg['segments'], exp, got))
        print(f'round {rnd}: {len(wps)} waypoints, {sum(len(v) for v in bad.values())} bad legs', flush=True)
        if not bad: break
        for mk, items in bad.items():
            groups = mvs[mk]; segs, exp, got = items[0]
            i = groups.index(segs)
            if i == 0:                      # start waypoint snaps wrong: drop first leg
                dropped.append((mk, segs, exp, got)); groups.pop(0)
            elif i == len(groups) - 1:      # end waypoint snaps wrong: drop last leg
                dropped.append((mk, segs, exp, got)); groups.pop()
            else:                           # interior: merge with next leg (removes its end waypoint)
                groups[i] = groups[i] + groups.pop(i + 1)
        time.sleep(0.3)
    else:
        raise SystemExit('calibration did not converge')
    covered = {s for g in mvs.values() for grp in g for s in grp}
    plan = {'case': fc['case'], 'ref_slot': REF_SLOT, 'waypoints': wps, 'legs': legs,
            'dropped_legs': [{'movement': m, 'segments': s, 'osm_len': e, 'tomtom_len': g} for m, s, e, g in dropped],
            'uncovered_segments': sorted(set(L) - covered)}
    json.dump(plan, open(plan_p, 'w'), indent=1)
    print(f'{len(legs) - legs.count(None)} legs; dropped {len(dropped)}; uncovered segments: {plan["uncovered_segments"]}')


def collect(plan_p, out, start, n_slots, step):
    plan = json.load(open(plan_p)); wps, legs = plan['waypoints'], plan['legs']
    done = set()
    if os.path.exists(out):
        done = {r['slot_local'] for r in csv.DictReader(open(out))}
    new = not os.path.exists(out)
    f = open(out, 'a', newline=''); w = csv.writer(f)
    if new:
        w.writerow(['slot_local', 'movement', 'segments', 'leg_len_m', 'notraffic_s', 'historic_s',
                    'live_s', 'departure', 'queried_at_utc'])
    t0 = dt.datetime.fromisoformat(start)
    for i in range(n_slots):
        slot = (t0 + dt.timedelta(minutes=step * i)).strftime('%Y-%m-%dT%H:%M:%S')
        if slot in done: continue
        d = query(wps, slot)
        rl = d['routes'][0]['legs']
        assert len(rl) == len(legs), (len(rl), len(legs))
        now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        for leg, r in zip(legs, rl):
            if leg is None: continue
            s = r['summary']
            w.writerow([slot, leg['movement'], '+'.join(leg['segments']), s['lengthInMeters'],
                        s.get('noTrafficTravelTimeInSeconds'), s.get('historicTrafficTravelTimeInSeconds'),
                        s.get('liveTrafficIncidentsTravelTimeInSeconds'), s['departureTime'], now])
        f.flush(); print(slot, 'ok', flush=True)
        time.sleep(0.2)


if __name__ == '__main__':
    if sys.argv[1] == 'calibrate':
        calibrate(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'collect':
        collect(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]),
                int(sys.argv[6]) if len(sys.argv) > 6 else 15)
