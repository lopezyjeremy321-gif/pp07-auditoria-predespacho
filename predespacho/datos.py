"""Dataset sintético: 150 juegos de documentos de comercio exterior de empresas FICTICIAS, con errores sembrados conocidos.

Cada juego tiene factura comercial, lista de empaque, conocimiento de embarque (B/L) y, en las rutas T-MEC (EE. UU. <-> México),
la certificación de origen con los 9 elementos mínimos. Las rutas a República Dominicana no llevan certificación T-MEC.
Cada documento sale en inglés o español al azar (juegos mezclados). Todo es determinista con la semilla.
"""
from __future__ import annotations

import copy
import random
from datetime import date, timedelta

SEMILLA = 7
N_JUEGOS = 150
CALIBRACION = 50          # S001-S050 sirven para fijar el umbral; S051-S150 se usan para medir

EMPRESAS = {
    "US": ["Brisa Coastal Supply LLC (demo)", "Pelican Ridge Components Inc. (demo)", "Gulfline Kitchenware Co. (demo)",
           "Tidewater Home Goods LLC (demo)", "Lone Star Fixtures Inc. (demo)", "Magnolia Bay Traders LLC (demo)"],
    "MX": ["Muebles Sierra Gorda S.A. de C.V. (demo)", "Textiles Río Bravo S.A. de C.V. (demo)", "Autopartes Bajío Norte S.A. de C.V. (demo)",
           "Distribuidora Valle de Anáhuac S.A. de C.V. (demo)", "Comercializadora Puerto Alto S.A. de C.V. (demo)", "Cerámica Altiplano S.A. de C.V. (demo)"],
    "DO": ["Ferretería Cibao Central S.R.L. (demo)", "Suplidora Caribe Este S.R.L. (demo)", "Hoteles Bahía Azul S.R.L. (demo)"],
}

# Productos de ejemplo. Los códigos HS son de demostración (6 dígitos) y siempre los confirma un humano.
PRODUCTOS = [
    {"id": "silla", "en": "Pine wood dining chair", "es": "Silla de comedor de pino", "hs": "9401.69", "precio": (38, 70), "kg": 6.5, "por_bulto": 4},
    {"id": "mesa", "en": "Wooden dining table", "es": "Mesa de comedor de madera", "hs": "9403.60", "precio": (180, 320), "kg": 38.0, "por_bulto": 1},
    {"id": "camiseta", "en": "Cotton knit T-shirt", "es": "Camiseta de punto de algodón", "hs": "6109.10", "precio": (3, 7), "kg": 0.2, "por_bulto": 100},
    {"id": "freno", "en": "Brake pads for vehicles", "es": "Pastillas de freno para vehículos", "hs": "8708.30", "precio": (9, 22), "kg": 1.1, "por_bulto": 20},
    {"id": "ollas", "en": "Stainless steel cookware set", "es": "Juego de ollas de acero inoxidable", "hs": "7323.93", "precio": (25, 60), "kg": 4.2, "por_bulto": 6},
    {"id": "laptop", "en": "Laptop computer 14 inch", "es": "Computadora portátil de 14 pulgadas", "hs": "8471.30", "precio": (310, 640), "kg": 1.6, "por_bulto": 5},
    {"id": "loseta", "en": "Glazed ceramic floor tile", "es": "Loseta cerámica esmaltada para piso", "hs": "6907.21", "precio": (8, 15), "kg": 18.0, "por_bulto": 1},
    {"id": "tubo", "en": "Rigid PVC pipe 3 inch", "es": "Tubo rígido de PVC de 3 pulgadas", "hs": "3917.23", "precio": (4, 11), "kg": 2.3, "por_bulto": 25},
]
POR_ID = {p["id"]: p for p in PRODUCTOS}

RUTAS = {
    "US-MX": [("Miami, FL", "Veracruz, Ver."), ("Houston, TX", "Altamira, Tamps.")],
    "MX-US": [("Manzanillo, Col.", "Long Beach, CA"), ("Veracruz, Ver.", "Houston, TX")],
    "US-DO": [("Miami, FL", "Caucedo, DO"), ("Port Everglades, FL", "Haina, DO")],
}
BUQUES = ["MV Coral Meridian (demo)", "MV Sargasso Light (demo)", "MV Río Lerma (demo)", "MV Gulf Heron (demo)"]
CRITERIOS = ["A", "B", "C", "D"]

# Tipos de error sembrado -> regla de conciliación que debe detectarlo
TIPOS_ERROR = {
    "cantidad": "R01", "peso": "R02", "bultos": "R03", "hs": "R04", "consignatario": "R05",
    "moneda": "R06", "valor": "R07", "descripcion": "R08", "tmec_firma": "R09", "tmec_periodo": "R10",
}
SOLO_TMEC = {"tmec_firma", "tmec_periodo"}


def _r2(x: float) -> float:
    return round(x + 1e-9, 2)


def _juego(i: int, rng: random.Random) -> dict:
    ruta = "US-MX" if i % 5 in (0, 1) else "MX-US" if i % 5 in (2, 3) else "US-DO"
    o, d = ruta.split("-")
    exportador = rng.choice(EMPRESAS[o])
    consignatario = rng.choice(EMPRESAS[d])
    puerto_carga, puerto_descarga = rng.choice(RUTAS[ruta])
    fecha = date(2026, 1, 5) + timedelta(days=rng.randrange(0, 320))
    productos = rng.sample(PRODUCTOS, rng.choice((1, 2, 2, 3)))
    lineas = []
    for p in productos:
        bultos = rng.randint(2, 40)
        cantidad = bultos * p["por_bulto"]
        precio = _r2(rng.uniform(*p["precio"]))
        neto = _r2(cantidad * p["kg"])
        bruto = _r2(neto * rng.uniform(1.04, 1.12))
        lineas.append({"producto": p["id"], "hs": p["hs"], "cantidad": cantidad, "precio": precio, "importe": _r2(cantidad * precio),
                       "bultos": bultos, "peso_neto": neto, "peso_bruto": bruto})
    total = _r2(sum(x["importe"] for x in lineas))
    idiomas = {k: rng.choice(("en", "es")) for k in ("factura", "empaque", "bl", "certificacion")}
    plantillas = {k: rng.choice(("A", "B")) for k in idiomas}
    num = f"{'INV' if o == 'US' else 'FAC'}-2026-{1000 + i * 7:05d}"
    docs = {
        "factura": {"numero": num, "fecha": fecha.isoformat(), "exportador": exportador, "consignatario": consignatario, "moneda": "USD",
                    "incoterm": rng.choice(("FOB", "CIF", "FCA", "DAP")), "total": total,
                    "lineas": [{"producto": x["producto"], "hs": x["hs"], "cantidad": x["cantidad"], "precio": x["precio"], "importe": x["importe"]} for x in lineas]},
        "empaque": {"factura_ref": num, "exportador": exportador, "consignatario": consignatario,
                    "total_bultos": sum(x["bultos"] for x in lineas), "total_peso_bruto": _r2(sum(x["peso_bruto"] for x in lineas)),
                    "lineas": [{"producto": x["producto"], "cantidad": x["cantidad"], "bultos": x["bultos"], "peso_neto": x["peso_neto"], "peso_bruto": x["peso_bruto"]} for x in lineas]},
        "bl": {"numero": f"BL{rng.choice(('MIA', 'HOU', 'ZLO', 'VER'))}{260000 + i * 13}", "embarcador": exportador, "consignatario": consignatario,
               "puerto_carga": puerto_carga, "puerto_descarga": puerto_descarga, "buque": f"{rng.choice(BUQUES)} / {rng.randint(100, 499)}{rng.choice('NSEW')}",
               "bultos": sum(x["bultos"] for x in lineas), "peso_bruto": _r2(sum(x["peso_bruto"] for x in lineas)), "moneda_valor": "USD", "valor_declarado": total},
    }
    if ruta != "US-DO":
        desde = date(fecha.year, 1, 1)
        rol = rng.choice(("exportador", "productor", "importador"))
        certificador = {"exportador": exportador, "productor": exportador, "importador": consignatario}[rol]
        firmante = rng.choice(("Laura Medina (demo)", "Carlos Ibarra (demo)", "Dana Whitfield (demo)", "Rubén Ochoa (demo)", "Megan Ortiz (demo)"))
        docs["certificacion"] = {"rol_certificador": rol, "certificador": certificador, "exportador": exportador, "productor": exportador,
                               "importador": consignatario, "periodo_desde": desde.isoformat(), "periodo_hasta": date(fecha.year, 12, 31).isoformat(),
                               "firma": firmante, "fecha_firma": (desde - timedelta(days=rng.randint(3, 20))).isoformat(),
                               "lineas": [{"producto": x["producto"], "hs": x["hs"], "criterio": rng.choice(CRITERIOS)} for x in lineas]}
    else:
        idiomas.pop("certificacion")
        plantillas.pop("certificacion")
    return {"id": f"S{i + 1:03d}", "ruta": ruta, "idiomas": idiomas, "plantillas": plantillas, "docs": docs}


def _sembrar(j: dict, tipo: str, rng: random.Random) -> dict:
    """Aplica un error conocido al juego y devuelve su descripción."""
    d = j["docs"]
    n = len(d["factura"]["lineas"])
    k = rng.randrange(n)
    if tipo == "cantidad":
        antes = d["empaque"]["lineas"][k]["cantidad"]
        delta = max(1, round(antes * rng.uniform(0.05, 0.2)))
        d["empaque"]["lineas"][k]["cantidad"] = antes + rng.choice((-1, 1)) * delta
        return {"doc": "empaque", "campo": f"lineas[{k}].cantidad", "antes": antes, "despues": d["empaque"]["lineas"][k]["cantidad"]}
    if tipo == "peso":
        antes = d["bl"]["peso_bruto"]
        d["bl"]["peso_bruto"] = _r2(antes * rng.choice((rng.uniform(1.04, 1.12), rng.uniform(0.88, 0.96))))
        return {"doc": "bl", "campo": "peso_bruto", "antes": antes, "despues": d["bl"]["peso_bruto"]}
    if tipo == "bultos":
        antes = d["bl"]["bultos"]
        d["bl"]["bultos"] = antes + rng.choice((-1, 1)) * rng.randint(1, max(1, min(5, antes - 1)))
        return {"doc": "bl", "campo": "bultos", "antes": antes, "despues": d["bl"]["bultos"]}
    if tipo == "hs":
        antes = d["factura"]["lineas"][k]["hs"]
        otros = [p["hs"] for p in PRODUCTOS if p["hs"][:2] != antes[:2]]
        d["factura"]["lineas"][k]["hs"] = rng.choice(otros)
        return {"doc": "factura", "campo": f"lineas[{k}].hs", "antes": antes, "despues": d["factura"]["lineas"][k]["hs"]}
    if tipo == "consignatario":
        antes = d["bl"]["consignatario"]
        pais = j["ruta"].split("-")[1]
        d["bl"]["consignatario"] = rng.choice([e for e in EMPRESAS[pais] if e != antes])
        return {"doc": "bl", "campo": "consignatario", "antes": antes, "despues": d["bl"]["consignatario"]}
    if tipo == "moneda":
        antes = d["bl"]["moneda_valor"]
        d["bl"]["moneda_valor"] = "MXN" if "MX" in j["ruta"] else "EUR"
        return {"doc": "bl", "campo": "moneda_valor", "antes": antes, "despues": d["bl"]["moneda_valor"]}
    if tipo == "valor":
        antes = d["factura"]["total"]
        d["factura"]["total"] = _r2(antes * rng.uniform(1.03, 1.10))
        return {"doc": "factura", "campo": "total", "antes": antes, "despues": d["factura"]["total"]}
    if tipo == "descripcion":
        antes = d["empaque"]["lineas"][k]["producto"]
        usados = {x["producto"] for x in d["factura"]["lineas"]}
        d["empaque"]["lineas"][k]["producto"] = rng.choice([p["id"] for p in PRODUCTOS if p["id"] not in usados])
        return {"doc": "empaque", "campo": f"lineas[{k}].descripcion", "antes": antes, "despues": d["empaque"]["lineas"][k]["producto"]}
    if tipo == "tmec_firma":
        antes = d["certificacion"]["firma"]
        d["certificacion"]["firma"] = None
        return {"doc": "certificacion", "campo": "firma", "antes": antes, "despues": None}
    if tipo == "tmec_periodo":
        antes = d["certificacion"]["periodo_hasta"]
        desde = date.fromisoformat(d["certificacion"]["periodo_desde"])
        d["certificacion"]["periodo_hasta"] = date(desde.year + 1, rng.randint(3, 12), 28).isoformat()   # más de 12 meses
        return {"doc": "certificacion", "campo": "periodo_hasta", "antes": antes, "despues": d["certificacion"]["periodo_hasta"]}
    raise ValueError(tipo)


def generar(n: int = N_JUEGOS, semilla: int = SEMILLA) -> tuple[list[dict], list[dict]]:
    rng = random.Random(semilla)
    juegos, errores = [], []
    for i in range(n):
        j = _juego(i, rng)
        if rng.random() < 0.6:
            posibles = [t for t in TIPOS_ERROR if "certificacion" in j["docs"] or t not in SOLO_TMEC]
            for t in rng.sample(posibles, rng.choice((1, 1, 2))):
                e = _sembrar(j, t, rng)
                errores.append({"juego": j["id"], "tipo": t, "regla": TIPOS_ERROR[t], **e})
        juegos.append(j)
    return juegos, errores


def verdad(j: dict) -> dict:
    """Valores tal como quedan impresos (con los errores sembrados), para medir la extracción."""
    return copy.deepcopy(j["docs"])
