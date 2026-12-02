# P7 · Auditoría pre-despacho con aprobación humana (PP7 + módulo T-MEC de PP20)

**Para quién:** el gerente de operaciones de un forwarder de Miami que mueve carga a República Dominicana y México (y, en el módulo T-MEC, la gerente de exportaciones de una fábrica de muebles en Querétaro).

El sistema lee **factura comercial, lista de empaque, conocimiento de embarque (B/L) y certificación de origen T-MEC**, en español o inglés, digitales o escaneados; los cruza entre sí y con los 9 elementos mínimos del T-MEC, y manda cada discrepancia o dato dudoso a una persona **antes de que firme el agente aduanal**. **No certifica origen, no clasifica y no da dictamen.**

Demo: https://pp07-auditoria-predespacho.vercel.app/es/ · English: https://pp07-auditoria-predespacho.vercel.app/ · Negocio: [N10](https://n10-auditoria-predespacho-forwarders.vercel.app/es/)

> **Datos 100 % ficticios** (empresas «(demo)»). No usa documentos reales de terceros. No sustituye a un agente aduanal licenciado. **No usa ningún LLM**: OCR Tesseract 5 local + reglas.

![Caso de estudio](docs/capturas/pagina-claro.png)
![Pantalla de revisión](docs/capturas/revision.png)

## Resultados medidos (`verificacion/resultados.json`, juegos de evaluación S051-S150)
| Métrica | Meta | Limpios | Escaneados | ¿Cumple? |
|---|---|---|---|---|
| Precisión por campo (5.403 campos por variante) | ≥ 97 % / ≥ 90 % | **99,6 %** | **96,9 %** | sí |
| Errores sembrados detectados (90 en evaluación) | ≥ 95 % | **100 %** (90/90) | **98,9 %** (89/90; falló 1 de «bultos distintos») | sí |
| Campos de baja confianza enviados a revisión | 100 % | | **100 %** (464/464, ambas variantes y los 150 juegos) | sí |

**Lo que las metas no enseñan (dicho tal cual):**
- **Errores silenciosos** (campo mal leído y aceptado solo): 2 en limpios (0,04 %) y **21 en escaneados (0,4 %)**.
- **Letra a mano simulada:** solo **50,9 %** de 340 campos leídos bien. Se detecta la letra más alta que la del documento y se manda a revisión.
- **Falsas alarmas en escaneados:** 20 de 31 juegos sin error sembrado levantaron alguna excepción (casi siempre un peso o unos bultos mal leídos); 80 de esas 91 excepciones iban marcadas «lectura dudosa». En limpios: 0 de 31.
- **Juegos sin intervención:** 21 % limpios, 2 % escaneados (solo 31 de 100 juegos no tenían error sembrado).
- Umbral de confianza **0,61**, fijado solo con los juegos S001-S050. OCR: ~1,8 s por página en CPU.

Módulo T-MEC: los **5 productos** de «Muebles Sierra Gorda (demo)» dan el resultado calculado a mano (`datos/tmec/esperado.json`); **sin firma humana no se genera la certificación** (test y prueba en navegador); expediente con fecha de conservación a 5 años. Accesibilidad: axe **0 violaciones** en 6 páginas × claro/oscuro; móvil 390 px sin scroll horizontal; 13 pruebas.

## Qué hay
- `predespacho/datos.py`, `render.py`: 150 juegos ficticios (570 documentos) con dos plantillas por tipo, EN/ES al azar, versión limpia y escaneada (rotación, desenfoque, baja resolución, ruido, JPEG, campos a mano con la fuente Caveat) y **128 errores sembrados** de 10 tipos (`verificacion/errores_sembrados.json`).
- `ocr.py` (Tesseract, enderezado), `extraccion.py` (esquema por documento, etiquetas difusas sin coordenadas fijas, validaciones, confianza por campo), `conciliacion.py` (11 reglas R00-R10, tolerancias en `config/tolerancias.json`, explicación ES/EN), `exportar.py` (CSV, JSON y archivo plano «|» para el sistema del agente), `evaluacion.py`.
- `tmec.py` + `web/tmec.js`: carga de BOM (CSV), clasificación asistida, reglas de origen de ejemplo (cambio de partida y VCR por valor de transacción y costo neto, art. 4.5), resultado explicado, borrador con los 9 elementos del Anexo 5-A **solo tras firma**, expediente de 5 años (art. 5.8).
- `web/revision.js`: cola por riesgo, documento con el campo resaltado, aprobar / corregir / escalar, registro (quién, cuándo, valor anterior, segundos) en localStorage, exportación.

## Cómo correrlo
```
uv venv .venv && uv pip install -r requirements.txt   # + Tesseract 5 con eng y spa
python scripts/generar_dataset.py      # ~1 min, imágenes en datos/generados/ (fuera de git)
python scripts/procesar.py             # OCR (~4 min con 10 procesos) + métricas + cola de revisión
python scripts/build_site.py && python scripts/verify_site.py
python -m unittest discover -s tests -t .
```

## Límites
Documentos generados, más limpios que los reales: con documentos de un cliente las cifras bajarán. Reglas de origen de ejemplo, no el Anexo 4-B. Stack simplificado (Python + sitio estático; sin FastAPI/Next.js/Postgres). Revisión y expediente en el navegador (demo). Sin video todavía. Ver [DECISIONES](DECISIONES.md) y [PENDIENTES](PENDIENTES.md).

Autor: Jeremy López · Jeiperd Solutions · English: [README.en.md](README.en.md) · Licencia MIT
