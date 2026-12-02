"""Verificación de P7: axe (WCAG 2.2 AA + buenas prácticas) en las 6 páginas EN/ES, claro y oscuro; móvil 390 px sin scroll
horizontal; la pantalla de revisión USADA (aprobar, corregir, escalar, registro y exportación) y el módulo T-MEC USADO
(5 productos, cambio de origen, firma que falta y firma completa, expediente). Junta todo con las métricas del pipeline en
verificacion/resultados.json. Puerto 4600 (rango de este agente: 4600-4609)."""
import functools
import json
import re
import subprocess
import sys
import threading
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
PAGINAS = ("/pre-clearance-audit/", "/es/auditoria-predespacho/", "/review/", "/es/revision/", "/usmca-origin/", "/es/origen-tmec/")
PUERTO = 4600


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def guess_type(self, path):
        return "text/javascript" if str(path).endswith(".js") else super().guess_type(path)


def main():
    s = ThreadingHTTPServer(("127.0.0.1", PUERTO), functools.partial(Q, directory=str(ROOT / "site")))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PUERTO}"
    out = {"axe": {}}
    axe = Axe()
    shots = ROOT / "docs" / "capturas"
    shots.mkdir(parents=True, exist_ok=True)
    errores = []
    esperado = json.loads((ROOT / "datos" / "tmec" / "esperado.json").read_text(encoding="utf-8"))
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(color_scheme=scheme, viewport={"width": 1366, "height": 900})
            pg = ctx.new_page()
            for path in PAGINAS:
                pg.goto(base + path)
                pg.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
                v = axe.run(pg, options={"runOnly": {"type": "tag", "values": TAGS}}).response["violations"]
                out["axe"][f"{path} {scheme}"] = [{"id": x["id"], "n": len(x["nodes"]), "target": x["nodes"][0]["target"]} for x in v]
            nombre = "oscuro" if scheme == "dark" else "claro"
            pg.goto(base + PAGINAS[1])
            pg.screenshot(path=str(shots / f"pagina-{nombre}.png"), full_page=(scheme == "light"))
            if scheme == "light":
                pg.screenshot(path=str(ROOT / "web" / "og.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            ctx.close()
        # Pantalla de revisión usada de verdad
        ctx = b.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
        pg.goto(base + "/es/revision/")
        cola = pg.locator("#r-cola li").count()
        items = pg.locator("#r-items .item").count()
        pg.fill("#r-revisor", "Revisora demo")
        pg.locator("#r-items .item-cab").first.click()
        caja_activa = pg.locator("#r-svg rect.activa").count()
        pg.click("#r-aprobar-0")
        pg.fill("#r-valor-1", "VALOR-CORREGIDO")
        pg.click("#r-corregir-1")
        pg.click("#r-escalar-2")
        registro = pg.evaluate("JSON.parse(localStorage.getItem('pp07-registro') || '[]')")
        decisiones = pg.inner_text("#m-decisiones")
        with pg.expect_download() as d:
            pg.click("#r-exp-csv")
        csv_txt = Path(d.value.path()).read_text(encoding="utf-8")
        with pg.expect_download() as d:
            pg.click("#r-exp-agente")
        agente_txt = Path(d.value.path()).read_text(encoding="utf-8")
        pg.reload()
        persiste = pg.inner_text("#m-decisiones")
        pg.locator("#r-items .item-cab").nth(3).click()
        pg.evaluate("window.scrollTo(0, 0)")
        pg.screenshot(path=str(shots / "revision.png"))
        rev = {"juegos_en_cola": cola, "campos_a_revisar_primer_juego": items, "campo_resaltado": caja_activa, "registro": registro, "decisiones_mostradas": decisiones,
               "persiste_tras_recargar": persiste, "csv_lineas": len(csv_txt.strip().splitlines()), "agente_corregido": "VALOR-CORREGIDO|CORREGIR" in agente_txt}
        # Módulo T-MEC usado de verdad
        pg.goto(base + "/es/origen-tmec/")
        productos = {}
        for pid in esperado:
            if pid.startswith("_"):
                continue
            pg.select_option("#t-producto", pid)
            productos[pid] = pg.get_attribute("#t-resultado", "class").split("res-")[-1]
        pg.select_option("#t-producto", "escritorio")
        antes = pg.get_attribute("#t-resultado", "class").split("res-")[-1]
        pg.select_option("#t-origen-1", "MX")
        despues = pg.get_attribute("#t-resultado", "class").split("res-")[-1]
        pg.check("#t-acepto")
        pg.click("#t-firmar")
        sin_firma = {"error": pg.inner_text("#t-error"), "elementos": pg.locator("#t-certificacion div").count()}
        pg.fill("#t-nombre", "Ana Demo (demo)")
        pg.fill("#t-cargo", "Gerente de exportaciones (demo)")
        pg.click("#t-firmar")
        con_firma = {"elementos": pg.locator("#t-certificacion div").count(), "error": pg.inner_text("#t-error")}
        exp = pg.evaluate("JSON.parse(localStorage.getItem('pp07-expediente') || '[]')")
        pg.screenshot(path=str(shots / "tmec.png"), full_page=True)
        ctx.close()
        m = b.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark")
        pg = m.new_page()
        for path in PAGINAS:
            pg.goto(base + path)
            out[f"movil_sin_scroll_horizontal {path}"] = pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
        pg.goto(base + PAGINAS[1])
        pg.screenshot(path=str(shots / "movil-oscuro.png"))
        pg.goto(base + "/es/revision/")
        pg.screenshot(path=str(shots / "movil-revision.png"))
        b.close()
    s.shutdown()
    out["axe_total"] = sum(sum(x["n"] for x in v) for v in out["axe"].values())
    pruebas = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"], cwd=ROOT, capture_output=True, text=True)
    nt = re.search(r"Ran (\d+) tests", pruebas.stderr)
    pip = json.loads((ROOT / "verificacion" / "pipeline.json").read_text(encoding="utf-8"))
    L, S = pip["extraccion_eval"]["limpio"], pip["extraccion_eval"]["escaneado"]
    dl, de = pip["deteccion"]["limpio"], pip["deteccion"]["escaneado"]
    hoy = date.today()
    res = {
        "fecha": hoy.isoformat(), "ocr": pip["ocr"], "llm": pip["llm"], "umbral_confianza_calibrado": pip["umbral_confianza_calibrado"], "particion": pip["particion"],
        "precision_por_campo": {"limpios": L["precision"], "escaneados": S["precision"], "detalle": "verificacion/pipeline.json -> extraccion_eval.*.por_campo"},
        "errores_sembrados_detectados_pct": {"limpios": dl["eval"]["pct"], "escaneados": de["eval"]["pct"], "total_eval": de["eval"]["total"]},
        "campos_baja_confianza_a_revision": pip["revision"],
        "errores_silenciosos": {"limpios": L["errores_silenciosos"], "escaneados": S["errores_silenciosos"]},
        "juegos_sin_intervencion_pct": {"limpios": dl["stp_pct"], "escaneados": de["stp_pct"]},
        "falsas_alarmas_escaneados": {"juegos_sin_error_con_excepcion": de["fp_juegos_limpios"], "de": de["juegos_sin_error"]},
        "manuscritos_simulados_precision": pip["manuscritos_simulados"]["precision"],
        "revision_usada": rev, "tmec": {"productos": productos, "esperado": {k: v["resultado"] for k, v in esperado.items() if not k.startswith("_")},
                                        "escritorio_cambio_origen": [antes, despues], "sin_firma": sin_firma, "con_firma": con_firma, "expediente": exp},
        "axe_violaciones_total": out["axe_total"], "paginas_x_modos": len(out["axe"]), "errores_js": errores,
        "movil_sin_scroll_horizontal": all(v for k, v in out.items() if k.startswith("movil_")),
        "pruebas": {"ejecutadas": int(nt.group(1)) if nt else 0, "ok": pruebas.returncode == 0, "saltadas": pruebas.stderr.count("skipped")},
    }
    hasta = date(hoy.year + 5, hoy.month, min(hoy.day, 28) if hoy.month == 2 else hoy.day).isoformat()
    res["criterios"] = {
        "precision_limpios_ge_97": L["precision"] >= 97, "precision_escaneados_ge_90": S["precision"] >= 90,
        "deteccion_errores_sembrados_ge_95": dl["eval"]["pct"] >= 95 and de["eval"]["pct"] >= 95,
        "baja_confianza_100_a_revision": pip["revision"]["pct_enviados_a_revision"] == 100.0,
        "tmec_5_productos_como_a_mano": all(productos.get(k) == v["resultado"] for k, v in esperado.items() if not k.startswith("_")),
        "tmec_sin_firma_no_genera": sin_firma["elementos"] == 0 and bool(sin_firma["error"]),
        "tmec_con_firma_genera_9_elementos": con_firma["elementos"] == 10,
        "tmec_expediente_5_anios": len(exp) == 2 and all(e["conservar_hasta"] == hasta for e in exp),
        "revision_registra_quien_cuando_valor_anterior": len(registro) == 3 and all(r["revisor"] == "Revisora demo" and r["cuando"] and "valor_anterior" in r for r in registro)
                                                          and [r["accion"] for r in registro] == ["aprobar", "corregir", "escalar"] and rev["persiste_tras_recargar"] == "3",
        "exportacion_csv_y_agente": rev["csv_lineas"] == 4 and rev["agente_corregido"],
        "axe_0": out["axe_total"] == 0, "movil_ok": res["movil_sin_scroll_horizontal"], "sin_errores_js": not errores, "pruebas_ok": res["pruebas"]["ok"],
    }
    res["criterios_explicacion"] = {"tmec_con_firma_genera_9_elementos": "10 filas = estado del borrador + los 9 elementos mínimos del Anexo 5-A"}
    (ROOT / "verificacion" / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "verificacion" / "sitio.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res["criterios"], indent=1))
    print("axe:", {k: v for k, v in out["axe"].items() if v})
    print("errores js:", errores)


if __name__ == "__main__":
    main()
