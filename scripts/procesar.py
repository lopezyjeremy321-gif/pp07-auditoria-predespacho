"""Corre el pipeline completo sobre los 150 juegos (limpios y escaneados): OCR -> extracción -> conciliación -> métricas
-> exportación, y prepara la cola de revisión de la página. Uso: python scripts/procesar.py
Salidas: verificacion/pipeline.json, verificacion/exportacion/*, web/cola/*.jpg y web/cola.json (datos de la demo)."""
import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from predespacho import ocr  # noqa: E402
from predespacho.conciliacion import cola_revision, conciliar, riesgo, tolerancias  # noqa: E402
from predespacho.datos import SEMILLA, TIPOS_ERROR  # noqa: E402
from predespacho.evaluacion import calibrar, campos_de, pct, resumen_campos  # noqa: E402
from predespacho.exportar import exportar  # noqa: E402
from predespacho.extraccion import extraer  # noqa: E402
from predespacho.render import elegir_manuscritos  # noqa: E402

GEN = ROOT / "datos" / "generados"
VARIANTES = {"limpio": False, "escaneado": True}
N_COLA = 12


def _ocr(arg):
    variante, nombre = arg
    cache = GEN / "ocr" / variante / f"{nombre}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    ruta = next((GEN / variante).glob(f"{nombre}.*"))
    t = time.perf_counter()
    r = ocr.leer(ruta, VARIANTES[variante])
    r["segundos"] = round(time.perf_counter() - t, 2)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(r), encoding="utf-8")
    return r


def _extraer(arg):
    v, j, palabras = arg
    ext, fj, tok, mok, mn = {}, [], [0, 0], 0, 0
    for tipo, doc in j["docs"].items():
        e = extraer(palabras[tipo])
        tok[0] += e["tipo"] == tipo
        tok[1] += 1
        ext[tipo] = e
        fs = campos_de(tipo, doc, e)
        for f in fs:
            f["doc"] = tipo
        if VARIANTES[v]:
            m = elegir_manuscritos(tipo, random.Random(f"{SEMILLA}-{j['id']}-{tipo}-True"))
            for f in fs:
                if f["ruta"] in m:
                    mok += f["ok"]
                    mn += 1
                    f["manuscrito"] = True
        fj += fs
    return v, j["id"], ext, fj, tok, mok, mn


def main():
    verdad = json.loads((ROOT / "datos" / "verdad.json").read_text(encoding="utf-8"))
    sembrados = json.loads((ROOT / "verificacion" / "errores_sembrados.json").read_text(encoding="utf-8"))["errores"]
    calib = set(verdad["calibracion"])
    tareas = [(v, f"{j['id']}-{t}") for v in VARIANTES for j in verdad["juegos"] for t in j["docs"]]
    with ProcessPoolExecutor(max_workers=10) as ex:
        ocrs = dict(zip(tareas, ex.map(_ocr, tareas, chunksize=4)))
    tol = tolerancias()
    # 1) extracción y comparación con la verdad
    filas = {v: {"calib": [], "eval": []} for v in VARIANTES}
    por_juego = {v: {} for v in VARIANTES}
    tipo_ok = {v: [0, 0] for v in VARIANTES}
    manus = {"ok": 0, "n": 0}
    with ProcessPoolExecutor(max_workers=10) as ex:
        hechos = list(ex.map(_extraer, [(v, j, {t: ocrs[(v, f"{j['id']}-{t}")]["palabras"] for t in j["docs"]}) for j in verdad["juegos"] for v in VARIANTES], chunksize=2))
    for v, jid, ext, fj, tok, mok, mn in hechos:
        tipo_ok[v][0] += tok[0]
        tipo_ok[v][1] += tok[1]
        manus["ok"] += mok
        manus["n"] += mn
        filas[v]["calib" if jid in calib else "eval"] += fj
        por_juego[v][jid] = {"ext": ext, "filas": fj}
    umbral = calibrar(filas["limpio"]["calib"] + filas["escaneado"]["calib"])
    tol["umbral_confianza"] = umbral
    # 2) conciliación y detección de errores sembrados
    sembr_por = {}
    for e in sembrados:
        sembr_por.setdefault(e["juego"], []).append(e)
    det = {}
    for v in VARIANTES:
        d = {"eval": {"total": 0, "detectados": 0, "por_tipo": {}}, "todos": {"total": 0, "detectados": 0}, "fp_juegos_limpios": 0, "juegos_sin_error": 0,
             "stp": 0, "juegos": 0, "excepciones_sin_error_sembrado": 0,
             "excepciones_sin_error_sembrado_con_lectura_dudosa": 0}
        for jid, x in por_juego[v].items():
            exc = conciliar(x["ext"], tol)
            baja = [f for f in x["filas"] if f["conf"] < umbral]
            x["exc"], x["riesgo"], x["baja"] = exc, riesgo(exc, len(baja)), len(baja)
            reglas = {e["regla"] for e in exc}
            es_eval = jid not in calib
            for s in sembr_por.get(jid, []):
                ok = s["regla"] in reglas
                s.setdefault("detectado", {})[v] = ok
                d["todos"]["total"] += 1
                d["todos"]["detectados"] += ok
                if es_eval:
                    d["eval"]["total"] += 1
                    d["eval"]["detectados"] += ok
                    pt = d["eval"]["por_tipo"].setdefault(s["tipo"], [0, 0])
                    pt[0] += ok
                    pt[1] += 1
            if es_eval:
                d["juegos"] += 1
                esperadas = {s["regla"] for s in sembr_por.get(jid, [])}
                extra = [e for e in exc if e["regla"] not in esperadas]
                d["excepciones_sin_error_sembrado"] += len(extra)
                d["excepciones_sin_error_sembrado_con_lectura_dudosa"] += sum(e["lectura_dudosa"] for e in extra)
                if jid not in sembr_por:
                    d["juegos_sin_error"] += 1
                    d["fp_juegos_limpios"] += bool(exc)
                d["stp"] += not exc and not baja
        d["eval"]["pct"] = pct(d["eval"]["detectados"], d["eval"]["total"])
        d["todos"]["pct"] = pct(d["todos"]["detectados"], d["todos"]["total"])
        d["eval"]["por_tipo"] = {k: {"detectados": a, "total": n, "pct": pct(a, n)} for k, (a, n) in sorted(d["eval"]["por_tipo"].items())}
        d["stp_pct"] = pct(d["stp"], d["juegos"])
        d["fp_juegos_limpios_pct"] = pct(d["fp_juegos_limpios"], d["juegos_sin_error"])
        det[v] = d
    # 3) revisión: todos los campos con baja confianza entran en la cola (se comprueba, no se supone)
    enviados = en_cola = 0
    for v in VARIANTES:
        for x in por_juego[v].values():
            cola = {(c["doc"], c["ruta"]) for c in cola_revision(x["filas"], x["exc"], umbral)}
            for f in x["filas"]:
                if f["conf"] < umbral:
                    enviados += 1
                    en_cola += (f["doc"], f["ruta"]) in cola
    seg = [o.get("segundos", 0) for o in ocrs.values() if o.get("segundos")]
    res = {
        "fecha": time.strftime("%Y-%m-%d"), "ocr": ocr.version(), "llm": "ninguno: extracción por etiquetas + reglas (sin LLM)",
        "juegos": len(verdad["juegos"]), "documentos_por_variante": sum(len(j["docs"]) for j in verdad["juegos"]),
        "particion": {"calibracion": f"S001-S{len(calib):03d}", "evaluacion": f"S{len(calib) + 1:03d}-S{len(verdad['juegos']):03d}"},
        "umbral_confianza_calibrado": umbral, "regla_calibracion": "umbral más bajo con <=0,5 % de error en campos auto-aceptados (solo juegos de calibración)",
        "tipo_documento_detectado_pct": {v: pct(*tipo_ok[v]) for v in VARIANTES},
        "extraccion_eval": {v: resumen_campos(filas[v]["eval"], umbral) for v in VARIANTES},
        "manuscritos_simulados": {"campos": manus["n"], "precision": pct(manus["ok"], manus["n"])},
        "deteccion": det,
        "revision": {"campos_baja_confianza": enviados, "en_cola": en_cola, "pct_enviados_a_revision": pct(en_cola, enviados) if enviados else 100.0},
        "tiempos": {"ocr_segundos_por_documento_medio": round(sum(seg) / len(seg), 2) if seg else None, "ocr_cpu_segundos_total": round(sum(seg), 1), "nota": "OCR en paralelo con 10 procesos (CPU de 12 hilos); el OCR se guarda en caché y no se repite"},
    }
    man = []
    for jid, x in por_juego["escaneado"].items():
        ss = sembr_por.get(jid, [])
        if jid in calib:
            e = "calibracion"
        elif ss:
            e = "error_detectado" if all(s["detectado"]["escaneado"] for s in ss) else "error_no_detectado"
        else:
            e = "sin_intervencion" if not x["exc"] and not x["baja"] else "a_revision"
        man.append({"id": jid, "estado": e})
    res["manifiesto_escaneado"] = man
    (ROOT / "verificacion" / "pipeline.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "verificacion" / "errores_sembrados.json").write_text(json.dumps({**json.loads((ROOT / "verificacion" / "errores_sembrados.json").read_text(encoding="utf-8")), "errores": sembrados},
                                                                             ensure_ascii=False, indent=1), encoding="utf-8")
    exportar({jid: x for jid, x in por_juego["escaneado"].items() if jid not in calib}, ROOT / "verificacion" / "exportacion", umbral)
    _cola(por_juego["escaneado"], calib, sembr_por, umbral)
    print(json.dumps({k: res[k] for k in ("umbral_confianza_calibrado", "tipo_documento_detectado_pct", "manuscritos_simulados", "revision", "tiempos")}, ensure_ascii=False))
    for v in VARIANTES:
        e = res["extraccion_eval"][v]
        print(v, {k: e[k] for k in ("precision", "baja_confianza_pct", "errores_silenciosos", "precision_campos_auto_aceptados")}, "deteccion", det[v]["eval"]["pct"], det[v]["eval"]["por_tipo"],
              "fp limpios", det[v]["fp_juegos_limpios"], "/", det[v]["juegos_sin_error"], "stp", det[v]["stp_pct"])


def _cola(juegos: dict, calib: set, sembr_por: dict, umbral: float) -> None:
    """Cola de revisión de la página: los N juegos de evaluación (escaneados) con más riesgo, con imagen y cajas."""
    from PIL import Image
    salida = ROOT / "web" / "cola"
    salida.mkdir(parents=True, exist_ok=True)
    for f in salida.glob("*.jpg"):
        f.unlink()
    eleg = sorted((j for j in juegos if j not in calib), key=lambda j: (-juegos[j]["riesgo"], j))[:N_COLA - 2]
    eleg += sorted((j for j in juegos if j not in calib and not juegos[j]["exc"]), key=lambda j: (juegos[j]["baja"], j))[:2]
    ANCHO = 900
    items = []
    for jid in eleg:
        x = juegos[jid]
        docs = {}
        for tipo in x["ext"]:
            img, _ = ocr.preparar(Image.open(next((GEN / "escaneado").glob(f"{jid}-{tipo}.*"))), True)
            k = ANCHO / img.width
            img.resize((ANCHO, round(img.height * k))).save(salida / f"{jid}-{tipo}.jpg", quality=62)
            campos = [{"ruta": f["ruta"], "campo": f["campo"], "valor": f["valor"], "conf": f["conf"], "manuscrito": f.get("manuscrito", False),
                       "caja": [round(c * k) for c in f["caja"]] if f["caja"] else None} for f in x["filas"] if f["doc"] == tipo]
            docs[tipo] = {"img": f"/cola/{jid}-{tipo}.jpg", "alto": round(img.height * k), "campos": campos}
        revisar = [{**r, "caja": None} for r in cola_revision(x["filas"], x["exc"], umbral)]
        items.append({"id": jid, "riesgo": x["riesgo"], "baja": x["baja"], "excepciones": x["exc"], "docs": docs, "revisar": revisar,
                      "sembrados": [{"tipo": s["tipo"], "doc": s["doc"], "campo": s["campo"]} for s in sembr_por.get(jid, [])]})
    items.sort(key=lambda i: -i["riesgo"])
    (ROOT / "web" / "cola.json").write_text(json.dumps({"umbral": umbral, "items": items}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
