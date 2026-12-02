"""Motor de conciliación: cruza factura <-> lista de empaque <-> B/L <-> certificación T-MEC con tolerancias configurables
y devuelve excepciones explicadas en español e inglés. No certifica origen ni clasifica: marca discrepancias para que
las revise el agente aduanal.

Reglas: R00 referencia de factura · R01 cantidades · R02 pesos · R03 bultos · R04 clasificación HS · R05 partes
(exportador y consignatario) · R06 moneda · R07 valores · R08 descripciones · R09 elementos mínimos T-MEC ·
R10 periodo general (blanket) T-MEC.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .datos import POR_ID
from .extraccion import norm, parecido

CONFIG = Path(__file__).resolve().parent.parent / "config" / "tolerancias.json"
DOCS_ES = {"factura": "factura", "empaque": "lista de empaque", "bl": "B/L", "certificacion": "certificación T-MEC"}
DOCS_EN = {"factura": "invoice", "empaque": "packing list", "bl": "B/L", "certificacion": "USMCA certification"}
ELEMENTOS = [("rol_certificador", 1), ("certificador", 2), ("exportador", 3), ("productor", 4), ("importador", 5), ("firma", 9), ("fecha_firma", 9)]


def tolerancias() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def _fmt(x) -> str:
    if isinstance(x, float):
        return f"{x:,.2f}"
    return str(x)


class _Juego:
    def __init__(self, docs: dict, tol: dict):
        self.d, self.tol, self.exc = docs, tol, []

    def v(self, doc, campo, i=None):
        x = self.d.get(doc)
        if not x:
            return None
        if i is None:
            return x["campos"].get(campo, {}).get("v")
        return x["lineas"][i].get(campo, {}).get("v") if i < len(x["lineas"]) else None

    def c(self, doc, campo, i=None):
        x = self.d.get(doc)
        if not x:
            return 0.0
        if i is None:
            return x["campos"].get(campo, {}).get("c", 0.0)
        return x["lineas"][i].get(campo, {}).get("c", 0.0) if i < len(x["lineas"]) else 0.0

    def add(self, regla, sev, es, en, campos):
        dudosa = any(self.c(d, c.split(".")[-1], int(c.split("[")[1].split("]")[0]) if "[" in c else None) < self.tol["umbral_confianza"] for d, c in campos)
        self.exc.append({"regla": regla, "severidad": sev, "es": es, "en": en, "campos": [list(x) for x in campos], "lectura_dudosa": dudosa})


def conciliar(docs: dict, tol: dict | None = None) -> list[dict]:
    tol = tol or tolerancias()
    J = _Juego(docs, tol)
    v = J.v
    nf = len(docs["factura"]["lineas"]) if "factura" in docs else 0
    ne = len(docs["empaque"]["lineas"]) if "empaque" in docs else 0
    # R00 referencia
    a, b = v("factura", "numero"), v("empaque", "factura_ref")
    if a and b and norm(a) != norm(b):
        J.add("R00", "media", f"La lista de empaque cita la factura {b}, pero la factura es {a}.", f"The packing list references invoice {b}, but the invoice is {a}.",
              [("factura", "numero"), ("empaque", "factura_ref")])
    # R08 número de líneas
    if nf and ne and nf != ne:
        J.add("R08", "alta", f"La factura tiene {nf} líneas y la lista de empaque {ne}.", f"The invoice has {nf} lines and the packing list {ne}.", [])
    for i in range(min(nf, ne) if ne else nf):
        # R01 cantidades
        q1, q2 = v("factura", "cantidad", i), v("empaque", "cantidad", i)
        if q1 is not None and q2 is not None and abs(q1 - q2) > tol["cantidad_abs"]:
            J.add("R01", "alta", f"Línea {i + 1}: la factura dice {q1} piezas y la lista de empaque {q2}.", f"Line {i + 1}: the invoice says {q1} pieces and the packing list {q2}.",
                  [("factura", f"lineas[{i}].cantidad"), ("empaque", f"lineas[{i}].cantidad")])
        # R08 descripciones
        p1, p2 = v("factura", "descripcion", i), v("empaque", "descripcion", i)
        if p1 and p2 and p1 != p2:
            J.add("R08", "alta", f"Línea {i + 1}: la factura describe «{POR_ID[p1]['es']}» y la lista de empaque «{POR_ID[p2]['es']}».",
                  f"Line {i + 1}: the invoice describes “{POR_ID[p1]['en']}” and the packing list “{POR_ID[p2]['en']}”.",
                  [("factura", f"lineas[{i}].descripcion"), ("empaque", f"lineas[{i}].descripcion")])
    for i in range(nf):
        # R04 clasificación: contra la certificación y contra la descripción (clasificación asistida, a confirmar)
        hs, p = v("factura", "hs", i), v("factura", "descripcion", i)
        if hs and p and POR_ID[p]["hs"][:2] != hs[:2]:
            J.add("R04", "alta", f"Línea {i + 1}: la fracción {hs} no concuerda con «{POR_ID[p]['es']}» (sugerencia {POR_ID[p]['hs']}; la confirma el agente aduanal).",
                  f"Line {i + 1}: HS {hs} does not match “{POR_ID[p]['en']}” (suggestion {POR_ID[p]['hs']}; the customs broker confirms it).",
                  [("factura", f"lineas[{i}].hs"), ("factura", f"lineas[{i}].descripcion")])
        hc = v("certificacion", "hs", i)
        if hs and hc and hs.replace(".", "")[:6] != hc.replace(".", "")[:6]:
            J.add("R04", "alta", f"Línea {i + 1}: la factura clasifica {hs} y la certificación T-MEC {hc}.", f"Line {i + 1}: the invoice classifies {hs} and the USMCA certification {hc}.",
                  [("factura", f"lineas[{i}].hs"), ("certificacion", f"lineas[{i}].hs")])
        pc = v("certificacion", "descripcion", i)
        if p and pc and p != pc:
            J.add("R08", "alta", f"Línea {i + 1}: la certificación describe otro bien («{POR_ID[pc]['es']}»).", f"Line {i + 1}: the certification describes a different good (“{POR_ID[pc]['en']}”).",
                  [("factura", f"lineas[{i}].descripcion"), ("certificacion", f"lineas[{i}].descripcion")])
    # R02 pesos
    pb, pe = v("bl", "peso_bruto"), v("empaque", "total_peso_bruto")
    if pb is not None and pe is not None and abs(pb - pe) > max(tol["peso_pct"] * pe / 100, tol["peso_kg_min"]):
        J.add("R02", "alta", f"Peso bruto: el B/L declara {_fmt(pb)} kg y la lista de empaque {_fmt(pe)} kg (tolerancia {tol['peso_pct']} %).",
              f"Gross weight: the B/L declares {_fmt(pb)} kg and the packing list {_fmt(pe)} kg (tolerance {tol['peso_pct']}%).", [("bl", "peso_bruto"), ("empaque", "total_peso_bruto")])
    suma = [v("empaque", "peso_bruto", i) for i in range(ne)]
    if pe is not None and suma and None not in suma and abs(sum(suma) - pe) > max(tol["peso_pct"] * pe / 100, tol["peso_kg_min"]):
        J.add("R02", "media", f"La suma de pesos brutos por línea ({_fmt(sum(suma))} kg) no coincide con el total ({_fmt(pe)} kg).",
              f"The sum of line gross weights ({_fmt(sum(suma))} kg) does not match the total ({_fmt(pe)} kg).", [("empaque", "total_peso_bruto")])
    # R03 bultos
    bb, be = v("bl", "bultos"), v("empaque", "total_bultos")
    if bb is not None and be is not None and abs(bb - be) > tol["bultos_abs"]:
        J.add("R03", "alta", f"Bultos: el B/L dice {bb} y la lista de empaque {be}.", f"Packages: the B/L says {bb} and the packing list {be}.", [("bl", "bultos"), ("empaque", "total_bultos")])
    sb = [v("empaque", "bultos", i) for i in range(ne)]
    if be is not None and sb and None not in sb and sum(sb) != be:
        J.add("R03", "media", f"La suma de bultos por línea ({sum(sb)}) no coincide con el total ({be}).", f"The sum of line packages ({sum(sb)}) does not match the total ({be}).",
              [("empaque", "total_bultos")])
    # R05 partes
    for rol, lista in (("consignatario", [("factura", "consignatario"), ("empaque", "consignatario"), ("bl", "consignatario"), ("certificacion", "importador")]),
                       ("exportador", [("factura", "exportador"), ("empaque", "exportador"), ("bl", "embarcador"), ("certificacion", "exportador")])):
        ref = v("factura", lista[0][1])
        for d, campo in lista[1:]:
            x = v(d, campo)
            if ref and x and parecido(ref, x) < tol["similitud_nombres"]:
                J.add("R05", "alta", f"{'Consignatario' if rol == 'consignatario' else 'Exportador'} distinto: la factura dice «{ref}» y {DOCS_ES[d]} «{x}».",
                      f"Different {'consignee' if rol == 'consignatario' else 'exporter'}: the invoice says “{ref}” and the {DOCS_EN[d]} “{x}”.", [("factura", lista[0][1]), (d, campo)])
    # R06 moneda
    m1, m2 = v("factura", "moneda"), v("bl", "moneda_valor")
    if m1 and m2 and m1 != m2:
        J.add("R06", "alta", f"Moneda: la factura está en {m1} y el valor del B/L en {m2}.", f"Currency: the invoice is in {m1} and the B/L value in {m2}.", [("factura", "moneda"), ("bl", "moneda_valor")])
    # R07 valores
    t = v("factura", "total")
    imps = [v("factura", "importe", i) for i in range(nf)]
    if t is not None and imps and None not in imps and abs(sum(imps) - t) > tol["importe_abs"]:
        J.add("R07", "alta", f"La suma de importes ({_fmt(sum(imps))}) no coincide con el total de la factura ({_fmt(t)}).",
              f"The sum of line amounts ({_fmt(sum(imps))}) does not match the invoice total ({_fmt(t)}).", [("factura", "total")])
    vd = v("bl", "valor_declarado")
    if t and vd is not None and abs(vd - t) > tol["valor_pct"] * t / 100:
        J.add("R07", "alta", f"El valor declarado en el B/L ({_fmt(vd)}) difiere del total de la factura ({_fmt(t)}).",
              f"The B/L declared value ({_fmt(vd)}) differs from the invoice total ({_fmt(t)}).", [("bl", "valor_declarado"), ("factura", "total")])
    # R09 / R10 certificación T-MEC (solo si existe)
    if "certificacion" in docs:
        for campo, n in ELEMENTOS:
            if v("certificacion", campo) in (None, ""):
                J.add("R09", "alta", f"Elemento mínimo {n} ({campo}) ausente o ilegible en la certificación T-MEC.",
                      f"Minimum data element {n} ({campo}) missing or illegible in the USMCA certification.", [("certificacion", campo)])
        nc = len(docs["certificacion"]["lineas"])
        if nc == 0:
            J.add("R09", "alta", "Elementos 6 y 7 (descripción, HS y criterio de origen) ausentes.", "Elements 6 and 7 (description, HS and origin criterion) missing.", [])
        for i in range(nc):
            if v("certificacion", "criterio", i) is None:
                J.add("R09", "alta", f"Elemento 7 (criterio de origen) ausente o ilegible en la línea {i + 1}.", f"Element 7 (origin criterion) missing or illegible on line {i + 1}.",
                      [("certificacion", f"lineas[{i}].criterio")])
        d1, d2, ff = v("certificacion", "periodo_desde"), v("certificacion", "periodo_hasta"), v("factura", "fecha")
        if d1 and d2:
            a, b = date.fromisoformat(d1), date.fromisoformat(d2)
            if (b - a).days > tol["periodo_max_dias"] or b < a:
                J.add("R10", "alta", f"El periodo general ({d1} a {d2}) supera 12 meses.", f"The blanket period ({d1} to {d2}) exceeds 12 months.",
                      [("certificacion", "periodo_desde"), ("certificacion", "periodo_hasta")])
            if ff and not (a <= date.fromisoformat(ff) <= b):
                J.add("R10", "alta", f"La fecha de la factura ({ff}) queda fuera del periodo general.", f"The invoice date ({ff}) falls outside the blanket period.",
                      [("factura", "fecha"), ("certificacion", "periodo_hasta")])
    return J.exc


def riesgo(exc: list[dict], campos_baja: int) -> int:
    return sum(10 if e["severidad"] == "alta" else 4 for e in exc) + 2 * campos_baja


def cola_revision(filas: list[dict], exc: list[dict], umbral: float) -> list[dict]:
    """Campos que una persona debe revisar: TODOS los de confianza menor que el umbral y los que cita alguna excepción."""
    citados = {(d, c) for e in exc for d, c in e["campos"]}
    out = []
    for f in filas:
        motivos = []
        if f["conf"] < umbral:
            motivos.append("baja_confianza")
        if (f["doc"], f["ruta"]) in citados:
            motivos.append("excepcion")
        if motivos:
            out.append({"doc": f["doc"], "ruta": f["ruta"], "valor": f["valor"], "conf": f["conf"], "motivos": motivos})
    return out
