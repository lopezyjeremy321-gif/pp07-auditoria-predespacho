"""Dibuja cada documento como imagen A4 a 200 ppp: una versión limpia (como un PDF exportado) y otra «escaneada»
(rotación, desenfoque, baja resolución, ruido, compresión JPEG y campos manuscritos simulados con la fuente Caveat).
Todo es determinista: misma semilla, mismos píxeles."""
from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import plantillas as P
from .datos import POR_ID

FUENTES = Path(__file__).resolve().parent / "fuentes"
ANCHO, ALTO = 1654, 2339
X0 = 120
_cache: dict = {}


def fuente(nombre: str, tam: int) -> ImageFont.FreeTypeFont:
    k = (nombre, tam)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(str(FUENTES / nombre), tam)
    return _cache[k]


MONO = "courier-prime-400.woff"
TIT = "libre-franklin-700.woff"
SANS = "libre-franklin-400.woff"
MANO = "caveat-400.woff"
MANUSCRIBIBLES = {"empaque": ("total_bultos", "total_peso_bruto"), "bl": ("bultos", "peso_bruto"), "certificacion": ("fecha_firma",), "factura": ()}


def _desc(prod: str, idioma: str) -> str:
    return POR_ID[prod][idioma]


def lineas(tipo: str, doc: dict, idioma: str, plantilla: str) -> list[list[tuple]]:
    """Devuelve las líneas del documento: cada una es una lista de (x, texto, campo_o_None, fuente)."""
    L = lambda campo: P.etiqueta(tipo, campo, idioma, plantilla)
    tit = P.TITULOS[tipo][idioma][0 if plantilla == "A" else 1]
    out = [[(X0, tit, None, "titulo")], [(X0, "Synthetic demo document - fictitious companies / Documento sintetico de demostracion", None, "nota")], []]
    num = lambda x: P.numero(x, idioma)
    ent = lambda x: P.entero(x, idioma)
    cab = []
    if tipo == "factura":
        cab = [("numero", doc["numero"]), ("fecha", P.fecha(doc["fecha"], idioma)), ("exportador", doc["exportador"]), ("consignatario", doc["consignatario"]),
               ("moneda", doc["moneda"]), ("incoterm", doc["incoterm"])]
    elif tipo == "empaque":
        cab = [("factura_ref", doc["factura_ref"]), ("exportador", doc["exportador"]), ("consignatario", doc["consignatario"])]
    elif tipo == "bl":
        cab = [("numero", doc["numero"]), ("embarcador", doc["embarcador"]), ("consignatario", doc["consignatario"]), ("puerto_carga", doc["puerto_carga"]),
               ("puerto_descarga", doc["puerto_descarga"]), ("buque", doc["buque"]), ("bultos", ent(doc["bultos"])), ("peso_bruto", num(doc["peso_bruto"])),
               ("valor_declarado", f'{doc["moneda_valor"]} {num(doc["valor_declarado"])}')]
    elif tipo == "certificacion":
        cab = [("rol_certificador", P.ROLES[doc["rol_certificador"]][idioma]), ("certificador", doc["certificador"]), ("exportador", doc["exportador"]),
               ("productor", doc["productor"]), ("importador", doc["importador"])]
    if plantilla == "B" and tipo in ("factura", "bl"):
        cab = cab[1:3] + cab[:1] + cab[3:]
    for campo, valor in cab:
        out.append([(X0, f"{L(campo)}:", None, "mono"), (X0 + 18 * (len(L(campo)) + 2), str(valor), campo, "mono")])
    out.append([])
    if tipo in P.CABECERAS:
        cols = {"factura": (X0, 790, 950, 1150, 1320), "empaque": (X0, 790, 1000, 1130, 1340), "certificacion": (X0, 830, 1100)}[tipo]
        out.append([(x, t, None, "cabecera") for x, t in zip(cols, P.CABECERAS[tipo][idioma])])
        out.append(["regla"])
        for k, li in enumerate(doc["lineas"]):
            d = _desc(li["producto"], idioma)
            if tipo == "factura":
                vals = [d, li["hs"], f'{ent(li["cantidad"])} {P.UNIDAD[idioma]}', num(li["precio"]), num(li["importe"])]
                campos = ["descripcion", "hs", "cantidad", "precio", "importe"]
            elif tipo == "empaque":
                vals = [d, f'{ent(li["cantidad"])} {P.UNIDAD[idioma]}', ent(li["bultos"]), num(li["peso_neto"]), num(li["peso_bruto"])]
                campos = ["descripcion", "cantidad", "bultos", "peso_neto", "peso_bruto"]
            else:
                vals = [d, li["hs"], li["criterio"]]
                campos = ["descripcion", "hs", "criterio"]
            out.append([(x, v, f"lineas[{k}].{c}", "mono") for x, v, c in zip(cols, vals, campos)])
        out.append(["regla"])
    if tipo == "factura":
        et = P.TOTAL_FACTURA[idioma][0 if plantilla == "A" else 1]
        out.append([(X0, f"{et}:", None, "mono"), (X0 + 18 * (len(et) + 2), f'{doc["moneda"]} {num(doc["total"])}', "total", "mono")])
    elif tipo == "empaque":
        for campo in ("total_bultos", "total_peso_bruto"):
            v = ent(doc[campo]) if campo == "total_bultos" else num(doc[campo])
            out.append([(X0, f"{L(campo)}:", None, "mono"), (X0 + 18 * (len(L(campo)) + 2), v, campo, "mono")])
    elif tipo == "certificacion":
        out.append([])
        per = f'{P.fecha(doc["periodo_desde"], idioma)} - {P.fecha(doc["periodo_hasta"], idioma)}'
        out.append([(X0, f'{L("periodo")}:', None, "mono"), (X0 + 18 * (len(L("periodo")) + 2), per, "periodo", "mono")])
        out.append([])
        out.append([(X0, "I certify that the information in this document is true and accurate." if idioma == "en"
                     else "Certifico que la informacion de este documento es verdadera y exacta.", None, "nota")])
        fila = [(X0, f'{L("firma")}:', None, "mono")]
        if doc["firma"]:
            fila.append((X0 + 18 * (len(L("firma")) + 2), doc["firma"], "firma", "mono"))
        out.append(fila)
        out.append([(X0, f'{L("fecha_firma")}:', None, "mono"), (X0 + 18 * (len(L("fecha_firma")) + 2), P.fecha(doc["fecha_firma"], idioma), "fecha_firma", "mono")])
    return out


def elegir_manuscritos(tipo: str, rng: random.Random) -> set:
    """Campos que en el escaneado van «a mano» (Caveat). Es lo primero que consume el rng de cada documento."""
    m = {c for c in MANUSCRIBIBLES[tipo] if rng.random() < 0.3}
    if tipo == "certificacion":
        m.add("firma")
    return m


def dibujar(tipo: str, doc: dict, idioma: str, plantilla: str, escaneado: bool, rng: random.Random) -> Image.Image:
    img = Image.new("L", (ANCHO, ALTO), 255)
    g = ImageDraw.Draw(img)
    manuscritos = elegir_manuscritos(tipo, rng) if escaneado else set()
    y = 110
    for fila in lineas(tipo, doc, idioma, plantilla):
        if fila == ["regla"]:
            g.line((X0, y + 6, ANCHO - X0, y + 6), fill=60, width=2)
            y += 26
            continue
        alto = 58
        for x, texto, campo, estilo in fila:
            if estilo == "titulo":
                g.text((x, y), texto, font=fuente(TIT, 54), fill=0)
                alto = 90
            elif estilo == "nota":
                g.text((x, y), texto, font=fuente(SANS, 22), fill=70)
                alto = 40
            elif estilo == "cabecera":
                g.text((x, y), texto, font=fuente(TIT, 26), fill=20)
            elif campo in manuscritos:
                g.text((x + rng.randint(-4, 8), y - 8 + rng.randint(-3, 3)), texto, font=fuente(MANO, 44), fill=rng.randint(25, 70))
            else:
                g.text((x, y), texto, font=fuente(MONO, 30), fill=0)
        y += alto if fila else 30
    g.text((X0, ALTO - 120), "Page 1 of 1  /  Pagina 1 de 1", font=fuente(SANS, 22), fill=90)
    if not escaneado:
        return img
    # «Escaneo»: rotación, desenfoque, baja resolución, ruido, motas y JPEG
    img = img.rotate(rng.uniform(-1.6, 1.6), resample=Image.BICUBIC, fillcolor=255)
    img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.5, 1.1)))
    f = rng.uniform(0.58, 0.75)
    img = img.resize((int(ANCHO * f), int(ALTO * f)), Image.BILINEAR).resize((ANCHO, ALTO), Image.BILINEAR)
    nrng = np.random.default_rng(rng.randrange(2**31))
    a = np.asarray(img, dtype=np.float32) * rng.uniform(0.9, 0.97) + nrng.normal(0, rng.uniform(8, 16), (ALTO, ANCHO))
    motas = nrng.random((ALTO, ANCHO)) < 0.0008
    a[motas] = 30
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def guardar(img: Image.Image, ruta: Path, escaneado: bool, rng: random.Random) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if escaneado:
        img.save(ruta.with_suffix(".jpg"), quality=rng.randint(45, 65))
    else:
        img.save(ruta.with_suffix(".png"), optimize=True)
