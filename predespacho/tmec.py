"""Módulo T-MEC (origen-tmec): carga de BOM, clasificación ASISTIDA, motor de reglas de origen SIMPLIFICADO y configurable
(cambio de clasificación arancelaria y valor de contenido regional por valor de transacción y costo neto), resultado
explicado, borrador de certificación con los 9 elementos mínimos que SOLO se genera tras firma humana, y expediente de 5 años.

No es asesoría aduanal ni dictamen: reglas de ejemplo cargadas desde config/reglas_origen_demo.json. La misma lógica está en
web/tmec.js y un test compara las dos."""
from __future__ import annotations

import csv
import json
import math
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGLAS = ROOT / "config" / "reglas_origen_demo.json"
PISTAS = ROOT / "config" / "clasificacion_asistida.json"
PRODUCTOS = ROOT / "datos" / "tmec" / "productos.json"


def cargar_bom(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8", newline="") as fh:
        return [{"es": r["insumo_es"], "en": r["insumo_en"], "hs": (r["hs"] or "").strip(), "origen": (r["origen"] or "").strip().upper(),
                 "costo": float(r["costo_usd"])} for r in csv.DictReader(fh)]


def cargar() -> dict:
    datos = json.loads(PRODUCTOS.read_text(encoding="utf-8"))
    for p in datos["productos"]:
        p["materiales"] = cargar_bom(PRODUCTOS.parent / p["bom"])
    datos["reglas"] = json.loads(REGLAS.read_text(encoding="utf-8"))
    datos["pistas"] = json.loads(PISTAS.read_text(encoding="utf-8"))["pistas"]
    return datos


def _sin_acentos(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def sugerir_hs(texto: str, pistas: list[dict]) -> list[dict]:
    """Sugerencias por palabras clave. Siempre requieren confirmación humana."""
    palabras = set(_sin_acentos(texto).replace(",", " ").replace("(", " ").replace(")", " ").split())
    return [{"hs": p["hs"], "es": p["es"], "en": p["en"], "confirmar": True} for p in pistas if palabras & {_sin_acentos(x) for x in p["palabras"]}]


def _r1(x: float) -> float:
    """Redondeo a 1 decimal igual que Math.round en JS (medio hacia arriba)."""
    return math.floor(x * 10 + 0.5) / 10


def _mismo(nivel: str, a: str, b: str) -> bool:
    n = 2 if nivel == "capitulo" else 4 if nivel == "partida" else 6
    return a.replace(".", "")[:n] == b.replace(".", "")[:n]


def evaluar(producto: dict, reglas: dict, materiales: list[dict] | None = None) -> dict:
    """Devuelve resultado (califica / no_califica / falta_informacion), VCR por los dos métodos y qué insumos lo impiden."""
    mats = producto["materiales"] if materiales is None else materiales
    regla = reglas["reglas"].get(producto["hs"])
    if not regla:
        return {"resultado": "falta_informacion", "motivo": "sin_regla", "regla": None, "vmn": None, "vcr_vt": None, "vcr_cn": None, "ctc": None, "vcr": None,
                "bloquean": [], "faltan": [], "indeterminados": []}
    tmec = set(reglas["paises_tmec"])
    no_orig = [i for i, m in enumerate(mats) if m["origen"] not in tmec]
    indeterminados = [i for i in no_orig if not mats[i]["origen"]]
    vmn = math.floor(sum(mats[i]["costo"] for i in no_orig) * 100 + 0.5) / 100
    ctc = vcr = None
    bloquean, faltan = [], []
    if "CTC" in regla["tipo"]:
        faltan = [i for i in no_orig if not mats[i]["hs"]]
        bloquean = [i for i in no_orig if mats[i]["hs"] and _mismo(regla["nivel"], mats[i]["hs"], producto["hs"])]
        ctc = False if bloquean else (None if faltan else True)
    vt = cn = None
    if "VCR" in regla["tipo"]:
        vt = _r1((producto["vt"] - vmn) / producto["vt"] * 100) if producto.get("vt") else None
        cn = _r1((producto["cn"] - vmn) / producto["cn"] * 100) if producto.get("cn") else None
        oks = [x for x in ((vt, regla.get("vt")), (cn, regla.get("cn"))) if x[0] is not None and x[1] is not None]
        vcr = None if not oks else any(v >= u for v, u in oks)
    t = regla["tipo"]
    if t == "CTC":
        ok = ctc
    elif t == "VCR":
        ok = vcr
    elif t == "CTC+VCR":
        ok = False if False in (ctc, vcr) else (None if None in (ctc, vcr) else True)
    else:   # "CTC|VCR"
        ok = True if True in (ctc, vcr) else (None if None in (ctc, vcr) else False)
    if ok:
        bloquean = []
    return {"resultado": "califica" if ok else "falta_informacion" if ok is None else "no_califica", "regla": t, "vmn": vmn, "vcr_vt": vt, "vcr_cn": cn,
            "ctc": ctc, "vcr": vcr, "bloquean": bloquean, "faltan": faltan, "indeterminados": indeterminados}


def explicar(producto: dict, r: dict, idioma: str) -> str:
    mats = producto["materiales"]
    nom = lambda i: mats[i][idioma]
    if idioma == "es":
        txt = {"califica": "Califica según la regla de ejemplo.", "no_califica": "No califica según la regla de ejemplo.", "falta_informacion": "Falta información para decidir."}[r["resultado"]]
        if r["bloquean"]:
            txt += " Lo impide: " + ", ".join(nom(i) for i in r["bloquean"]) + "."
        if r["faltan"]:
            txt += " Falta la fracción HS de: " + ", ".join(nom(i) for i in r["faltan"]) + "."
        if r["indeterminados"]:
            txt += " Origen no determinado (cuenta como no originario, art. 4.5): " + ", ".join(nom(i) for i in r["indeterminados"]) + "."
        if r["vcr_vt"] is not None:
            txt += f" VCR: {r['vcr_vt']} % por valor de transacción y {r['vcr_cn']} % por costo neto."
        return txt + " Debe confirmarlo un agente aduanal."
    txt = {"califica": "Qualifies under the example rule.", "no_califica": "Does not qualify under the example rule.", "falta_informacion": "Information is missing to decide."}[r["resultado"]]
    if r["bloquean"]:
        txt += " Blocked by: " + ", ".join(nom(i) for i in r["bloquean"]) + "."
    if r["faltan"]:
        txt += " HS code missing for: " + ", ".join(nom(i) for i in r["faltan"]) + "."
    if r["indeterminados"]:
        txt += " Undetermined origin (counts as non-originating, Art. 4.5): " + ", ".join(nom(i) for i in r["indeterminados"]) + "."
    if r["vcr_vt"] is not None:
        txt += f" RVC: {r['vcr_vt']}% by transaction value and {r['vcr_cn']}% by net cost."
    return txt + " A licensed customs broker must confirm it."


class SinFirma(PermissionError):
    pass


def borrador_certificacion(datos: dict, producto: dict, resultado: dict, firma: dict | None) -> dict:
    """Borrador con los 9 elementos mínimos (Anexo 5-A). Solo con resultado «califica» y firma humana completa."""
    if resultado["resultado"] != "califica":
        raise SinFirma("Solo se prepara borrador para productos que califican según la regla de ejemplo.")
    if not firma or not str(firma.get("nombre", "")).strip() or not str(firma.get("cargo", "")).strip() or firma.get("acepto") is not True or not firma.get("fecha"):
        raise SinFirma("Sin firma humana (nombre, cargo, aceptación y fecha) no se genera la certificación.")
    return {"estado": "BORRADOR (demo): no es dictamen ni certificación válida hasta que el certificador la revise con su agente aduanal",
            "1_certificador_tipo": "productor", "2_certificador": f"{firma['nombre'].strip()}, {firma['cargo'].strip()} · {datos['fabricante']} · {datos['domicilio']}",
            "3_exportador": datos["fabricante"], "4_productor": datos["fabricante"], "5_importador": datos["importador"],
            "6_descripcion_hs": f"{producto['es']} / {producto['en']} · HS {producto['hs']}",
            "7_criterio_origen": "por confirmar por el certificador (art. 4.2)", "8_periodo": firma.get("periodo") or "",
            "9_firma_fecha": f"{firma['nombre'].strip()} · {firma['fecha']}"}


def conservar_hasta(fecha_iso: str, anios: int = 5) -> str:
    f = date.fromisoformat(fecha_iso)
    try:
        return f.replace(year=f.year + anios).isoformat()
    except ValueError:            # 29 de febrero
        return f.replace(year=f.year + anios, day=28).isoformat()


def entrada_expediente(tipo: str, descripcion: str, fecha_iso: str) -> dict:
    return {"tipo": tipo, "descripcion": descripcion, "fecha": fecha_iso, "conservar_hasta": conservar_hasta(fecha_iso)}
