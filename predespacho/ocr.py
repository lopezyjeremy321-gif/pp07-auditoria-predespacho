"""OCR con Tesseract 5 (Apache-2.0) por línea de comandos, salida TSV con confianza y caja por palabra.

Preproceso: enderezado por perfil de proyección (busca el ángulo que hace las filas de texto más nítidas) y filtro de mediana
en los escaneados. Tesseract corre con OMP_THREAD_LIMIT=1 para que el resultado sea reproducible."""
from __future__ import annotations

import csv
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

TESSERACT = shutil.which("tesseract") or r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TESSDATA = os.environ.get("PP07_TESSDATA", "D:/ClaudeBrain/cache/tessdata")
IDIOMAS = "eng+spa"


def angulo(img: Image.Image) -> float:
    peq = img.resize((img.width // 4, img.height // 4))
    a = np.asarray(peq, dtype=np.float32)
    tinta = (a < 140).astype(np.float32)
    mejor, ang = -1.0, 0.0
    for d in np.arange(-2.5, 2.51, 0.25):
        r = np.asarray(Image.fromarray((tinta * 255).astype(np.uint8)).rotate(d, resample=Image.BILINEAR), dtype=np.float32)
        v = float(np.var(r.sum(axis=1)))
        if v > mejor:
            mejor, ang = v, float(d)
    return ang


def preparar(img: Image.Image, escaneado: bool) -> tuple[Image.Image, float]:
    img = img.convert("L")
    if not escaneado:
        return img, 0.0
    ang = angulo(img)
    if ang:
        img = img.rotate(ang, resample=Image.BICUBIC, fillcolor=255)
    return img.filter(ImageFilter.MedianFilter(3)), ang


def leer(ruta: Path, escaneado: bool) -> dict:
    """Devuelve {"palabras": [...], "angulo": a}; cada palabra: texto, conf (0-1), caja [x, y, w, h], línea (clave)."""
    img, ang = preparar(Image.open(ruta), escaneado)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "p.png"
        img.save(p)
        env = dict(os.environ, OMP_THREAD_LIMIT="1")
        args = [TESSERACT, str(p), "stdout", "-l", IDIOMAS, "--psm", "6", "-c", "preserve_interword_spaces=1"]
        if Path(TESSDATA).exists():
            args[1:1] = ["--tessdata-dir", TESSDATA]
        out = subprocess.run(args + ["tsv"], capture_output=True, text=True, encoding="utf-8", env=env, check=True).stdout
    palabras = []
    for f in csv.DictReader(io.StringIO(out), delimiter="\t", quoting=csv.QUOTE_NONE):
        if f["level"] != "5" or not (f["text"] or "").strip():
            continue
        palabras.append({"t": f["text"], "c": round(max(0.0, float(f["conf"])) / 100, 3),
                         "b": [int(f["left"]), int(f["top"]), int(f["width"]), int(f["height"])],
                         "l": f'{f["block_num"]}.{f["par_num"]}.{f["line_num"]}'})
    return {"palabras": palabras, "angulo": ang}


def version() -> str:
    try:
        return subprocess.run([TESSERACT, "--version"], capture_output=True, text=True).stdout.split("\n")[0].strip()
    except OSError:
        return "no instalado"
