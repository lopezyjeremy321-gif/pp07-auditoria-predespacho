---
title: "Pre-clearance document audit for forwarders | Jeiperd"
description: "Demo with code: reads commercial invoices, packing lists, B/Ls and USMCA certificates, cross-checks them and flags doubts. Try the review screen."
url: "https://pp07-auditoria-predespacho.vercel.app/pre-clearance-audit/"
lang: "en"
updated: "2026-12-04"
---

## Results against the targets

Measured on the 100 evaluation sets (S051-S150); sets S001-S050 were only used to pick the confidence threshold. Numbers are copied by the build script from verificacion/pipeline.json.

| Metric | Target | Clean | Scanned | Met? |
| Field accuracy | ≥ 97 % / ≥ 90 % | 99.6 % | 96.9 % | yes |
| Seeded errors caught | ≥ 95 % | 100 % | 98.9 % | yes |
| Low-confidence fields sent to human review | 100 % |  | 100 % (464/464) | yes |

### What the targets don't show

- Wrong fields auto-accepted with no warning (unflagged errors): 2 (0 %) clean, 21 (0.4 %) scanned. These are the dangerous ones; they get past the queue unless an exception catches them.
- Simulated handwritten fields: 50.9 % read correctly. Tesseract reads handwriting badly; the system detects letters taller than the document's type and sends them to review.
- False alarms on scans: 20 of 31 error-free sets raised at least one exception, almost always from a misread number; 80 of 91 such exceptions were marked as a doubtful reading.
- Sets that went through with no human touch: 21 % clean, 2 % scanned (only 31 of 100 sets had no seeded error).
- Confidence threshold: 0.61, the lowest value with ≤0.5 % errors among auto-accepted fields on the calibration sets.
- OCR: 1.83 s per page on CPU, local Tesseract 5. No language model was used: extraction is label matching plus validation rules.

## How it works

- Synthetic dataset: 150 sets from fictitious companies (570 documents), each document randomly in English or Spanish with two layouts; a clean version and a scanned one (rotation, blur, low resolution, noise, JPEG, simulated handwriting). 128 seeded errors of 10 types, listed in verificacion/errores_sembrados.json.
- Extraction: Tesseract OCR with word confidence; the document type and language are detected from the labels; each field is found by fuzzy label matching (no fixed coordinates), normalized and validated (number formats, dates dd/mm vs mm/dd, client master data for parties and ports, arithmetic). Confidence per field = lowest word confidence, lowered when a check fails.
- Reconciliation: 11 rules across invoice ↔ packing list ↔ B/L ↔ USMCA certification, with tolerances in config/tolerancias.json. Every exception is explained in Spanish and English.
- Review: every field below the threshold and every field cited by an exception goes to the queue. Approve, correct or escalate; each decision is logged.
- Export: CSV of fields, JSON per set and a pipe-delimited flat file for the broker's system (verificacion/exportacion/).

## Seeded errors caught, by type (evaluation sets)

| Error type | Rule | Clean | Scanned |
| quantity mismatch | R01 · Quantities | 13/13 | 13/13 |
| different weight | R02 · Weights | 13/13 | 13/13 |
| different packages | R03 · Packages | 7/7 | 6/7 |
| inconsistent HS code | R04 · HS classification | 8/8 | 8/8 |
| different consignee | R05 · Parties | 11/11 | 11/11 |
| different currency | R06 · Currency | 14/14 | 14/14 |
| total does not add up | R07 · Values | 4/4 | 4/4 |
| different description | R08 · Descriptions | 9/9 | 9/9 |
| USMCA signature missing | R09 · USMCA minimum data elements | 5/5 | 5/5 |
| blanket period > 12 months | R10 · USMCA blanket period | 6/6 | 6/6 |

### Accuracy per field

| Field | Clean | Scanned |
| `bl.bultos` | 100 % | 83 % |
| `bl.buque` | 78 % | 92 % |
| `bl.consignatario` | 100 % | 100 % |
| `bl.embarcador` | 100 % | 100 % |
| `bl.moneda_valor` | 100 % | 100 % |
| `bl.numero` | 100 % | 99 % |
| `bl.peso_bruto` | 100 % | 80 % |
| `bl.puerto_carga` | 100 % | 100 % |
| `bl.puerto_descarga` | 100 % | 100 % |
| `bl.valor_declarado` | 100 % | 100 % |
| `certificacion.certificador` | 100 % | 100 % |
| `certificacion.exportador` | 100 % | 100 % |
| `certificacion.fecha_firma` | 100 % | 95 % |
| `certificacion.firma` | 100 % | 68.8 % |
| `certificacion.importador` | 100 % | 100 % |
| `certificacion.lineas.criterio` | 100 % | 89.4 % |
| `certificacion.lineas.descripcion` | 100 % | 100 % |
| `certificacion.lineas.hs` | 100 % | 100 % |
| `certificacion.periodo_desde` | 100 % | 100 % |
| `certificacion.periodo_hasta` | 100 % | 100 % |
| `certificacion.productor` | 100 % | 100 % |
| `certificacion.rol_certificador` | 100 % | 100 % |
| `empaque.consignatario` | 100 % | 100 % |
| `empaque.exportador` | 100 % | 100 % |
| `empaque.factura_ref` | 100 % | 100 % |
| `empaque.lineas.bultos` | 100 % | 95 % |
| `empaque.lineas.cantidad` | 100 % | 96 % |
| `empaque.lineas.descripcion` | 100 % | 96 % |
| `empaque.lineas.peso_bruto` | 100 % | 96 % |
| `empaque.lineas.peso_neto` | 100 % | 95.5 % |
| `empaque.total_bultos` | 100 % | 88 % |
| `empaque.total_peso_bruto` | 100 % | 79 % |
| `factura.consignatario` | 100 % | 100 % |
| `factura.exportador` | 100 % | 99 % |
| `factura.fecha` | 100 % | 100 % |
| `factura.incoterm` | 100 % | 100 % |
| `factura.lineas.cantidad` | 100 % | 99.5 % |
| `factura.lineas.descripcion` | 100 % | 100 % |
| `factura.lineas.hs` | 100 % | 100 % |
| `factura.lineas.importe` | 100 % | 100 % |
| `factura.lineas.precio` | 100 % | 100 % |
| `factura.moneda` | 100 % | 100 % |
| `factura.numero` | 100 % | 100 % |
| `factura.total` | 100 % | 100 % |

## USMCA module: 5 demo products

Fictitious manufacturer «Muebles Sierra Gorda (demo)». Example rules (not the text of Annex 4-B), loaded from an editable file. The expected result was worked out by hand before running the engine.

| Product | HS | Expected (by hand) | Engine | Match |
| Pine dining chair | 9401.69 | QUALIFIES | QUALIFIES | yes |
| Wooden dining table | 9403.60 | DOES NOT QUALIFY | DOES NOT QUALIFY | yes |
| Three-seat upholstered sofa | 9401.61 | QUALIFIES | QUALIFIES | yes |
| Wooden kitchen cabinet | 9403.40 | MISSING INFORMATION | MISSING INFORMATION | yes |
| Office desk | 9403.30 | DOES NOT QUALIFY | DOES NOT QUALIFY | yes |

[Try the module](https://pp07-auditoria-predespacho.vercel.app/usmca-origin/)

## Limits, said plainly

- 100 % fictitious data and companies; no real documents of third parties were used.
- Not a substitute for a licensed customs broker: it never certifies origin, classifies or issues an opinion.
- The documents are generated, so layouts are cleaner than real-world paperwork; a pilot with real documents will give lower numbers.
- The demo review screen stores its log in this browser's localStorage. Production needs named accounts and a server-side tamper-evident log.
- Stack simplified from the prompt (FastAPI, Next.js, Postgres): Python pipeline plus a static site, so anyone can rerun it.

## Files

- [`verificacion/pipeline.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/pipeline.json)
- [`verificacion/errores_sembrados.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/errores_sembrados.json)
- [`verificacion/resultados.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/resultados.json)
- [`verificacion/exportacion/agente.txt`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/exportacion/agente.txt)
- [`config/tolerancias.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/config/tolerancias.json)
- [`config/reglas_origen_demo.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/config/reglas_origen_demo.json)

### Sources

- [USMCA Chapter 4, Rules of Origin (Art. 4.2, 4.5)](https://ustr.gov/sites/default/files/files/agreements/FTA/USMCA/Text/04-Rules-of-Origin.pdf)
- [USMCA Chapter 5 (Annex 5-A, Art. 5.8)](https://www.trade.gov/sites/default/files/2023-09/us5.pdf)
- [CBP · USMCA FAQs (9 minimum data elements)](https://www.cbp.gov/trade/priority-issues/trade-agreements/free-trade-agreements/USMCA/FAQs)
- [FreightWaves · ~8 % of shipping documents with errors](https://www.freightwaves.com/news/how-shipping-document-automation-drives-profitability)
- [Tesseract OCR (Apache-2.0)](https://github.com/tesseract-ocr/tesseract)

## Frequently asked questions

### Does this pre-clearance audit replace my licensed customs broker?

No. It never certifies origin, classifies goods or issues an opinion; it cross-checks the documents and sends every mismatch or doubtful field to a person before the customs broker signs.

### Which shipping documents does it cross-check, and in what languages?

Commercial invoice, packing list, bill of lading and USMCA certification, in English or Spanish, digital or scanned. It applies 11 reconciliation rules across them, and every exception is explained in Spanish and English.

### How accurate is the OCR on scanned invoices and bills of lading?

On 100 synthetic evaluation sets it read 96.9% of fields correctly on scans and 99.6% on clean files, and caught 98.9% of seeded errors on scans. The documents are generated, so a pilot with real paperwork will give lower numbers.

### What happens when a field is handwritten or hard to read?

It goes to the human review queue, like every field below the confidence threshold or cited by an exception, to be approved, corrected or escalated, and each decision is logged. Simulated handwriting was read correctly only 50.9% of the time.

### Does it use a language model to read the customs documents?

No language model was used. Extraction is local Tesseract 5 OCR plus fuzzy label matching and validation rules, at about 1.83 seconds per page on CPU.

### What does it export for my customs broker's system?

A CSV of fields, a JSON file per document set and a pipe-delimited flat file for the broker's system.

### What is a pre-clearance document audit for a freight forwarder?

It is checking that the commercial invoice, packing list, bill of lading and origin certification agree with each other before the customs broker files. This demo automates that cross-check and sends every doubt to a person.

### Is the code for this customs document OCR demo open source?

Yes. The repository is on GitHub under the MIT license, with the dataset generator, the OCR pipeline, the reconciliation rules and the site.

### Are the shipments in the demo real customer documents?

No. They are 150 fictitious document sets (570 documents) from invented companies marked (demo); no real third-party paperwork was used.

### Why test customs OCR on synthetic documents instead of real paperwork?

Because the true value of every field and every planted error is known in advance, so accuracy can be measured exactly. The images regenerate identically from a fixed seed, so anyone can rerun the numbers.

### What kinds of errors were planted in the test shipping documents?

128 errors of 10 types: quantities, weights, package counts, inconsistent HS codes, different consignee, different currency, totals that do not add up, different descriptions, missing USMCA signature and a blanket period over 12 months.

### Which planted error did the audit miss on scanned documents?

One of the seven package-count mismatches, so 89 of 90 planted errors were caught on scans. On clean files it caught all 90.

### What is an unflagged error in document OCR and how many did this demo have?

A field read wrong and accepted without review. There were 2 on clean files (0.04%) and 21 on scans (0.4%); they are the dangerous ones because they only get caught if a reconciliation rule cites them.

### How many false alarms does the audit raise on scanned documents?

20 of the 31 scanned sets with no planted error raised at least one exception, almost always a misread weight or package count; 80 of those 91 exceptions were marked as a doubtful reading. On clean files there were none.

### How was the OCR confidence threshold chosen?

It is 0.61, the lowest value that kept errors among auto-accepted fields at or below 0.5%, fixed using only calibration sets S001 to S050.

### Why are calibration sets kept separate from the evaluation sets?

Picking the threshold on the same data you score would flatter the results. So S001 to S050 only set the threshold and every published number comes from S051 to S150.

### How is the confidence score of each extracted field calculated?

A field takes the lowest confidence among its words, and it is lowered further if a validation fails, such as a number format, a date or the arithmetic.

### Does the extraction depend on fixed templates or field coordinates?

No. Each field is found by fuzzy matching of its label, without fixed coordinates, and the dataset uses two label templates per document type to test that.

### How does it detect the document type and the language of each page?

From the labels it reads: the words on the page tell whether it is an invoice, packing list, bill of lading or USMCA certification, and whether it is in English or Spanish.

### Which fields does the OCR read worst on scanned documents?

The USMCA certification signature (68.8%), the packing list total gross weight (79%), the bill of lading gross weight (80%) and its package count (83%). Most other fields were at or near 100%.

### How does the system notice handwriting on a printed customs form?

If a word in a field is at least 30% taller than expected for the document's typeface, it is treated as probable handwriting and the field goes to review.

### What image problems were simulated in the scanned versions?

Rotation, blur, low resolution, noise, JPEG compression and handwritten fields drawn with a handwriting font. Every document exists in a clean and a scanned version.

### What happens when a row in a packing list table cannot be read?

It becomes an empty row with confidence 0 instead of being skipped. Skipping it used to shift every following row out of line with the invoice.

### What is Tesseract and why was it used for customs documents?

Tesseract is an open-source OCR engine under the Apache-2.0 license. Version 5 runs locally with English and Spanish data, so the documents are read without a cloud service.

### Can I run the pre-clearance audit demo on my own computer?

Yes. Install the Python requirements and Tesseract 5 with English and Spanish, generate the dataset, run the processing script and build the site; the README lists the commands, and OCR takes about 4 minutes with 10 processes.

### What does the human review screen in the demo let me do?

It loads the 12 highest-risk scanned evaluation sets. You click a field to highlight it on the document, then approve, correct or escalate it, and each decision is logged with who, when, the previous value and the seconds spent.

### Does the review demo send what I type to a server?

No. Decisions are stored in your browser's localStorage and nothing leaves it; you can download the log as JSON or CSV, or clear it.

### What does the USMCA origin module in this demo do?

It loads a bill of materials, suggests HS codes to confirm, applies example rules of origin and explains the result. The certification draft is generated only after a person signs.

### What is the difference between the transaction value and net cost methods for USMCA regional value content?

Both subtract the value of non-originating materials and divide, one by the transaction value and the other by the net cost (USMCA Art. 4.5). The demo's example rules use 60% and 50%, but real thresholds depend on each product rule.

### What does a change of tariff heading rule of origin mean?

It means each non-originating material must be classified under a different four-digit heading than the finished good. In the demo, a table top from outside the region under the same heading 9403 breaks that rule.

### Are the demo's rules of origin the official USMCA Annex 4-B text?

No. They are example rules in an editable file, using the Art. 4.5 formulas and common thresholds, and they should be reviewed with a customs broker before any real use.

### Which furniture products were tested in the USMCA module and did the engine agree with the manual calculation?

Five fictitious products: a pine dining chair and a sofa qualify, a wooden table and an office desk do not, and a kitchen cupboard lacks information. The engine matched the hand calculation in all five.

### Why can a USMCA origin result say missing information instead of yes or no?

Because the engine does not guess. In the demo cupboard, the hardware from China has no HS code in the bill of materials, so it is impossible to tell whether it changes heading.

### What happens to a material with undocumented origin in a USMCA calculation?

It counts as non-originating. In the demo desk, an undocumented laminate drops the value content below the threshold; documented as Mexican, the transaction value result would rise to 96.7%.

### What are the nine minimum data elements of a USMCA certification of origin?

Certifier role, certifier, exporter, producer, importer, description and HS code of the goods, origin criterion, blanket period, and authorized signature with date, as listed in Annex 5-A. Rule R09 flags any that is missing or unreadable.

### Why does the USMCA module refuse to create a certification without a signature?

Because a person has to take responsibility for origin. The draft with the nine elements is generated only after someone signs, and both a test and a browser check confirm it.

### How long do USMCA origin records have to be kept?

USMCA Article 5.8 asks for records to be kept at least five years, so the module files each draft and its bill of materials with a five-year retention date. Confirm your own obligations with your customs broker.

### What is a USMCA blanket period and what does rule R10 check?

A blanket certification covers several shipments of identical goods over a period of up to 12 months. R10 raises an exception when the period on the certification is longer than that.

### What are the 11 reconciliation rules R00 to R10?

Invoice reference, quantities, weights, packages, HS classification, parties, currency, values, descriptions, USMCA minimum elements and USMCA blanket period.

### What tolerances does the demo allow for weights and package counts?

Weights may differ by 2% with a 5 kg minimum, and quantities and packages must match exactly. They are demo values in an editable file; the customs broker sets the real ones.

### How does it handle company names that lose their accents in OCR?

Names and ports are normalized against the client's master list and compared without accents or capitals, so a misread like Rio for Río does not raise a false consignee mismatch.

### How does the audit check HS codes on the invoice?

Rule R04 compares the invoice HS code with the USMCA certification and with the product description, and suggests a code for the customs broker to confirm. It is assisted checking, not classification.

### Why does the origin criterion field only accept A to D?

Because a USMCA origin criterion is a single letter. When the OCR reads the C as el or cl, it is corrected to C, but the field still goes to review.

### Could a handwriting OCR or a local AI model improve the results?

It is on the pending list: a handwriting OCR or a local model to raise the roughly 50% handwriting accuracy, always feeding the same human review queue.

### What technology stack does the pre-clearance demo use?

A Python pipeline plus a static site with JavaScript, without FastAPI, Next.js or Postgres, so anyone can rerun it. Review and the record file use the browser's storage.

### What does the grid of 150 squares on the case study show?

One square per scanned set: 68 planted errors caught, 1 missed, 29 sent to review for a doubtful reading or false alarm, 2 with no intervention, and 50 calibration sets that are not scored.

### Is the case study page accessible on mobile and in dark mode?

Yes. axe found 0 violations on 6 pages in light and dark mode, and at 390 px wide there is no horizontal scroll.

### Where can I check the raw numbers behind the case study?

In the repository files verificacion/pipeline.json, resultados.json and errores_sembrados.json; the page script copies its figures from them.

### How common are errors in shipping documents?

The page cites a FreightWaves estimate of about 8% of shipping documents with errors. That figure is external; this demo only measures its own synthetic dataset.

### Who built the pre-clearance audit case study?

Jeremy López of Jeiperd Solutions, in the Dominican Republic (UTC-4). You can reach him by email or WhatsApp from the page footer.
