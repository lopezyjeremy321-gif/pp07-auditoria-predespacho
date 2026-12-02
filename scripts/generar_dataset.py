"""Genera los 150 juegos sintéticos: imágenes limpias y escaneadas en datos/generados/ (fuera de git: se reproducen con la
semilla), la verdad de cada campo en datos/verdad.json y los errores sembrados en verificacion/errores_sembrados.json.
Uso: python scripts/generar_dataset.py [N]"""
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from predespacho.datos import CALIBRACION, N_JUEGOS, SEMILLA, generar, verdad  # noqa: E402
from predespacho.render import dibujar, guardar  # noqa: E402

GEN = ROOT / "datos" / "generados"


def _render(j: dict) -> str:
    for tipo, doc in j["docs"].items():
        for esc in (False, True):
            rng = random.Random(f"{SEMILLA}-{j['id']}-{tipo}-{esc}")
            img = dibujar(tipo, doc, j["idiomas"][tipo], j["plantillas"][tipo], esc, rng)
            guardar(img, GEN / ("escaneado" if esc else "limpio") / f"{j['id']}-{tipo}", esc, rng)
    return j["id"]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else N_JUEGOS
    juegos, errores = generar(n)
    with ProcessPoolExecutor(max_workers=10) as ex:
        list(ex.map(_render, juegos))
    (ROOT / "datos" / "verdad.json").write_text(json.dumps({"semilla": SEMILLA, "calibracion": [j["id"] for j in juegos[:CALIBRACION]],
                                                           "juegos": [{**{k: j[k] for k in ("id", "ruta", "idiomas", "plantillas")}, "docs": verdad(j)} for j in juegos]},
                                                          ensure_ascii=False, indent=1), encoding="utf-8")
    por_tipo = {}
    for e in errores:
        por_tipo[e["tipo"]] = por_tipo.get(e["tipo"], 0) + 1
    (ROOT / "verificacion" / "errores_sembrados.json").write_text(json.dumps({"semilla": SEMILLA, "juegos": n, "total": len(errores), "por_tipo": por_tipo,
                                                                              "juegos_con_error": len({e["juego"] for e in errores}), "errores": errores},
                                                                             ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{n} juegos, {sum(len(j['docs']) for j in juegos)} documentos x 2 variantes, {len(errores)} errores sembrados: {por_tipo}")


if __name__ == "__main__":
    main()
