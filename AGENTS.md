# AGENTS.md · P7 Auditoría pre-despacho con aprobación humana

Prueba técnica (PP7 + módulo T-MEC de PP20, fusionados por la lista auditada). Negocio: `n10-auditoria-predespacho-forwarders`.

| Qué | Dónde / comando |
|---|---|
| Dataset sintético (150 juegos, errores sembrados) | `python scripts/generar_dataset.py` → `datos/generados/` (fuera de git), `datos/verdad.json`, `verificacion/errores_sembrados.json` |
| Pipeline OCR → extracción → conciliación → métricas → exportación | `python scripts/procesar.py` → `verificacion/pipeline.json`, `verificacion/exportacion/`, `web/cola.json`, `web/cola/` |
| Tolerancias, reglas de origen de ejemplo, clasificación asistida | `config/*.json` |
| Módulo T-MEC (Python; `web/tmec.js` repite la lógica y un test compara) | `predespacho/tmec.py`, `datos/tmec/` |
| Sitio (6 páginas EN/ES) | `python scripts/build_site.py` → `site/` (Vercel `pp07-auditoria-predespacho`, Root Directory `site`) |
| Verificación | `python scripts/verify_site.py` → `verificacion/resultados.json` |
| Pruebas | `python -m unittest discover -s tests -t .` |

Entorno: `.venv` propio (uv) con pillow, numpy, playwright, axe-playwright-python; `PLAYWRIGHT_BROWSERS_PATH=D:/ClaudeBrain/cache/ms-playwright`; Tesseract en `C:\Program Files\Tesseract-OCR`, idiomas en `D:/ClaudeBrain/cache/tessdata` (`PP07_TESSDATA`). Puertos de verificación 4600-4609.

## Reglas
- Nunca usar documentos reales de terceros. Todo lo que se publique es ficticio y marcado «(demo)».
- El sistema **no certifica origen, no clasifica, no da dictamen**. No escribir lo contrario en ningún texto.
- No usar las palabras prohibidas del brief (el documento se llama «certificación de origen»).
- Si cambia el pipeline, volver a correr `procesar.py`, `build_site.py` y `verify_site.py`, y publicar las cifras como salgan.
