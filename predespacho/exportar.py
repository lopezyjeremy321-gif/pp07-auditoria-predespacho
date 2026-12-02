"""Exportación: CSV de campos (con confianza y estado), JSON por juego y un archivo plano delimitado por «|» para cargar en el
sistema del agente aduanal (una fila por partida de factura). Estado: LISTO solo si el juego no tiene excepciones ni
campos de baja confianza; si no, REVISAR."""
from __future__ import annotations

import csv
import json
from pathlib import Path

PLANO = ["juego", "factura", "fecha", "exportador", "consignatario", "moneda", "incoterm", "partida", "hs", "descripcion", "cantidad", "precio", "importe",
         "bultos_bl", "peso_bruto_bl", "certificacion_tmec", "estado"]


def _v(ext: dict, doc: str, campo: str, i: int | None = None):
    d = ext.get(doc)
    if not d:
        return ""
    x = d["campos"].get(campo) if i is None else (d["lineas"][i].get(campo) if i < len(d["lineas"]) else None)
    v = (x or {}).get("v")
    return "" if v is None else v


def filas_plano(jid: str, x: dict, umbral: float) -> list[dict]:
    ext = x["ext"]
    listo = not x["exc"] and not any(f["conf"] < umbral for f in x["filas"])
    out = []
    for i in range(len(ext.get("factura", {}).get("lineas", []))):
        out.append({"juego": jid, "factura": _v(ext, "factura", "numero"), "fecha": _v(ext, "factura", "fecha"), "exportador": _v(ext, "factura", "exportador"),
                    "consignatario": _v(ext, "factura", "consignatario"), "moneda": _v(ext, "factura", "moneda"), "incoterm": _v(ext, "factura", "incoterm"),
                    "partida": i + 1, "hs": _v(ext, "factura", "hs", i), "descripcion": _v(ext, "factura", "descripcion", i), "cantidad": _v(ext, "factura", "cantidad", i),
                    "precio": _v(ext, "factura", "precio", i), "importe": _v(ext, "factura", "importe", i), "bultos_bl": _v(ext, "bl", "bultos"),
                    "peso_bruto_bl": _v(ext, "bl", "peso_bruto"), "certificacion_tmec": "SI" if "certificacion" in ext else "NO", "estado": "LISTO" if listo else "REVISAR"})
    return out


def exportar(juegos: dict, carpeta: Path, umbral: float) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    with open(carpeta / "campos.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["juego", "documento", "campo", "valor", "confianza", "revisar"])
        for jid, x in juegos.items():
            for f in x["filas"]:
                w.writerow([jid, f["doc"], f["ruta"], "" if f["valor"] is None else f["valor"], f["conf"], "SI" if f["conf"] < umbral else "NO"])
    (carpeta / "juegos.json").write_text(json.dumps({jid: {"excepciones": x["exc"], "campos": {f"{f['doc']}.{f['ruta']}": {"valor": f["valor"], "conf": f["conf"]} for f in x["filas"]}}
                                                     for jid, x in juegos.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(carpeta / "agente.txt", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("|".join(PLANO) + "\n")
        for jid, x in juegos.items():
            for f in filas_plano(jid, x, umbral):
                fh.write("|".join(str(f[k]).replace("|", "/") for k in PLANO) + "\n")
