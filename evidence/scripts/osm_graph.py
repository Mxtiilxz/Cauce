"""Directed graph from an Overpass 'out geom' dump (all ways oneway=yes)."""
import json, math, heapq

def hav(a, b):
    R = 6371000.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*R*math.asin(math.sqrt(h))

def key(p): return (round(p['lat'], 7), round(p['lon'], 7))

def load(path):
    d = json.load(open(path))
    G, info = {}, {}
    for w in d['elements']:
        pts = [key(p) for p in w['geometry']]
        if w['tags'].get('oneway') == '-1': pts.reverse()
        for a, b in zip(pts, pts[1:]):
            G.setdefault(a, []).append((b, hav(a, b), w['id']))
            G.setdefault(b, [])
        info[w['id']] = w['tags']
    return G, info, d

def shortest(G, src, dst):
    dist, prev, pq = {src: 0}, {}, [(0, src)]
    while pq:
        c, u = heapq.heappop(pq)
        if u == dst: break
        if c > dist[u]: continue
        for v, l, wid in G[u]:
            n = c + l
            if n < dist.get(v, 1e18):
                dist[v], prev[v] = n, (u, wid); heapq.heappush(pq, (n, v))
    if dst not in dist: return None
    path, ways, u = [dst], [], dst
    while u != src:
        u, wid = prev[u]; path.append(u); ways.append(wid)
    return path[::-1], ways[::-1], dist[dst]

def bearing(a, b):
    y = math.sin(math.radians(b[1]-a[1]))*math.cos(math.radians(b[0]))
    x = math.cos(math.radians(a[0]))*math.sin(math.radians(b[0])) - math.sin(math.radians(a[0]))*math.cos(math.radians(b[0]))*math.cos(math.radians(b[1]-a[1]))
    return (math.degrees(math.atan2(y, x)) + 360) % 360
