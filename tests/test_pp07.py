"""Pruebas de P7: contraste, dataset determinista, utilidades de extracción, reglas de conciliación con lectura perfecta,
cola de revisión, módulo T-MEC (Python = JS con node, resultados hechos a mano, sin firma no hay certificación),
palabras prohibidas y correos privados."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from predespacho import tmec
from predespacho.conciliacion import cola_revision, conciliar, tolerancias
from predespacho.datos import TIPOS_ERROR, generar
from predespacho.extraccion import fecha_de, numero_de

ROOT = Path(__file__).resolve().parent.parent


def _lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


PARES = {"texto": ("#1a1712", "#f7f1e3"), "texto tarjeta": ("#1a1712", "#fffaf0"), "texto th": ("#1a1712", "#efe6d0"), "apagado": ("#574e40", "#f7f1e3"), "apagado tarjeta": ("#574e40", "#fffaf0"),
         "acento": ("#0f6b5c", "#fffaf0"), "peligro": ("#a32019", "#fffaf0"), "peligro en botón": ("#a32019", "#efe6d0"), "aviso": ("#7a4f00", "#fffaf0"), "enlace": ("#1f4f8a", "#f7f1e3"),
         "enlace tarjeta": ("#1f4f8a", "#fffaf0"), "héroe": ("#f3eee2", "#101b2d"), "héroe apagado": ("#c5cbd6", "#101b2d"), "héroe sello": ("#f2b33d", "#101b2d"),
         "manifiesto título": ("#f3eee2", "#0d1626"), "leyenda": ("#c5cbd6", "#101b2d"), "botón": ("#fffaf0", "#101b2d"), "botón héroe": ("#101b2d", "#f2b33d"), "botón aprobar": ("#fffaf0", "#0f6b5c"),
         "oscuro texto": ("#ede8dc", "#0c1119"), "oscuro tarjeta": ("#ede8dc", "#131a26"), "oscuro th": ("#ede8dc", "#1b2433"), "oscuro apagado": ("#c3c9d3", "#131a26"),
         "oscuro acento": ("#62d6bf", "#131a26"), "oscuro peligro": ("#ff9c8f", "#131a26"), "oscuro peligro botón": ("#ff9c8f", "#1b2433"), "oscuro aviso": ("#f2b33d", "#131a26"),
         "oscuro enlace": ("#9cc3ff", "#0c1119"), "oscuro enlace tarjeta": ("#9cc3ff", "#131a26"), "oscuro botón": ("#101b2d", "#f2b33d"), "oscuro aprobar": ("#131a26", "#62d6bf"),
         "oscuro héroe": ("#f3eee2", "#070b12")}
PROHIBIDAS = re.compile(r"\b(certificad[oa]s?|garantizad[oa]s?|certified|guaranteed)\b", re.I)
PRIVADOS = ("luisfeliz073", "lopezyjeremy321@gmail")


class Contraste(unittest.TestCase):
    def test_tokens(self):
        malos = {k: round(ratio(a, b), 2) for k, (a, b) in PARES.items() if ratio(a, b) < 4.5}
        self.assertFalse(malos, malos)


class Dataset(unittest.TestCase):
    def test_determinista_y_completo(self):
        a, ea = generar(30)
        b, eb = generar(30)
        self.assertEqual(a, b)
        self.assertEqual(ea, eb)
        j, e = generar()
        self.assertEqual(len(j), 150)
        self.assertEqual({x["tipo"] for x in e}, set(TIPOS_ERROR))
        self.assertTrue(all("(demo)" in x["docs"]["factura"]["exportador"] for x in j))

    def test_archivo_errores_coincide(self):
        f = json.loads((ROOT / "verificacion" / "errores_sembrados.json").read_text(encoding="utf-8"))
        _, e = generar()
        self.assertEqual([(x["juego"], x["tipo"], x["campo"]) for x in f["errores"]], [(x["juego"], x["tipo"], x["campo"]) for x in e])


class Utilidades(unittest.TestCase):
    def test_numeros(self):
        self.assertEqual(numero_de("5.400,00"), 5400.0)
        self.assertEqual(numero_de("5,400.00"), 5400.0)
        self.assertEqual(numero_de("1,200"), 1200.0)
        self.assertEqual(numero_de("1.200"), 1200.0)
        self.assertEqual(numero_de("12,5"), 12.5)
        self.assertIsNone(numero_de("abc"))

    def test_fechas(self):
        self.assertEqual(fecha_de("03/04/2026", "es"), "2026-04-03")
        self.assertEqual(fecha_de("03/04/2026", "en"), "2026-03-04")
        self.assertIsNone(fecha_de("31/02/2026", "es"))


def _perfecto(docs):
    """La verdad convertida al formato del extractor, con confianza 1 (lectura perfecta)."""
    out = {}
    for tipo, d in docs.items():
        campos = {k: {"v": v, "c": 1.0, "caja": None} for k, v in d.items() if k != "lineas"}
        lineas = [{("descripcion" if k == "producto" else k): {"v": v, "c": 1.0, "caja": None} for k, v in li.items()} for li in d["lineas"]] if "lineas" in d else []
        out[tipo] = {"tipo": tipo, "campos": campos, "lineas": lineas}
    return out


class Conciliacion(unittest.TestCase):
    def test_lectura_perfecta_detecta_todo_y_no_inventa(self):
        juegos, errores = generar()
        por = {}
        for e in errores:
            por.setdefault(e["juego"], set()).add(e["regla"])
        tol = tolerancias()
        for j in juegos:
            reglas = {x["regla"] for x in conciliar(_perfecto(j["docs"]), tol)}
            self.assertTrue(por.get(j["id"], set()) <= reglas, (j["id"], por.get(j["id"]), reglas))
            if j["id"] not in por:
                self.assertEqual(reglas, set(), j["id"])

    def test_cola_incluye_toda_baja_confianza(self):
        filas = [{"doc": "bl", "ruta": "bultos", "valor": 3, "conf": 0.2}, {"doc": "bl", "ruta": "numero", "valor": "X", "conf": 0.99},
                 {"doc": "factura", "ruta": "total", "valor": 10.0, "conf": 0.95}]
        exc = [{"regla": "R07", "campos": [["factura", "total"]]}]
        cola = cola_revision(filas, exc, 0.6)
        self.assertEqual({(c["doc"], c["ruta"]) for c in cola}, {("bl", "bultos"), ("factura", "total")})


class Tmec(unittest.TestCase):
    def setUp(self):
        self.d = tmec.cargar()

    def test_resultados_hechos_a_mano(self):
        esp = json.loads((ROOT / "datos" / "tmec" / "esperado.json").read_text(encoding="utf-8"))
        for p in self.d["productos"]:
            r = tmec.evaluar(p, self.d["reglas"])
            self.assertEqual(r["resultado"], esp[p["id"]]["resultado"], p["id"])
            for k in ("vcr_vt", "vcr_cn"):
                if k in esp[p["id"]]:
                    self.assertEqual(r[k], esp[p["id"]][k], (p["id"], k))

    def test_sin_firma_no_hay_certificacion(self):
        p = next(x for x in self.d["productos"] if x["id"] == "silla")
        r = tmec.evaluar(p, self.d["reglas"])
        for firma in (None, {}, {"nombre": "A", "cargo": "B", "acepto": False, "fecha": "2026-12-02"}, {"nombre": " ", "cargo": "B", "acepto": True, "fecha": "2026-12-02"},
                      {"nombre": "A", "cargo": "", "acepto": True, "fecha": "2026-12-02"}, {"nombre": "A", "cargo": "B", "acepto": True}):
            with self.assertRaises(tmec.SinFirma):
                tmec.borrador_certificacion(self.d, p, r, firma)
        c = tmec.borrador_certificacion(self.d, p, r, {"nombre": "A (demo)", "cargo": "B", "acepto": True, "fecha": "2026-12-02"})
        self.assertEqual(len([k for k in c if k[0].isdigit()]), 9)
        mesa = next(x for x in self.d["productos"] if x["id"] == "mesa")
        with self.assertRaises(tmec.SinFirma):
            tmec.borrador_certificacion(self.d, mesa, tmec.evaluar(mesa, self.d["reglas"]), {"nombre": "A", "cargo": "B", "acepto": True, "fecha": "2026-12-02"})

    def test_expediente_cinco_anios(self):
        self.assertEqual(tmec.conservar_hasta("2026-12-02"), "2031-12-02")
        self.assertEqual(tmec.conservar_hasta("2028-02-29"), "2033-02-28")

    def test_js_igual_que_python(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node no instalado")
        casos = []
        for p in self.d["productos"]:
            casos.append((p, p["materiales"]))
            for i in range(len(p["materiales"])):
                for origen in ("MX", "CN", ""):
                    m = [dict(x) for x in p["materiales"]]
                    m[i]["origen"] = origen
                    casos.append((p, m))
                m = [dict(x) for x in p["materiales"]]
                m[i]["hs"] = ""
                casos.append((p, m))
        firma = {"nombre": "A (demo)", "cargo": "B", "acepto": True, "fecha": "2026-12-02"}
        js = (f"const T=require({json.dumps(str(ROOT / 'web' / 'tmec.js'))});const R={json.dumps(self.d['reglas'])};const C={json.dumps([[p, m] for p, m in casos])};"
              f"const D={json.dumps({k: self.d[k] for k in ('fabricante', 'domicilio', 'importador')})};const P={json.dumps(self.d['pistas'])};"
              f"const out={{ev:C.map(([p,m])=>T.evaluar(p,R,m)),hasta:['2026-12-02','2028-02-29'].map(f=>T.conservarHasta(f)),"
              f"sug:T.sugerirHs('Herrajes y tornillería','x'.length?P:P),"
              f"cert:(()=>{{try{{return T.borrador(D,C[0][0],T.evaluar(C[0][0],R),{json.dumps(firma)})}}catch(e){{return e.message}}}})(),"
              f"sinFirma:(()=>{{try{{T.borrador(D,C[0][0],T.evaluar(C[0][0],R),{{nombre:'A',cargo:'B',acepto:false,fecha:'x'}});return 'generó'}}catch(e){{return e.message}}}})()}};"
              f"console.log(JSON.stringify(out))")
        out = json.loads(subprocess.run([node, "-"], input=js, capture_output=True, text=True, check=True, encoding="utf-8").stdout)
        self.assertEqual(out["ev"], [tmec.evaluar(p, self.d["reglas"], m) for p, m in casos])
        self.assertEqual(out["hasta"], ["2031-12-02", "2033-02-28"])
        self.assertEqual(out["sug"], tmec.sugerir_hs("Herrajes y tornillería", self.d["pistas"]))
        p0 = casos[0][0]
        self.assertEqual(out["cert"], tmec.borrador_certificacion(self.d, p0, tmec.evaluar(p0, self.d["reglas"]), firma))
        self.assertEqual(out["sinFirma"], "sin_firma")


class Textos(unittest.TestCase):
    def archivos(self):
        for base in ("web", "scripts", "predespacho", "config", "datos/tmec"):
            for p in (ROOT / base).rglob("*"):
                if p.suffix in (".md", ".csv", ".py", ".js", ".html", ".css", ".json") and "cola" not in p.parts:
                    yield p
        yield from (ROOT / x for x in ("README.md", "README.en.md", "AGENTS.md", "DECISIONES.md", "PENDIENTES.md") if (ROOT / x).exists())
        if (ROOT / "site").exists():
            yield from (ROOT / "site").rglob("*.html")

    def test_sin_palabras_prohibidas(self):
        malos = [(p.name, m.group(0)) for p in self.archivos() for m in PROHIBIDAS.finditer(p.read_text(encoding="utf-8"))]
        self.assertFalse(malos, malos)

    def test_sin_correos_privados(self):
        for p in self.archivos():
            t = p.read_text(encoding="utf-8").lower()
            for x in PRIVADOS:
                self.assertNotIn(x, t, p.name)


if __name__ == "__main__":
    unittest.main()
