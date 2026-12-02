# P7 · Pre-clearance audit with human approval (PP7 + USMCA module from PP20)

**For:** the operations manager of a Miami freight forwarder moving cargo to the Dominican Republic and Mexico (and, in the USMCA module, the export manager of a furniture plant in Querétaro).

The system reads the **commercial invoice, packing list, bill of lading and USMCA certification of origin**, in English or Spanish, digital or scanned; cross-checks them against each other and against the 9 USMCA minimum data elements; and sends every mismatch or doubtful field to a person **before the customs broker signs**. **It does not certify origin, classify goods or issue opinions.**

Demo: https://pp07-auditoria-predespacho.vercel.app/ · Español: https://pp07-auditoria-predespacho.vercel.app/es/ · Business: [N10](https://n10-auditoria-predespacho-forwarders.vercel.app/)

> **100% fictitious data** (companies marked "(demo)"). No third-party documents. Not a substitute for a licensed customs broker. **No LLM is used**: local Tesseract 5 OCR plus rules.

## Measured results (`verificacion/resultados.json`, evaluation sets S051-S150)
| Metric | Target | Clean | Scanned | Met? |
|---|---|---|---|---|
| Field accuracy (5,403 fields per variant) | ≥ 97% / ≥ 90% | **99.6%** | **96.9%** | yes |
| Seeded errors caught (90 in evaluation) | ≥ 95% | **100%** (90/90) | **98.9%** (89/90; missed one "different packages") | yes |
| Low-confidence fields sent to review | 100% | | **100%** (464/464) | yes |

**What the targets don't show:** 21 scanned fields (0.4%) were misread and auto-accepted (2 clean); simulated handwriting is read correctly only 50.9% of the time (it is detected and sent to review); on scans, 20 of 31 error-free sets raised a false alarm, 80 of those 91 exceptions flagged as doubtful readings (0 of 31 on clean); straight-through sets: 21% clean, 2% scanned. Confidence threshold 0.61, picked only on sets S001-S050.

USMCA module: all **5 demo products** match the hand-computed result; **no certification draft without a human signature** (tested in Python, JS and the browser); 5-year file. axe **0 violations** on 6 pages × light/dark; no horizontal scroll at 390 px; 13 tests.

## Run it
```
uv venv .venv && uv pip install -r requirements.txt   # plus Tesseract 5 with eng and spa
python scripts/generar_dataset.py && python scripts/procesar.py
python scripts/build_site.py && python scripts/verify_site.py
python -m unittest discover -s tests -t .
```

Limits: generated documents are cleaner than real paperwork; example origin rules, not Annex 4-B; simplified stack (Python + static site); demo review log lives in the browser. See [DECISIONES.md](DECISIONES.md) and [PENDIENTES.md](PENDIENTES.md) (Spanish).

Author: Jeremy López · Jeiperd Solutions · MIT License
