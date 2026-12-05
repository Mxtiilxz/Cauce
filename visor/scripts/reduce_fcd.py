"""Reduce FCD para web: conserva puntos cada >= DT s o con cambio de rumbo > ANG, coords a 5 decimales."""
import json, math, sys
src, dst = sys.argv[1], sys.argv[2]
DT = float(sys.argv[3]) if len(sys.argv) > 3 else 8
ANG = 12
d = json.load(open(src))
out = []
for v in d:
    P, T = v["path"], v["timestamps"]
    if len(P) < 2:
        continue
    kp, kt = [P[0]], [T[0]]
    head = None
    for i in range(1, len(P)):
        last = i == len(P) - 1
        dx, dy = P[i][0] - kp[-1][0], P[i][1] - kp[-1][1]
        h = math.degrees(math.atan2(dy, dx)) if (dx or dy) else head
        turn = head is not None and h is not None and abs((h - head + 180) % 360 - 180) > ANG
        if last or T[i] - kt[-1] >= DT or turn:
            kp.append(P[i]); kt.append(T[i]); head = h
        elif head is None:
            head = h
    out.append({"id": v["id"], "tipo": v.get("tipo", "auto"),
                "path": [[round(x, 5), round(y, 5)] for x, y in kp], "timestamps": kt})
json.dump(out, open(dst, "w"), separators=(",", ":"))
print(len(out), sum(len(v["path"]) for v in out))
