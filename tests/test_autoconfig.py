"""Pruebas de gemelo/autoconfig.py (E2). Correr desde la raíz del repo:
    python -m unittest tests.test_autoconfig        (o pytest tests/test_autoconfig.py)
"""
import json, os, time, unittest

from gemelo import autoconfig, dia, espera_semaforo as es, scenario as scn
from gemelo.report import displacement_test

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RED = os.path.join(RAIZ, "tests", "datos", "red_ejemplo.json")
CAT = os.path.join(RAIZ, "tests", "datos", "catalogo_ejemplo.yaml")


def _red():
    with open(RED, encoding="utf-8") as fh:
        return json.load(fh)


class TestAutoconfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t0 = time.time()
        cls.out = autoconfig.generar(_red(), autoconfig.cargar_catalogo(CAT))
        cls.cfg = cls.out["cfg"]

    def test_contrato(self):
        self.assertEqual(set(self.out), {"cfg", "spec_dia", "supuestos"})
        cfg, red = self.cfg, _red()
        self.assertEqual(set(cfg["enlaces"]), {e["id"] for e in red["enlaces"]})
        for e in red["enlaces"]:            # enlaces del contrato 1 tal cual
            c = cfg["enlaces"][e["id"]]
            self.assertEqual((c["largo_m"], c["pistas"], c["vel_kmh"]), (e["largo_m"], e["pistas"], e["vel_kmh"]))
            self.assertEqual(c["aledana"], not e["principal"])
        self.assertEqual(cfg["geo"]["rot_deg"], 0)
        self.assertEqual(set(cfg["geo"]["trazados"]), set(cfg["enlaces"]))
        self.assertIn("actual", cfg["escenarios"])
        self.assertIn("propuesta", cfg["escenarios"])
        self.assertIn("propuesta_escolar", cfg["escenarios"])      # la red de ejemplo tiene colegio a menos de 300 m
        self.assertIn("O_ESC", cfg["origenes"])
        self.assertEqual(set(cfg["medidas"]), {"semaforo_adaptativo", "bahia_escolar"})
        self.assertTrue(all("condicion" not in m for m in cfg["medidas"].values()))
        self.assertEqual(set(self.out["spec_dia"]["factores_horarios"]), set(cfg["origenes"]))
        self.assertTrue(self.out["supuestos"])

    def test_giros_sin_vuelta_en_u(self):
        T1 = self.cfg["nodos"]["T1"]
        for i, g in T1["giros"].items():
            self.assertAlmostEqual(sum(g.values()), 1.0, places=3)
            brazo = i.split("_")[0]
            self.assertFalse(any(s.split("_")[0] == brazo for s in g))
            self.assertAlmostEqual(max(g.values()), 0.70, places=3)    # recto (cruce de 4 brazos)
        self.assertAlmostEqual(sum(f["split"] for f in T1["semaforo"]["fases"]), 1.0, places=6)

    def test_tope_capacidad(self):
        cap = self.cfg["parametros"]["cap_pista_vehh"]
        for o in self.cfg["origenes"].values():
            if o.get("forma") is None:
                self.assertLessEqual(o["punta_vehh"], 0.9 * cap * self.cfg["enlaces"][o["enlace"]]["pistas"])

    def test_corre_escenarios_dia_y_prueba(self):
        cfg = self.cfg
        runs = {n: scn.run(cfg, n) for n in cfg["escenarios"]}
        for n, r in runs.items():
            s = r["summary"]
            self.assertGreater(s["generados"], 0)
            self.assertGreaterEqual(s["demora_total_vehh"], -1e-6)
            if n != "actual":
                self.assertTrue(displacement_test(cfg, runs["actual"], r))
        spec = self.out["spec_dia"]
        c24 = dia.expandir(cfg, spec)
        r24 = dia.correr(c24, spec, "actual")
        self.assertEqual(c24["demanda"]["hora_inicio"], 0.0)
        self.assertGreater(r24["summary"]["completados_total"], runs["actual"]["summary"]["completados_total"])
        self.assertLess(time.time() - self.t0, 30)

    def test_espera_semaforica(self):
        cfg = self.cfg
        r0 = scn.run(cfg, "actual")
        runs = es.agregar(cfg, {n: es.correr(cfg, n) for n in ("actual", "propuesta")})
        a = runs["actual"]["summary"]
        self.assertAlmostEqual(a["demora_ctm_vehh"], r0["summary"]["demora_total_vehh"], places=6)   # mismo modelo
        self.assertAlmostEqual(a["demora_total_vehh"], a["demora_total_con_espera_vehh"], places=6)
        self.assertGreater(a["espera_semaforo_vehh"], 1.0)        # bajo capacidad igual se espera en rojo
        self.assertAlmostEqual(a["demora_total_con_espera_vehh"], a["demora_ctm_vehh"] + a["espera_semaforo_vehh"], places=6)
        self.assertAlmostEqual(sum(e["demora_vehh"] for e in runs["actual"]["elementos"]), a["demora_total_con_espera_vehh"], places=6)
        self.assertTrue(displacement_test(cfg, runs["actual"], runs["propuesta"]))
        spec = self.out["spec_dia"]
        c24 = dia.expandir(cfg, spec)
        r24 = es.agregar(c24, {"actual": es.correr_dia(c24, spec, "actual")})["actual"]
        el, _ = es.elementos_periodo(r24, 0, 24)
        self.assertAlmostEqual(sum(e["demora_vehh"] for e in el), r24["summary"]["demora_total_vehh"], delta=1.0)
        df = es.resumen(c24, spec, {"actual": r24})
        self.assertAlmostEqual(df.demora_total_vehh.sum(), r24["summary"]["demora_total_vehh"], delta=2.0)
        self.assertEqual(dia.elementos_periodo.__module__, "gemelo.dia")      # resumen restaura dia

    def test_3_brazos(self):
        red = _red()
        brazo = next(e["brazo"] for e in red["enlaces"] if not e["principal"])
        eliminados = {e["id"] for e in red["enlaces"] if e["brazo"] == brazo}
        red["enlaces"] = [e for e in red["enlaces"] if e["brazo"] != brazo]
        red["nodos"][0]["entra"] = [x for x in red["nodos"][0]["entra"] if x not in eliminados]
        red["nodos"][0]["sale"] = [x for x in red["nodos"][0]["sale"] if x not in eliminados]
        cfg = autoconfig.generar(red, autoconfig.cargar_catalogo(CAT))["cfg"]
        for g in cfg["nodos"]["T1"]["giros"].values():
            self.assertAlmostEqual(sum(g.values()), 1.0, places=3)
        scn.run(cfg, "propuesta")

    def test_no_soportado(self):
        red = _red()
        red["tipo_nudo"] = "no_soportado"
        with self.assertRaises(ValueError):
            autoconfig.generar(red, autoconfig.cargar_catalogo(CAT))

    def test_kennedy_calibrado_no_cambia(self):
        # autoconfig solo lee los YAML calibrados: Kennedy actual sigue en 432 veh-h (tabla de CLAUDE.md)
        cfg = scn.load_config(os.path.join(RAIZ, "configs", "kennedy_manquehue.yaml"))
        self.assertAlmostEqual(scn.run(cfg, "actual")["summary"]["demora_total_vehh"], 432.2, delta=0.5)


if __name__ == "__main__":
    unittest.main()
