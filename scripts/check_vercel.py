"""Chequeo previo al merge: la app como corre en Vercel sirve el visor en / y la API responde.
Uso (tras `cd visor && npm run build && cp -r dist ../public`): VERCEL=1 python scripts/check_vercel.py
"""
import glob, os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from fastapi.testclient import TestClient  # noqa: E402
from servidor.index import app  # noqa: E402

c = TestClient(app)
js = glob.glob("public/assets/index-*.js") or glob.glob("visor/dist/assets/index-*.js")
rutas = ["/", "/?nudo=explorar", "/api/salud"] + ([f"/assets/{os.path.basename(js[0])}"] if js else [])
fallas = []
for r in rutas:
    s = c.get(r).status_code
    print(f"{s}  {r}")
    if s != 200:
        fallas.append(r)
fcd = sorted(glob.glob("public/data/fcd_*.min.json"), key=os.path.getsize)
if fcd:
    r = c.get(f"/data/{os.path.basename(fcd[-1])}", headers={"Accept-Encoding": "gzip"})
    n = r.num_bytes_downloaded
    print(f"{r.status_code}  /data/{os.path.basename(fcd[-1])}  {r.headers.get('content-encoding')} {n/1e6:.1f} MB enviados")
    if r.status_code != 200 or n > 4_000_000:
        fallas.append("FCD sin gzip (Vercel corta respuestas > 4,5 MB)")
if not js:
    fallas.append("sin bundle del visor")
if "<div id=\"root\">" not in c.get("/").text:
    fallas.append("/ no es el visor")
sys.exit(f"Falla: {fallas}" if fallas else 0)
