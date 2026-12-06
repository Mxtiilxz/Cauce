"""Build unique directed segments covering all movements of an interchange.
usage: python3 -I scripts/build_segments.py <osm_json> <arms_json> <out_geojson> [max_len_m]
arms_json: {"center":[lat,lon], "names":{...}, "in":{k:[lat,lon]}, "out":{k:[lat,lon]}}
"""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm_graph as og

src, arms_p, out_p = sys.argv[1:4]
MAXL = float(sys.argv[4]) if len(sys.argv) > 4 else 300
d = json.load(open(src))
for w in d['elements']:
    if w['tags']['highway'].startswith('motorway'): w['tags'].setdefault('oneway', 'yes')
G, info = {}, {}
for w in d['elements']:
    t = w['tags']; info[w['id']] = t
    pts = [og.key(p) for p in w['geometry']]
    seqs = []
    if t.get('oneway') == '-1': seqs = [pts[::-1]]
    elif t.get('oneway') == 'yes' or t.get('junction') == 'roundabout': seqs = [pts]
    else: seqs = [pts, pts[::-1]]
    for s in seqs:
        for a, b in zip(s, s[1:]):
            G.setdefault(a, []).append((b, og.hav(a, b), w['id'])); G.setdefault(b, [])

A = json.load(open(arms_p))
moves, used = {}, {}
for o, pi in A['in'].items():
    for t, po in A['out'].items():
        if o == t or f'{o}->{t}' in A.get('exclude', []): continue
        r = og.shortest(G, tuple(pi), tuple(po))
        if not r: print('SIN RUTA', o, t); continue
        path, ways, L = r
        moves[f'{o}->{t}'] = {'nodes': path, 'len': L}
        for a, b, w in zip(path, path[1:], ways): used[(a, b)] = w

succ, pred = {}, {}
for a, b in used: succ.setdefault(a, []).append(b); pred.setdefault(b, []).append(a)
def brk(n): return len(succ.get(n, [])) != 1 or len(pred.get(n, [])) != 1
# walk maximal chains
segs, seen = [], set()
starts = [a for (a, b) in used if brk(a)]
for s in set(starts):
    for b in succ[s]:
        chain = [s, b]
        while not brk(chain[-1]): chain.append(succ[chain[-1]][0])
        for e in zip(chain, chain[1:]): seen.add(e)
        segs.append(chain)
# split long chains
final = []
for ch in segs:
    L = sum(og.hav(a, b) for a, b in zip(ch, ch[1:]))
    n = max(1, round(L / MAXL)); tgt = L / n
    cur, acc = [ch[0]], 0
    for a, b in zip(ch, ch[1:]):
        cur.append(b); acc += og.hav(a, b)
        if acc >= tgt and len(final) >= 0 and b != ch[-1] and n > 1:
            final.append(cur); cur, acc = [b], 0
    final.append(cur)

feats = []
edge2seg = {}
for i, ch in enumerate(final):
    sid = f"{A['case']}-s{i:03d}"
    ws = [used[e] for e in zip(ch, ch[1:])]
    w0 = max(set(ws), key=ws.count); t = info[w0]
    L = sum(og.hav(a, b) for a, b in zip(ch, ch[1:]))
    for e in zip(ch, ch[1:]): edge2seg[e] = sid
    feats.append({'type': 'Feature', 'properties': {
        'id': sid, 'highway': t['highway'], 'name': t.get('name', ''), 'destination': t.get('destination', ''),
        'lanes': t.get('lanes', ''), 'maxspeed': t.get('maxspeed', ''), 'length_m': round(L, 1), 'osm_way': w0},
        'geometry': {'type': 'LineString', 'coordinates': [[p[1], p[0]] for p in ch]}})
mv = {}
for k, m in moves.items():
    seq = []
    for e in zip(m['nodes'], m['nodes'][1:]):
        s = edge2seg[e]
        if not seq or seq[-1] != s: seq.append(s)
    mv[k] = {'label': f"{A['names'][k.split('->')[0]]} → {A['names'][k.split('->')[1]]}", 'length_m': round(m['len']), 'segments': seq}
json.dump({'type': 'FeatureCollection', 'case': A['case'], 'center': A['center'], 'movements': mv, 'features': feats},
          open(out_p, 'w'), ensure_ascii=False, indent=1)
import collections
print(len(feats), 'segmentos', dict(collections.Counter(f['properties']['highway'] for f in feats)))
print('largo total', round(sum(f['properties']['length_m'] for f in feats)), 'm')
for k, v in mv.items(): print(f"  {v['label']:<45} {v['length_m']:5d} m  {len(v['segments'])} tramos")
