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
if not js:
    fallas.append("sin bundle del visor")
if "<div id=\"root\">" not in c.get("/").text:
    fallas.append("/ no es el visor")
sys.exit(f"Falla: {fallas}" if fallas else 0)
