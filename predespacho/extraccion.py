"""Extracción con esquema por tipo de documento a partir de las palabras del OCR, sin LLM y sin coordenadas fijas.

1. Reconstruye las líneas del OCR.
2. Detecta el tipo de documento y el idioma por las etiquetas que reconoce (todas las variantes EN/ES de las dos plantillas).
3. Para cada campo busca la línea cuya etiqueta coincide mejor (comparación difusa) y toma el valor que sigue.
4. Las filas de tabla se leen de derecha a izquierda (importe, precio, unidad, cantidad, HS, descripción).
5. Normaliza: números con coma o punto decimal según el idioma, fechas dd/mm o mm/dd, nombres contra el maestro de
   empresas y puertos del cliente (como haría un forwarder con su catálogo), descripciones contra el catálogo de productos.
6. Confianza por campo = mínima confianza del OCR en sus palabras, rebajada si falla una validación (formato, aritmética).
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from difflib import SequenceMatcher

from . import plantillas as P
from .datos import EMPRESAS, PRODUCTOS, RUTAS

MAESTRO_EMPRESAS = [e for v in EMPRESAS.values() for e in v]
MAESTRO_PUERTOS = sorted({p for v in RUTAS.values() for par in v for p in par})
MONEDAS = {"USD", "MXN", "EUR", "CAD", "DOP"}
ROLES = {"exporter": "exportador", "exportador": "exportador", "producer": "productor", "productor": "productor", "importer": "importador", "importador": "importador"}
CONFUSIONES_CRITERIO = {"EL": "C", "CL": "C", "(C": "C", "€": "C", "8": "B", "0": "D", "4": "A"}
ALTURA_MANUSCRITO = 1.3
COLUMNAS = {"factura": ("hs", "cantidad", "precio", "importe", "descripcion"), "empaque": ("cantidad", "bultos", "peso_neto", "peso_bruto", "descripcion"),
            "certificacion": ("hs", "criterio", "descripcion")}
DECIMALES = {"precio", "importe", "peso_neto", "peso_bruto", "total", "total_peso_bruto"}
NUMERICOS = {"cantidad", "precio", "importe", "bultos", "peso_neto", "peso_bruto", "total", "total_bultos", "total_peso_bruto"}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s.casefold()).strip(" :;.,")


def parecido(a: str, b: str) -> float:
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def _lineas(palabras: list[dict]) -> list[list[dict]]:
    orden, por = [], {}
    for w in palabras:
        if w["l"] not in por:
            por[w["l"]] = []
            orden.append(w["l"])
        por[w["l"]].append(w)
    ls = [por[k] for k in orden]
    ls.sort(key=lambda ws: min(w["b"][1] for w in ws))
    return ls


def _caja(ws: list[dict]) -> list[int] | None:
    if not ws:
        return None
    x0 = min(w["b"][0] for w in ws)
    y0 = min(w["b"][1] for w in ws)
    x1 = max(w["b"][0] + w["b"][2] for w in ws)
    y1 = max(w["b"][1] + w["b"][3] for w in ws)
    return [x0, y0, x1 - x0, y1 - y0]


def _conf(ws: list[dict]) -> float:
    return min((w["c"] for w in ws), default=0.0)


def _etiqueta(linea: list[dict], variantes: list[str]) -> tuple[float, int]:
    """Mejor coincidencia de una etiqueta al principio de la línea: (puntuación, palabras que ocupa)."""
    mejor = (0.0, 0)
    textos = [w["t"] for w in linea]
    for v in variantes:
        m = len(v.split())
        if len(textos) < m:
            continue
        cand = " ".join(textos[:m])
        r = parecido(cand, v)
        dos_puntos = textos[m - 1].endswith(":") or (len(textos) > m and textos[m] == ":")
        s = r + (0.05 if dos_puntos else 0) + 0.01 * m
        if r >= 0.8 and s > mejor[0]:
            mejor = (s, m)
    return mejor


def numero_de(s: str) -> float | None:
    s = s.strip().replace("O", "0").replace("o", "0").replace("l", "1").replace("I", "1").replace(" ", "")
    s = re.sub(r"[^\d.,-]", "", s)
    if not s or not re.search(r"\d", s):
        return None
    i = max(s.rfind("."), s.rfind(","))
    if i >= 0 and 1 <= len(s) - i - 1 <= 2:
        ent, dec = s[:i], s[i + 1:]
    else:
        ent, dec = s, ""
    ent = re.sub(r"[.,]", "", ent)
    try:
        return float(f"{ent or 0}.{dec or 0}")
    except ValueError:
        return None


def fecha_de(s: str, idioma: str) -> str | None:
    s = s.replace("O", "0").replace("o", "0").replace("l", "1").replace("I", "1")
    m = re.search(r"(\d{1,2})\s*[/.-]\s*(\d{1,2})\s*[/.-]\s*(\d{4})", s)
    if not m:
        return None
    a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    d, mes = (a, b) if idioma == "es" else (b, a)
    try:
        return date(y, mes, d).isoformat()
    except ValueError:
        return None


def _maestro(texto: str, maestro: list[str], minimo: float = 0.88) -> tuple[str | None, float]:
    mejor = max(maestro, key=lambda m: parecido(texto, m))
    r = parecido(texto, mejor)
    return (mejor, r) if r >= minimo else (None, r)


def producto_de(texto: str) -> tuple[str | None, float]:
    mejor, r = None, 0.0
    for p in PRODUCTOS:
        for idioma in ("en", "es"):
            x = parecido(texto, p[idioma])
            if x > r:
                mejor, r = p["id"], x
    return (mejor, r) if r >= 0.75 else (None, r)


def _campo(v, c, ws) -> dict:
    return {"v": v, "c": round(c, 3), "caja": _caja(ws), "_ws": list(ws)}


def _valor(doc: str, campo: str, ws: list[dict], idioma: str) -> dict:
    texto = " ".join(w["t"] for w in ws).strip(" :")
    c = _conf(ws)
    if not ws or not texto:
        return _campo(None, 0.0, ws)
    if campo in NUMERICOS:
        n = numero_de(texto)
        if n is None:
            return _campo(None, 0.0, ws)
        if campo in DECIMALES and not re.search(r"[.,]\d{2}$", texto):
            c = min(c, 0.5)                   # los importes y pesos siempre llevan dos decimales
        return _campo(int(round(n)) if campo in ("bultos", "total_bultos", "cantidad") else n, c, ws)
    if campo in ("fecha", "fecha_firma"):
        f = fecha_de(texto, idioma)
        return _campo(f, c if f else 0.0, ws)
    if campo == "valor_declarado":
        m = re.match(r"([A-Z]{3})\s*(.*)$", texto.upper().replace("0SD", "USD"))
        n = numero_de(m.group(2)) if m else None
        mon = m.group(1) if m and m.group(1) in MONEDAS else None
        return {"moneda": _campo(mon, c if mon else 0.0, ws[:1]), "valor": _campo(n, c if n is not None else 0.0, ws[1:])}
    if campo == "moneda":
        t = texto.upper().replace("0", "O")[:3].replace("O", "D") if texto.upper().startswith("US") else texto.upper()[:3]
        return _campo(t if t in MONEDAS else None, c if t in MONEDAS else 0.0, ws)
    if campo == "periodo":
        partes = re.split(r"\s+-\s+|\s+al\s+|\s+to\s+", texto)
        if len(partes) == 2:
            a, b = fecha_de(partes[0], idioma), fecha_de(partes[1], idioma)
            return {"periodo_desde": _campo(a, c if a else 0.0, ws), "periodo_hasta": _campo(b, c if b else 0.0, ws)}
        return {"periodo_desde": _campo(None, 0.0, ws), "periodo_hasta": _campo(None, 0.0, ws)}
    if campo == "rol_certificador":
        mejor = max(ROLES, key=lambda r: parecido(texto, r))
        r = parecido(texto, mejor)
        return _campo(ROLES[mejor] if r >= 0.75 else None, min(c, r) if r >= 0.75 else 0.0, ws)
    if campo in ("exportador", "consignatario", "embarcador", "certificador", "productor", "importador"):
        m, r = _maestro(texto, MAESTRO_EMPRESAS)
        return _campo(m if m else texto, min(c, r) if m else min(c, 0.5), ws)
    if campo in ("puerto_carga", "puerto_descarga"):
        m, r = _maestro(texto, MAESTRO_PUERTOS)
        return _campo(m if m else texto, min(c, r) if m else min(c, 0.5), ws)
    if campo == "incoterm":
        t = texto.upper()
        return _campo(t, c if t in ("FOB", "CIF", "FCA", "DAP", "EXW", "DDP", "CFR", "CPT") else min(c, 0.4), ws)
    return _campo(texto, c, ws)


def _fila(tipo: str, ws: list[dict]) -> dict | None:
    t = [w["t"] for w in ws]
    hs_re = re.compile(r"^\d{4}[.,]\d{2}$")
    if tipo == "certificacion":
        if len(t) < 3:
            return None
        crit, hs = ws[-1], ws[-2]
        desc = ws[:-2]
        if not hs_re.match(hs["t"]):
            return None
        k = crit["t"].strip(".,;:()").upper()
        ok = len(k) == 1 and k in "ABCD"
        if not ok and k in CONFUSIONES_CRITERIO:     # el criterio solo puede ser A-D: corrige confusiones típicas, pero a revisión
            k, ok = CONFUSIONES_CRITERIO[k], True
            crit = {**crit, "c": min(crit["c"], 0.6)}
        fila = {"hs": _campo(hs["t"].replace(",", "."), hs["c"], [hs]), "criterio": _campo(k if ok else None, crit["c"] if ok else 0.0, [crit])}
    elif tipo == "factura":
        k = next((i for i in range(len(t) - 1, -1, -1) if hs_re.match(t[i])), None)
        if k is None or len(t) - k < 4:
            return None
        resto = ws[k + 1:]
        num = [w for w in resto if numero_de(w["t"]) is not None and re.search(r"\d", w["t"])]
        if len(num) < 3:
            return None
        cant, precio, importe = num[0], num[-2], num[-1]
        fila = {"hs": _campo(t[k].replace(",", "."), ws[k]["c"], [ws[k]]),
                "cantidad": _campo(int(round(numero_de(cant["t"]))), cant["c"], [cant]),
                "precio": _campo(numero_de(precio["t"]), precio["c"], [precio]), "importe": _campo(numero_de(importe["t"]), importe["c"], [importe])}
        if len(resto) not in (4, 3):
            for x in ("cantidad", "precio", "importe"):
                fila[x]["c"] = min(fila[x]["c"], 0.5)
        desc = ws[:k]
    else:
        num = []
        for w in reversed(ws):
            if re.fullmatch(r"[\dOlI.,]+", w["t"]) and re.search(r"\d", w["t"]):
                num.insert(0, w)
            elif re.fullmatch(r"[A-Z]{2,3}", w["t"]) and len(num) == 3:
                continue                      # unidad PCS / PZA
            else:
                break
        if len(num) < 4:
            return None
        cant, bul, neto, bruto = num[-4:]
        desc = ws[:ws.index(cant)]
        fila = {"cantidad": _campo(int(round(numero_de(cant["t"]) or 0)), cant["c"], [cant]), "bultos": _campo(int(round(numero_de(bul["t"]) or 0)), bul["c"], [bul]),
                "peso_neto": _campo(numero_de(neto["t"]), neto["c"], [neto]), "peso_bruto": _campo(numero_de(bruto["t"]), bruto["c"], [bruto])}
    texto = " ".join(w["t"] for w in desc)
    pid, r = producto_de(texto)
    fila["descripcion"] = _campo(pid, min(_conf(desc), r) if pid else 0.0, desc)
    return fila


def extraer(palabras: list[dict]) -> dict:
    lineas = _lineas(palabras)
    # 1) tipo e idioma por las etiquetas reconocidas
    puntos = {}
    for tipo, campos in P.ETIQUETAS.items():
        for idioma in ("en", "es"):
            vs = [v for c in campos.values() for v in c[idioma]]
            puntos[(tipo, idioma)] = sum(1 for ln in lineas if _etiqueta(ln, vs)[0] >= 0.85)
    tipo, idioma = max(puntos, key=puntos.get)
    campos_def = P.ETIQUETAS[tipo]
    # 2) campos de cabecera
    campos, usadas = {}, set()
    for campo, por_idioma in campos_def.items():
        vs = list(por_idioma["en"]) + list(por_idioma["es"])
        mejor = (0.0, None, 0)
        for i, ln in enumerate(lineas):
            s, m = _etiqueta(ln, vs)
            if s > mejor[0]:
                mejor = (s, i, m)
        if mejor[1] is None:
            res = _campo(None, 0.0, [])
        else:
            ln, m = lineas[mejor[1]], mejor[2]
            usadas.add(mejor[1])
            ws = [w for w in ln[m:] if w["t"] != ":"]
            res = _valor(tipo, campo, ws, idioma)
        if campo == "valor_declarado":
            campos["moneda_valor"], campos["valor_declarado"] = (res["moneda"], res["valor"]) if "moneda" in res else (res, _campo(None, 0.0, []))
        elif campo == "periodo":
            campos.update(res if "periodo_desde" in res else {"periodo_desde": res, "periodo_hasta": _campo(None, 0.0, [])})
        else:
            campos[campo] = res
    if tipo == "factura":
        vs = list(P.TOTAL_FACTURA["en"]) + list(P.TOTAL_FACTURA["es"])
        cands = [(i, *_etiqueta(ln, vs)) for i, ln in enumerate(lineas)]
        i, s, m = max(cands, key=lambda x: x[1]) if cands else (None, 0, 0)
        if s:
            usadas.add(i)
            ws = [w for w in lineas[i][m:] if w["t"] != ":"]
            mon = ws[0]["t"].upper() if ws else ""
            campos["total"] = _valor(tipo, "total", ws[1:] if mon in MONEDAS else ws, idioma)
        else:
            campos["total"] = _campo(None, 0.0, [])
    # 3) filas de tabla
    filas = []
    if tipo in P.CABECERAS:
        cab = [norm(x) for x in P.CABECERAS[tipo]["en"][:1] + P.CABECERAS[tipo]["es"][:1]]
        ini = next((i for i, ln in enumerate(lineas) if any(norm(" ".join(w["t"] for w in ln)).startswith(c[:8]) for c in cab)), None)
        if ini is not None:
            for i in range(ini + 1, len(lineas)):
                if i in usadas:
                    break
                f = _fila(tipo, lineas[i])
                if f:
                    filas.append(f)
                elif sum(bool(re.search(r"\d", w["t"])) for w in lineas[i]) >= 2 and any(re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}", w["t"]) for w in lineas[i]):
                    # fila que no se pudo leer: se deja vacía (confianza 0) para no desalinear las siguientes
                    vacia = _campo(None, 0.0, lineas[i])
                    filas.append({c: dict(vacia) for c in COLUMNAS[tipo]})
    # 4) validaciones que rebajan la confianza
    if tipo == "factura":
        for f in filas:
            q, p, a = (f.get(k, {}).get("v") for k in ("cantidad", "precio", "importe"))
            if None in (q, p, a) or abs(q * p - a) > 0.05:
                for k in ("cantidad", "precio", "importe"):
                    if k in f:
                        f[k]["c"] = min(f[k]["c"], 0.5)
    # letra distinta (probable manuscrito): alguna palabra del valor es bastante más alta de lo que mediría impresa con la
    # letra del documento (referencia: mediana de las palabras sin descendentes, como cifras y mayúsculas)
    base = sorted(w["b"][3] for w in palabras if re.fullmatch(r"[A-Z0-9.,:/-]{2,}", w["t"]) and not re.search(r"[,;]", w["t"]))
    base = base[len(base) // 2] if base else 0
    todos = list(campos.values()) + [x for f in filas for x in f.values()]
    for x in todos:
        for w in x.get("_ws", []):
            esperado = base * (1.4 if re.search(r"[gjpqy(),;Q/|]", w["t"]) else 1.0)
            if base and w["b"][3] > ALTURA_MANUSCRITO * esperado:
                x["c"] = min(x["c"], 0.6)
                x["manuscrito_probable"] = True
                break
    for x in todos:
        x.pop("_ws", None)
    # sumas internas: el total debe cuadrar con sus líneas; si no, el total pasa a revisión
    for total, linea, tol in (("total", "importe", 0.05), ("total_peso_bruto", "peso_bruto", 0.05), ("total_bultos", "bultos", 0)):
        x = campos.get(total)
        vals = [f.get(linea, {}).get("v") for f in filas]
        if x and x["v"] is not None and filas and None not in vals and abs(sum(vals) - x["v"]) > tol:
            x["c"] = min(x["c"], 0.5)
    return {"tipo": tipo, "idioma": idioma, "campos": campos, "lineas": filas}
