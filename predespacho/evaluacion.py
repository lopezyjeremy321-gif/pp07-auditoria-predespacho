"""Comparación de lo extraído con la verdad y métricas: precisión por campo, errores sembrados detectados, falsos positivos,
campos de baja confianza enviados a revisión, errores silenciosos (mal leídos con confianza alta) y juegos sin intervención."""
from __future__ import annotations

from .extraccion import norm

CABECERA = {
    "factura": ["numero", "fecha", "exportador", "consignatario", "moneda", "incoterm", "total"],
    "empaque": ["factura_ref", "exportador", "consignatario", "total_bultos", "total_peso_bruto"],
    "bl": ["numero", "embarcador", "consignatario", "puerto_carga", "puerto_descarga", "buque", "bultos", "peso_bruto", "moneda_valor", "valor_declarado"],
    "certificacion": ["rol_certificador", "certificador", "exportador", "productor", "importador", "periodo_desde", "periodo_hasta", "firma", "fecha_firma"],
}
LINEA = {"factura": ["descripcion", "hs", "cantidad", "precio", "importe"], "empaque": ["descripcion", "cantidad", "bultos", "peso_neto", "peso_bruto"],
         "certificacion": ["descripcion", "hs", "criterio"]}


def igual(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 0.005
    return norm(str(a)) == norm(str(b))


def campos_de(tipo: str, verdad: dict, ext: dict | None) -> list[dict]:
    """Lista de {campo, verdad, valor, conf, ok, caja} de un documento."""
    out = []
    for c in CABECERA[tipo]:
        e = (ext or {}).get("campos", {}).get(c, {"v": None, "c": 0.0, "caja": None})
        out.append({"campo": f"{tipo}.{c}", "ruta": c, "verdad": verdad.get(c), "valor": e["v"], "conf": e["c"], "caja": e.get("caja"), "ok": igual(verdad.get(c), e["v"])})
    for i, lv in enumerate(verdad.get("lineas", [])):
        le = (ext or {}).get("lineas", [])
        le = le[i] if i < len(le) else {}
        for c in LINEA.get(tipo, []):
            vv = lv["producto"] if c == "descripcion" else lv[c]
            e = le.get(c, {"v": None, "c": 0.0, "caja": None})
            out.append({"campo": f"{tipo}.lineas.{c}", "ruta": f"lineas[{i}].{c}", "verdad": vv, "valor": e["v"], "conf": e["c"], "caja": e.get("caja"), "ok": igual(vv, e["v"])})
    return out


def pct(a: int, b: int) -> float | None:
    return round(100 * a / b, 1) if b else None


def resumen_campos(filas: list[dict], umbral: float) -> dict:
    por = {}
    for f in filas:
        x = por.setdefault(f["campo"], [0, 0])
        x[0] += f["ok"]
        x[1] += 1
    baja = [f for f in filas if f["conf"] < umbral]
    silenciosos = [f for f in filas if f["conf"] >= umbral and not f["ok"]]
    return {"campos": len(filas), "correctos": sum(f["ok"] for f in filas), "precision": pct(sum(f["ok"] for f in filas), len(filas)),
            "por_campo": {k: {"precision": pct(a, n), "n": n} for k, (a, n) in sorted(por.items())},
            "baja_confianza": len(baja), "baja_confianza_pct": pct(len(baja), len(filas)),
            "errores_de_lectura": sum(not f["ok"] for f in filas),
            "errores_atrapados_por_confianza": sum(1 for f in filas if not f["ok"] and f["conf"] < umbral),
            "errores_silenciosos": len(silenciosos), "errores_silenciosos_pct": pct(len(silenciosos), len(filas)),
            "precision_campos_auto_aceptados": pct(sum(1 for f in filas if f["conf"] >= umbral and f["ok"]), sum(1 for f in filas if f["conf"] >= umbral))}


def calibrar(filas: list[dict], max_error_auto: float = 0.5) -> float:
    """Umbral más bajo con el que los campos auto-aceptados tienen como mucho `max_error_auto` % de errores."""
    for t in [x / 100 for x in range(50, 99)]:
        auto = [f for f in filas if f["conf"] >= t]
        if auto and 100 * sum(not f["ok"] for f in auto) / len(auto) <= max_error_auto:
            return t
    return 0.99
