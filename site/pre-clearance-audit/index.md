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

### Who is the pre-clearance document audit service built for?

For the operations manager of a Miami freight forwarder moving cargo to the Dominican Republic and Mexico, and, with the USMCA module, for the export manager of a manufacturer that has to back up origin.

### How do I hire the pre-clearance audit as a service for my forwarding company?

The page links to the business offer built on this demo. Before any work starts, a written proposal sets the scope, timeline and price; if the page and the proposal differ, the proposal applies.

### In what currency are prices quoted and who processes the payment?

Prices are in US dollars and are starting prices. Online payments go through Creem as merchant of record, whose purchase terms also apply.

### Can I cancel the project and get a refund?

Before work starts you get back what you paid minus processor fees; once it has started, the work done up to that day is charged. Monthly plans cancel with 30 days' notice.

### What happens to my clients' invoices and bills of lading after the work?

They are used only for the agreed work, never published or kept in public repositories, and deleted 30 days after the work ends unless you ask otherwise in writing.

### Who owns the audit setup once it is delivered?

Once paid in full, the deliverables made for you are yours. Jeiperd Solutions keeps its own tools and methods, and the open-source code keeps its MIT license.

### Can I run a pilot with my own real shipping documents?

That is the planned next step: real documents from a client, anonymized and only under a signed agreement. Expect lower figures than on the synthetic dataset.

### Will I get the same 96.9% accuracy on my company's documents?

Probably not. The demo documents are generated and cleaner than real paperwork, so a pilot with your files will give lower numbers, which is why every doubtful field goes to a person.

### Who decides the tolerances for my operation, like how many kilos of difference are acceptable?

They live in an editable configuration per client. The values in the demo are placeholders; the real ones are set with the customs broker.

### What do I need to provide to get started?

Accurate information and the agreed access on time, sample documents under an agreement, and your master list of parties and ports so names can be matched. Delays on these move the timeline.

### Why does the audit need my list of shippers, consignees and ports?

Because names and ports are normalized against that master list. OCR sometimes drops accents or letters, and comparing against your catalog avoids false mismatches.

### Do I have to change my customs broker's software to use the output?

Not necessarily. It produces a pipe-delimited flat file meant for the broker's system, plus CSV and JSON; whether your system imports it as is should be checked during a pilot.

### My supplier sends invoices in English and the consignee documents come in Spanish. Is that a problem?

No. Each document's language is detected from its labels, and the test sets mixed English and Spanish documents at random within the same shipment.

### Do my scans need to be perfectly straight and sharp?

No. Pages are deskewed before reading, but crooked, blurry or low-resolution scans lower the confidence of their fields, and those fields go to review instead of being accepted.

### What does my team see when reviewing a shipment?

A queue ordered by risk, the document with the doubtful field highlighted, the exceptions explained in Spanish and English, and three buttons: approve, correct or escalate.

### What is the difference between an exception and a low-confidence field?

An exception is a mismatch between documents found by a reconciliation rule; a low-confidence field is one the OCR is unsure it read correctly. Both go to the review queue.

### Are exceptions ranked by severity?

Yes, each exception is marked high or medium. For example, a quantity or consignee mismatch is high, while a packing list that cites another invoice number is medium.

### Is every reviewer decision recorded for an audit trail?

Yes: who decided, when, the previous value and the seconds spent. The demo keeps it in the browser; production needs a tamper-proof log on a server.

### Can several people on my team review with their own accounts?

Not in the demo, which just asks for the reviewer's name. Named accounts are part of what a production version needs, along with a server and an encrypted database per client.

### How can I tell whether the audit actually saves my team time?

The review screen tracks decisions, average review time, corrections and escalations per session, and the pipeline reports how many shipments passed with no human touch.

### What does escalating a field mean in the review queue?

Instead of approving or correcting it, the reviewer flags it for someone with more authority, such as the customs broker. The escalation is logged like any other decision.

### What happens if the invoice quantity does not match the packing list?

Rule R01 raises a high-severity exception naming the line and both quantities, explained in Spanish and English, and both fields go to the review queue.

### The gross weight on the bill of lading differs from the packing list by a few kilos. Will it flag that?

Only beyond the tolerance. In the demo configuration that is 2% with a 5 kg minimum; above it, rule R02 raises an exception citing both weights.

### What if the packing list references a different invoice number?

Rule R00 raises a medium-severity exception saying which invoice the packing list cites and which invoice was received.

### Will it catch a consignee name that is different on the bill of lading?

Yes. Rule R05 compares exporter and consignee across documents and raises a high-severity exception when one differs from the invoice.

### What if the invoice is in dollars but the bill of lading value is in another currency?

Rule R06 raises a high-severity exception showing the currency on the invoice and the currency of the B/L value.

### Does it check that the invoice line amounts add up to the total?

Yes. Rule R07 flags a sum of line amounts that does not match the invoice total, and a B/L declared value that differs from that total.

### What if the invoice has more lines than the packing list?

Rule R08 raises a high-severity exception with the number of lines in each document, and it also flags lines whose descriptions differ.

### Will it flag a USMCA certification that is missing the signature?

Yes. Rule R09 checks the nine minimum elements and raises an exception for any that is missing or unreadable, the signature included.

### Does it expect a USMCA certification on shipments to the Dominican Republic?

No. The USMCA rules only run when a certification is present, and the US to Dominican Republic routes in the test data carry none.

### My suppliers in the US write dates as month/day. Will it confuse them with day/month?

Dates are validated for that ambiguity, and a date that fails validation lowers the field's confidence so a person checks it before it is accepted.

### Can a furniture exporter in Mexico use the USMCA module to review a product?

Yes, as a review aid: you load the bill of materials, confirm the suggested HS codes and get an explained result. The certifier and the customs broker make the decision.

### What data does the USMCA module need from my bill of materials?

A CSV with each input's HS code, country of origin and cost in US dollars. An input with no HS code or no documented origin cannot be counted as originating.

### What happens if I switch a supplier and an input's origin changes?

Change the input's origin or HS code in the module and the result, the non-originating value and the regional value content are recalculated on the spot.

### Where is the five-year USMCA record file kept?

In the demo it is saved in the browser. A production version would keep it on a server with an encrypted database per client.

### Which time zone and languages does the service work in?

Jeiperd Solutions works from the Dominican Republic (UTC-4), in Spanish and English, by email or WhatsApp.

### Is this a ready-to-use online platform I can log into today?

No. It is a working demo with a static site. A production version still needs a server, named accounts, a tamper-proof decision log and an encrypted database per client.

### Are my clients' documents sent to a third-party AI service?

No. The OCR runs locally with Tesseract and no language model is involved, so documents do not leave the machine that processes them.

### Can the audit replace my documentation clerk?

No. It decides what needs a human look; on the scanned test data only 2% of shipments passed with no intervention, so a person still reviews most sets.

### Does it read air waybills or other trade documents?

Only four document types were built and measured: commercial invoice, packing list, ocean bill of lading and USMCA certification. Anything else would need new extraction schemas and testing.

### Does it work for routes other than Miami to the Dominican Republic and Mexico?

It was built and tested on those routes. The checks compare documents with each other, but other routes have not been measured.

### Will this ensure my shipment clears customs without problems?

No. It catches mismatches before the broker signs, but it makes no promise about clearance, and nothing on the site is legal or tax advice.

### What is the liability limit if something goes wrong?

To the extent the law allows, total liability is limited to what you paid for the service in the 3 months before the claim, and it excludes indirect damages such as lost sales.

### Which country's law governs the service terms?

The terms are governed by the laws of the Dominican Republic, and work already agreed keeps the terms in force when it was signed.

### Does this website track me with cookies?

No. The site uses no cookies; visits are counted in aggregate with Vercel Web Analytics, and the demo tools run in your browser without sending what you type.

### Can I try the review screen before contacting anyone?

Yes. The review demo opens with 12 high-risk scanned shipments and you can approve, correct or escalate fields right away, without signing up.

### Why should a person approve the documents before the customs broker signs?

Because the broker signs and answers for the filing. The system only points out mismatches and doubtful readings, and a person decides each one before the paperwork reaches the broker.

### Can I download the review log for my own records?

Yes. The review screen exports the log as JSON or CSV and the approved data as a TXT file for the broker.

### Will my team have to check every single field on every document?

No. Only fields below the confidence threshold or cited by an exception go to the queue; the rest are accepted automatically, which is where the 0.4% unflagged errors on scans came from.

### Does the OCR need a GPU or special hardware?

No. It runs on a regular CPU with local Tesseract, at roughly 1.8 seconds per page.
