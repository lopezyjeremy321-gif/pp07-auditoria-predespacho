"""Genera site/ con tres páginas por idioma: caso de estudio (EN en / y /pre-clearance-audit/, ES en /es/ y
/es/auditoria-predespacho/), pantalla de revisión (/review/, /es/revision/) y módulo T-MEC (/usmca-origin/, /es/origen-tmec/).
Todas las cifras salen de verificacion/pipeline.json y del motor T-MEC. Uso: python scripts/build_site.py"""
from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from predespacho import tmec  # noqa: E402

SITE = ROOT / "site"
URL = "https://pp07-auditoria-predespacho.vercel.app"
REPO = "https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho"
N10 = "https://n10-auditoria-predespacho-forwarders.vercel.app"
MAIL = "jeremy@jeiperdservices.com"
E = html.escape
RUTAS = {"en": {"inicio": "/pre-clearance-audit/", "rev": "/review/", "tmec": "/usmca-origin/"}, "es": {"inicio": "/es/auditoria-predespacho/", "rev": "/es/revision/", "tmec": "/es/origen-tmec/"}}
REGLAS_N = {"R00": ("Invoice reference", "Referencia de factura"), "R01": ("Quantities", "Cantidades"), "R02": ("Weights", "Pesos"), "R03": ("Packages", "Bultos"),
            "R04": ("HS classification", "Clasificación HS"), "R05": ("Parties", "Partes"), "R06": ("Currency", "Moneda"), "R07": ("Values", "Valores"),
            "R08": ("Descriptions", "Descripciones"), "R09": ("USMCA minimum data elements", "Elementos mínimos T-MEC"), "R10": ("USMCA blanket period", "Periodo general T-MEC")}
TIPOS = {"cantidad": ("quantity mismatch", "cantidad que no cuadra"), "peso": ("different weight", "peso distinto"), "bultos": ("different packages", "bultos distintos"),
         "hs": ("inconsistent HS code", "fracción HS incoherente"), "consignatario": ("different consignee", "consignatario distinto"), "moneda": ("different currency", "moneda distinta"),
         "valor": ("total does not add up", "total que no suma"), "descripcion": ("different description", "descripción distinta"),
         "tmec_firma": ("USMCA signature missing", "falta la firma T-MEC"), "tmec_periodo": ("blanket period > 12 months", "periodo general > 12 meses")}


def P():
    return json.loads((ROOT / "verificacion" / "pipeline.json").read_text(encoding="utf-8"))


def n(x, es, suf=""):
    if x is None:
        return "—"
    s = f"{x:g}" if isinstance(x, float) else f"{x:,}"
    return (s.replace(",", "X").replace(".", ",").replace("X", ".") if es else s) + suf


T = {
    "en": {"skip": "Skip to content", "tag": "P7 · Pre-clearance audit · demo", "ol": "Español", "nav": ("Case study", "Review screen", "USMCA module"),
           "title": "Pre-clearance document audit for forwarders | Jeiperd",
           "desc": "Demo with code: reads commercial invoices, packing lists, B/Ls and USMCA certificates, cross-checks them and flags doubts. Try the review screen.",
           "sello": "DOES NOT CERTIFY ORIGIN · DOES NOT CLASSIFY", "h1": "Pre-clearance audit of trade documents with human approval",
           "hero": "Built for the operations manager of a Miami forwarder moving cargo to the Dominican Republic and Mexico. The system reads invoice, packing list, bill of lading and USMCA certification in English or Spanish, digital or scanned, cross-checks them and sends every mismatch or doubtful field to a person before the customs broker signs.",
           "cta": "Open the review screen", "cta2": "USMCA origin module",
           "man_h": "The 150 document sets (scanned version), one square each", "man_l": {"sin_intervencion": "no intervention needed", "a_revision": "sent to review (doubtful reading or false alarm)",
                                                                                        "error_detectado": "seeded error caught", "error_no_detectado": "seeded error missed", "calibracion": "calibration set (not scored)"},
           "cifra": [("limpio", "field accuracy, clean"), ("escaneado", "field accuracy, scanned"), ("det", "seeded errors caught, scanned"), ("rev", "low-confidence fields sent to review")],
           "res_h": "Results against the targets", "res_p": "Measured on the 100 evaluation sets (S051-S150); sets S001-S050 were only used to pick the confidence threshold. Numbers are copied by the build script from verificacion/pipeline.json.",
           "cols": ("Metric", "Target", "Clean", "Scanned", "Met?"), "si": "yes", "no": "no",
           "m": ["Field accuracy", "Seeded errors caught", "Low-confidence fields sent to human review"],
           "extra_h": "What the targets don't show", "extra": [
               "Wrong fields auto-accepted with no warning (unflagged errors): {sil_l} clean, {sil_e} scanned. These are the dangerous ones; they get past the queue unless an exception catches them.",
               "Simulated handwritten fields: {man} % read correctly. Tesseract reads handwriting badly; the system detects letters taller than the document's type and sends them to review.",
               "False alarms on scans: {fp} of {sin} error-free sets raised at least one exception, almost always from a misread number; {dud} of {extra} such exceptions were marked as a doubtful reading.",
               "Sets that went through with no human touch: {stp_l} clean, {stp_e} scanned (only {sin} of 100 sets had no seeded error).",
               "Confidence threshold: {u}, the lowest value with ≤0.5 % errors among auto-accepted fields on the calibration sets.",
               "OCR: {seg} s per page on CPU, local Tesseract 5. No language model was used: extraction is label matching plus validation rules."],
           "how_h": "How it works", "how": [
               "Synthetic dataset: 150 sets from fictitious companies (570 documents), each document randomly in English or Spanish with two layouts; a clean version and a scanned one (rotation, blur, low resolution, noise, JPEG, simulated handwriting). 128 seeded errors of 10 types, listed in verificacion/errores_sembrados.json.",
               "Extraction: Tesseract OCR with word confidence; the document type and language are detected from the labels; each field is found by fuzzy label matching (no fixed coordinates), normalized and validated (number formats, dates dd/mm vs mm/dd, client master data for parties and ports, arithmetic). Confidence per field = lowest word confidence, lowered when a check fails.",
               "Reconciliation: 11 rules across invoice ↔ packing list ↔ B/L ↔ USMCA certification, with tolerances in config/tolerancias.json. Every exception is explained in Spanish and English.",
               "Review: every field below the threshold and every field cited by an exception goes to the queue. Approve, correct or escalate; each decision is logged.",
               "Export: CSV of fields, JSON per set and a pipe-delimited flat file for the broker's system (verificacion/exportacion/)."],
           "campos_h": "Accuracy per field", "campos_c": ("Field", "Clean", "Scanned"),
           "det_h": "Seeded errors caught, by type (evaluation sets)", "det_c": ("Error type", "Rule", "Clean", "Scanned"),
           "tmec_h": "USMCA module: 5 demo products", "tmec_p": "Fictitious manufacturer «Muebles Sierra Gorda (demo)». Example rules (not the text of Annex 4-B), loaded from an editable file. The expected result was worked out by hand before running the engine.",
           "tmec_c": ("Product", "HS", "Expected (by hand)", "Engine", "Match"), "tmec_l": "Try the module",
           "lim_h": "Limits, said plainly", "lim": ["100 % fictitious data and companies; no real documents of third parties were used.", "Not a substitute for a licensed customs broker: it never certifies origin, classifies or issues an opinion.",
                                                    "The documents are generated, so layouts are cleaner than real-world paperwork; a pilot with real documents will give lower numbers.",
                                                    "The demo review screen stores its log in this browser's localStorage. Production needs named accounts and a server-side tamper-evident log.",
                                                    "Stack simplified from the prompt (FastAPI, Next.js, Postgres): Python pipeline plus a static site, so anyone can rerun it."],
           "src_h": "Sources", "files_h": "Files", "biz": "Business offer built on this (N10)",
           "rev_title": "Customs document review queue for forwarders | Jeiperd", "rev_h1": "Human review queue for customs documents (demo)",
           "rev_p": "The 12 highest-risk evaluation sets (scanned). Click a field to highlight it on the document. Approve, correct or escalate: each decision is saved in this browser (who, when, previous value, seconds). Nothing leaves your browser.",
           "rev_revisor": "Reviewer name", "rev_cola": "Queue (by risk)", "rev_exc": "Exceptions", "rev_items": "Fields to review", "rev_metr": "Session metrics (this browser)",
           "rev_m": ("Decisions", "Average review time", "Corrections", "Escalations"), "rev_exp": ("Download log (JSON)", "Download log (CSV)", "Export for the broker (TXT)", "Clear log"),
           "tmec_title": "USMCA origin calculator for exporters (demo) | Jeiperd", "tmec_h1": "USMCA rules of origin calculator (demo, needs a human signature)",
           "tmec_intro": "Change a material's origin or HS code and the result is recomputed. The certification draft with the 9 minimum data elements is only generated after a human signs. Each draft and its bill of materials go into a 5-year file (stored in this browser for the demo).",
           "t_prod": "Product", "t_bom": "Bill of materials", "t_cols": ("Material", "HS", "Origin", "Cost USD"), "t_sug": "Assisted classification (always to be confirmed)",
           "t_res": "Result", "t_vmn": "Non-originating value (VNM)", "t_vt": "RVC, transaction value", "t_cn": "RVC, net cost", "t_firma": "Human signature",
           "t_nombre": "Full name", "t_cargo": "Position", "t_acepto": "I have reviewed the bill of materials and the result with our customs broker, and I sign as the responsible person.",
           "t_btn": "Sign and generate draft", "t_cert": "Certification draft", "t_exp": "5-year file", "t_borrar": "Clear file"},
    "es": {"skip": "Saltar al contenido", "tag": "P7 · Auditoría pre-despacho · demo", "ol": "English", "nav": ("Caso de estudio", "Pantalla de revisión", "Módulo T-MEC"),
           "title": "Auditoría pre-despacho para agentes de carga | Jeiperd",
           "desc": "Demo con código: lee factura, lista de empaque, conocimiento de embarque y certificación T-MEC, los cruza y marca las dudas. Pruebe la revisión.",
           "sello": "NO CERTIFICA ORIGEN · NO CLASIFICA", "h1": "Auditoría pre-despacho de documentos de comercio exterior con aprobación humana",
           "hero": "Pensada para el gerente de operaciones de un forwarder de Miami que mueve carga a República Dominicana y México. El sistema lee factura, lista de empaque, conocimiento de embarque y certificación T-MEC en español o inglés, digitales o escaneados, los cruza y manda cada discrepancia o dato dudoso a una persona antes de que firme el agente aduanal.",
           "cta": "Abrir la pantalla de revisión", "cta2": "Módulo de origen T-MEC",
           "man_h": "Los 150 juegos de documentos (versión escaneada), un cuadro cada uno", "man_l": {"sin_intervencion": "sin intervención", "a_revision": "a revisión (lectura dudosa o falsa alarma)",
                                                                                                  "error_detectado": "error sembrado detectado", "error_no_detectado": "error sembrado no detectado", "calibracion": "juego de calibración (no se puntúa)"},
           "cifra": [("limpio", "precisión por campo, limpios"), ("escaneado", "precisión por campo, escaneados"), ("det", "errores sembrados detectados, escaneados"), ("rev", "campos de baja confianza enviados a revisión")],
           "res_h": "Resultados frente a las metas", "res_p": "Medido en los 100 juegos de evaluación (S051-S150); los juegos S001-S050 solo se usaron para fijar el umbral de confianza. El script de la página copia las cifras de verificacion/pipeline.json.",
           "cols": ("Métrica", "Meta", "Limpios", "Escaneados", "¿Cumple?"), "si": "sí", "no": "no",
           "m": ["Precisión por campo", "Errores sembrados detectados", "Campos de baja confianza enviados a revisión humana"],
           "extra_h": "Lo que las metas no enseñan", "extra": [
               "Campos mal leídos que se aceptaron solos sin aviso (errores no marcados): {sil_l} en limpios, {sil_e} en escaneados. Son los peligrosos: pasan la cola salvo que una excepción los atrape.",
               "Campos manuscritos simulados: {man} % leídos bien. Tesseract lee mal la letra a mano; el sistema detecta letras más altas que las del documento y las manda a revisión.",
               "Falsas alarmas en escaneados: {fp} de {sin} juegos sin error sembrado levantaron al menos una excepción, casi siempre por un número mal leído; {dud} de esas {extra} excepciones iban marcadas como lectura dudosa.",
               "Juegos que pasaron sin tocar: {stp_l} limpios, {stp_e} escaneados (solo {sin} de 100 juegos no tenían error sembrado).",
               "Umbral de confianza: {u}, el valor más bajo con ≤0,5 % de errores entre los campos aceptados solos en los juegos de calibración.",
               "OCR: {seg} s por página en CPU, Tesseract 5 local. No se usó ningún modelo de lenguaje: la extracción es búsqueda de etiquetas más reglas de validación."],
           "how_h": "Cómo funciona", "how": [
               "Dataset sintético: 150 juegos de empresas ficticias (570 documentos), cada documento en inglés o español al azar y con dos plantillas; una versión limpia y otra escaneada (rotación, desenfoque, baja resolución, ruido, JPEG, letra a mano simulada). 128 errores sembrados de 10 tipos, listados en verificacion/errores_sembrados.json.",
               "Extracción: OCR Tesseract con confianza por palabra; el tipo de documento y el idioma se detectan por las etiquetas; cada campo se busca por coincidencia difusa de etiqueta (sin coordenadas fijas), se normaliza y se valida (formatos numéricos, fechas dd/mm frente a mm/dd, maestro de partes y puertos del cliente, aritmética). Confianza por campo = la menor de sus palabras, rebajada si falla una validación.",
               "Conciliación: 11 reglas entre factura ↔ lista de empaque ↔ B/L ↔ certificación T-MEC, con tolerancias en config/tolerancias.json. Cada excepción se explica en español e inglés.",
               "Revisión: todo campo bajo el umbral y todo campo citado por una excepción va a la cola. Aprobar, corregir o escalar; cada decisión queda registrada.",
               "Exportación: CSV de campos, JSON por juego y archivo plano delimitado por «|» para el sistema del agente (verificacion/exportacion/)."],
           "campos_h": "Precisión por campo", "campos_c": ("Campo", "Limpios", "Escaneados"),
           "det_h": "Errores sembrados detectados, por tipo (juegos de evaluación)", "det_c": ("Tipo de error", "Regla", "Limpios", "Escaneados"),
           "tmec_h": "Módulo T-MEC: 5 productos de demostración", "tmec_p": "Fabricante ficticio «Muebles Sierra Gorda (demo)». Reglas de ejemplo (no el texto del Anexo 4-B), cargadas desde un archivo editable. El resultado esperado se calculó a mano antes de correr el motor.",
           "tmec_c": ("Producto", "HS", "Esperado (a mano)", "Motor", "Coincide"), "tmec_l": "Probar el módulo",
           "lim_h": "Límites, dichos claro", "lim": ["Datos y empresas 100 % ficticios; no se usaron documentos reales de terceros.", "No sustituye a un agente aduanal licenciado: nunca certifica origen, ni clasifica, ni da dictamen.",
                                                    "Los documentos son generados: su formato es más limpio que el papeleo real; un piloto con documentos reales dará cifras más bajas.",
                                                    "La pantalla de revisión de la demo guarda su registro en el localStorage de este navegador. En producción hacen falta cuentas nominales y un registro inalterable en el servidor.",
                                                    "Stack simplificado frente al prompt (FastAPI, Next.js, Postgres): pipeline en Python más un sitio estático, para que cualquiera lo pueda volver a correr."],
           "src_h": "Fuentes", "files_h": "Archivos", "biz": "Oferta de negocio basada en esto (N10)",
           "rev_title": "Cola de revisión de documentos aduaneros | Jeiperd", "rev_h1": "Cola de revisión humana de documentos aduaneros (demo)",
           "rev_p": "Los 12 juegos de evaluación (escaneados) con más riesgo. Pulse un campo para resaltarlo en el documento. Apruebe, corrija o escale: cada decisión se guarda en este navegador (quién, cuándo, valor anterior, segundos). Nada sale de su navegador.",
           "rev_revisor": "Nombre de quien revisa", "rev_cola": "Cola (por riesgo)", "rev_exc": "Excepciones", "rev_items": "Campos a revisar", "rev_metr": "Métricas de la sesión (este navegador)",
           "rev_m": ("Decisiones", "Tiempo medio de revisión", "Correcciones", "Escalados"), "rev_exp": ("Descargar registro (JSON)", "Descargar registro (CSV)", "Exportar para el agente (TXT)", "Borrar registro"),
           "tmec_title": "Calculadora de origen T-MEC para exportadores | Jeiperd", "tmec_h1": "Calculadora de reglas de origen T-MEC (demo, requiere firma humana)",
           "tmec_intro": "Cambie el origen o la fracción de un insumo y el resultado se recalcula. El borrador de certificación con los 9 elementos mínimos solo se genera tras la firma de una persona. Cada borrador y su lista de materiales entran en un expediente de 5 años (guardado en este navegador para la demo).",
           "t_prod": "Producto", "t_bom": "Lista de materiales", "t_cols": ("Insumo", "HS", "Origen", "Costo USD"), "t_sug": "Clasificación asistida (siempre a confirmar)",
           "t_res": "Resultado", "t_vmn": "Valor de materiales no originarios (VMN)", "t_vt": "VCR, valor de transacción", "t_cn": "VCR, costo neto", "t_firma": "Firma humana",
           "t_nombre": "Nombre completo", "t_cargo": "Cargo", "t_acepto": "Revisé la lista de materiales y el resultado con nuestro agente aduanal y firmo como responsable.",
           "t_btn": "Firmar y generar borrador", "t_cert": "Borrador de certificación", "t_exp": "Expediente de 5 años", "t_borrar": "Borrar expediente"},
}
TXT_REV = {
    "en": {"docs": {"factura": "Invoice", "empaque": "Packing list", "bl": "B/L", "certificacion": "USMCA cert."}, "linea": "line", "riesgo": "risk", "excepciones": "exceptions", "pendientes": "pending",
           "escaneado": "scanned", "conf": "confidence", "leido": "Read", "nuevo_valor": "New value", "motivos": {"baja_confianza": "low confidence", "excepcion": "cited by an exception"},
           "acciones": {"aprobar": "Approve", "corregir": "Correct", "escalar": "Escalate to broker"}, "falta_revisor": "Write the reviewer's name first.", "falta_valor": "Write the corrected value.",
           "estado_listo": "Ready for the broker", "estado_escalado": "Escalated to the broker", "antes": "before", "sin_excepciones": "No exceptions.", "lectura_dudosa": "Involves a low-confidence reading: check the document first.",
           "borrado": "Log cleared."},
    "es": {"docs": {"factura": "Factura", "empaque": "Lista de empaque", "bl": "B/L", "certificacion": "Certif. T-MEC"}, "linea": "línea", "riesgo": "riesgo", "excepciones": "excepciones", "pendientes": "pendientes",
           "escaneado": "escaneado", "conf": "confianza", "leido": "Leído", "nuevo_valor": "Valor nuevo", "motivos": {"baja_confianza": "baja confianza", "excepcion": "citado por una excepción"},
           "acciones": {"aprobar": "Aprobar", "corregir": "Corregir", "escalar": "Escalar al agente"}, "falta_revisor": "Escriba primero el nombre de quien revisa.", "falta_valor": "Escriba el valor corregido.",
           "estado_listo": "Listo para el agente aduanal", "estado_escalado": "Escalado al agente aduanal", "antes": "antes", "sin_excepciones": "Sin excepciones.", "lectura_dudosa": "Incluye una lectura de baja confianza: mire primero el documento.",
           "borrado": "Registro borrado."},
}
TXT_TMEC = {
    "en": {"hs": "HS code", "origen": "Origin", "confirmar": "to be confirmed by a person", "res": {"califica": "Qualifies under the example rule.", "no_califica": "Does not qualify under the example rule.",
           "falta_informacion": "Information is missing to decide."}, "bloquean": "Blocked by:", "faltan": "HS code missing for:", "indeterminados": "Undetermined origin (counts as non-originating, Art. 4.5):",
           "confirma": "A licensed customs broker must confirm it.", "etiquetas": {"califica": "QUALIFIES", "no_califica": "DOES NOT QUALIFY", "falta_informacion": "MISSING INFORMATION"},
           "solo_califica": "A draft is only prepared when the product qualifies under the example rule.", "sin_firma": "No draft without a human signature: name, position and the confirmation box.",
           "exp_vacio": "The file is empty.", "exp_cert": "Certification draft", "exp_bom": "Bill of materials", "hasta": "keep until",
           "elementos": {"estado": "Status", "1_certificador_tipo": "1. Certifier", "2_certificador": "2. Certifier details", "3_exportador": "3. Exporter", "4_productor": "4. Producer", "5_importador": "5. Importer",
                         "6_descripcion_hs": "6. Description and HS", "7_criterio_origen": "7. Origin criterion", "8_periodo": "8. Blanket period", "9_firma_fecha": "9. Signature and date"}},
    "es": {"hs": "Fracción HS", "origen": "Origen", "confirmar": "a confirmar por una persona", "res": {"califica": "Califica según la regla de ejemplo.", "no_califica": "No califica según la regla de ejemplo.",
           "falta_informacion": "Falta información para decidir."}, "bloquean": "Lo impide:", "faltan": "Falta la fracción HS de:", "indeterminados": "Origen no determinado (cuenta como no originario, art. 4.5):",
           "confirma": "Debe confirmarlo un agente aduanal.", "etiquetas": {"califica": "CALIFICA", "no_califica": "NO CALIFICA", "falta_informacion": "FALTA INFORMACIÓN"},
           "solo_califica": "Solo se prepara borrador cuando el producto califica según la regla de ejemplo.", "sin_firma": "Sin firma humana no hay borrador: nombre, cargo y la casilla de confirmación.",
           "exp_vacio": "El expediente está vacío.", "exp_cert": "Borrador de certificación", "exp_bom": "Lista de materiales", "hasta": "conservar hasta",
           "elementos": {"estado": "Estado", "1_certificador_tipo": "1. Certificador", "2_certificador": "2. Datos del certificador", "3_exportador": "3. Exportador", "4_productor": "4. Productor",
                         "5_importador": "5. Importador", "6_descripcion_hs": "6. Descripción y HS", "7_criterio_origen": "7. Criterio de origen", "8_periodo": "8. Periodo general", "9_firma_fecha": "9. Firma y fecha"}},
}
FUENTES = [("USMCA Chapter 4, Rules of Origin (Art. 4.2, 4.5)", "https://ustr.gov/sites/default/files/files/agreements/FTA/USMCA/Text/04-Rules-of-Origin.pdf"),
           ("USMCA Chapter 5 (Annex 5-A, Art. 5.8)", "https://www.trade.gov/sites/default/files/2023-09/us5.pdf"),
           ("CBP · USMCA FAQs (9 minimum data elements)", "https://www.cbp.gov/trade/priority-issues/trade-agreements/free-trade-agreements/USMCA/FAQs"),
           ("FreightWaves · ~8 % of shipping documents with errors", "https://www.freightwaves.com/news/how-shipping-document-automation-drives-profitability"),
           ("Tesseract OCR (Apache-2.0)", "https://github.com/tesseract-ocr/tesseract")]


def head(lang, title, desc, path, alt):
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{URL}{path}">
<link rel="alternate" hreflang="{lang}" href="{URL}{path}"><link rel="alternate" hreflang="{"es" if lang == "en" else "en"}" href="{URL}{alt}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:image" content="{URL}/og.png">
<meta name="theme-color" content="#101b2d"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/site.css"></head>"""


def barra(lang, clave):
    t = T[lang]
    otro = "es" if lang == "en" else "en"
    nav = "".join(f'<a href="{RUTAS[lang][k]}"{" aria-current=\"page\"" if k == clave else ""}>{E(x)}</a>' for k, x in zip(("inicio", "rev", "tmec"), t["nav"]))
    return (f'<a class="skip" href="#main">{t["skip"]}</a><header class="hallmark"><div class="bar"><span class="tag">{t["tag"]}</span><nav aria-label="{"Secciones" if lang == "es" else "Sections"}">{nav}'
            f'<a href="{RUTAS[otro][clave]}" hreflang="{otro}" lang="{otro}">{t["ol"]}</a></nav></div>')


def pie(lang):
    es = lang == "es"
    return (f'<footer class="wrap"><p>Jeremy López · Jeiperd Solutions · {"República Dominicana" if es else "Dominican Republic"} (UTC-4) · <a href="mailto:{MAIL}">{MAIL}</a> · '
            f'<a href="{REPO}">GitHub</a> · <a href="{N10}{"/es/" if es else "/"}">{T[lang]["biz"]}</a></p>'
            f'<p>{"Demo con datos 100 % ficticios. No sustituye a un agente aduanal licenciado." if es else "Demo with 100% fictitious data. Not a substitute for a licensed customs broker."}</p></footer>')


def manifiesto(lang, r):
    t = T[lang]
    celdas = []
    for i, m in enumerate(r["manifiesto_escaneado"]):
        x, y = (i % 15) * 22, (i // 15) * 22
        celdas.append(f'<rect x="{x}" y="{y}" width="19" height="19" rx="2" class="c-{ {"sin_intervencion": "ok", "a_revision": "rev", "error_detectado": "err", "error_no_detectado": "miss", "calibracion": "cal"}[m["estado"]] }"><title>{m["id"]}: {E(t["man_l"][m["estado"]])}</title></rect>')
    cuenta = {}
    for m in r["manifiesto_escaneado"]:
        cuenta[m["estado"]] = cuenta.get(m["estado"], 0) + 1
    etiqueta = "; ".join(f"{cuenta.get(k, 0)} {v}" for k, v in t["man_l"].items())
    ley = "".join(f'<li class="l-{c}">{cuenta.get(k, 0)} · {E(t["man_l"][k])}</li>' for k, c in (("error_detectado", "err"), ("error_no_detectado", "miss"), ("a_revision", "rev"), ("sin_intervencion", "ok"), ("calibracion", "cal")))
    return (f'<div class="manifiesto"><h2>{E(t["man_h"])}</h2><svg viewBox="0 0 328 218" role="img" aria-label="{E(etiqueta)}">{"".join(celdas)}</svg>'
            f'<ul class="leyenda">{ley}</ul></div>')


def inicio(lang):
    t, es, r = T[lang], lang == "es", P()
    L, S = r["extraccion_eval"]["limpio"], r["extraccion_eval"]["escaneado"]
    dl, de = r["deteccion"]["limpio"], r["deteccion"]["escaneado"]
    v = {"limpio": L["precision"], "escaneado": S["precision"], "det": de["eval"]["pct"], "rev": r["revision"]["pct_enviados_a_revision"]}
    cifras = "".join(f'<div class="cifra"><b>{n(v[k], es, " %")}</b><span>{E(x)}</span></div>' for k, x in t["cifra"])
    ok = lambda b: f'<span class="{"bien" if b else "mal"}">{t["si"] if b else t["no"]}</span>'
    filas = [(t["m"][0], "≥ 97 % / ≥ 90 %", n(L["precision"], es, " %"), n(S["precision"], es, " %"), ok(L["precision"] >= 97 and S["precision"] >= 90)),
             (t["m"][1], "≥ 95 %", n(dl["eval"]["pct"], es, " %"), n(de["eval"]["pct"], es, " %"), ok(dl["eval"]["pct"] >= 95 and de["eval"]["pct"] >= 95)),
             (t["m"][2], "100 %", "", n(r["revision"]["pct_enviados_a_revision"], es, " %") + f' ({r["revision"]["en_cola"]}/{r["revision"]["campos_baja_confianza"]})', ok(r["revision"]["pct_enviados_a_revision"] == 100))]
    tabla = "".join(f"<tr><th scope='row'>{E(a)}</th><td>{b}</td><td class='num'>{c}</td><td class='num'>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in filas)
    fx = {"sil_l": f'{L["errores_silenciosos"]} ({n(L["errores_silenciosos_pct"], es, " %")})', "sil_e": f'{S["errores_silenciosos"]} ({n(S["errores_silenciosos_pct"], es, " %")})',
          "man": n(r["manuscritos_simulados"]["precision"], es), "fp": de["fp_juegos_limpios"], "sin": de["juegos_sin_error"], "dud": de["excepciones_sin_error_sembrado_con_lectura_dudosa"],
          "extra": de["excepciones_sin_error_sembrado"], "stp_l": n(dl["stp_pct"], es, " %"), "stp_e": n(de["stp_pct"], es, " %"), "u": n(r["umbral_confianza_calibrado"], es),
          "seg": n(r["tiempos"]["ocr_segundos_por_documento_medio"], es)}
    extra = "".join(f"<li>{E(x.format(**fx))}</li>" for x in t["extra"])
    campos = sorted(set(L["por_campo"]) | set(S["por_campo"]))
    tc = "".join(f'<tr><th scope="row"><code>{c}</code></th><td class="num">{n(L["por_campo"].get(c, {}).get("precision"), es, " %")}</td><td class="num">{n(S["por_campo"].get(c, {}).get("precision"), es, " %")}</td></tr>' for c in campos)
    from predespacho.datos import TIPOS_ERROR
    td = "".join(f'<tr><th scope="row">{E(TIPOS[k][1 if es else 0])}</th><td>{TIPOS_ERROR[k]} · {E(REGLAS_N[TIPOS_ERROR[k]][1 if es else 0])}</td>'
                 f'<td class="num">{dl["eval"]["por_tipo"][k]["detectados"]}/{dl["eval"]["por_tipo"][k]["total"]}</td><td class="num">{de["eval"]["por_tipo"][k]["detectados"]}/{de["eval"]["por_tipo"][k]["total"]}</td></tr>'
                 for k in TIPOS if k in de["eval"]["por_tipo"])
    d = tmec.cargar()
    esp = json.loads((ROOT / "datos" / "tmec" / "esperado.json").read_text(encoding="utf-8"))
    tm = ""
    for p in d["productos"]:
        res = tmec.evaluar(p, d["reglas"])
        tm += (f'<tr><th scope="row">{E(p[lang])}</th><td>{p["hs"]}</td><td>{E(TXT_TMEC[lang]["etiquetas"][esp[p["id"]]["resultado"]])}</td>'
               f'<td>{E(TXT_TMEC[lang]["etiquetas"][res["resultado"]])}</td><td>{ok(res["resultado"] == esp[p["id"]]["resultado"])}</td></tr>')
    fuentes = "".join(f'<li><a href="{u}">{E(x)}</a></li>' for x, u in FUENTES)
    archivos = "".join(f'<li><a href="{REPO}/blob/main/{f}"><code>{f}</code></a></li>' for f in ("verificacion/pipeline.json", "verificacion/errores_sembrados.json", "verificacion/resultados.json",
                                                                                            "verificacion/exportacion/agente.txt", "config/tolerancias.json", "config/reglas_origen_demo.json"))
    alt = RUTAS["es" if lang == "en" else "en"]["inicio"]
    return head(lang, t["title"], t["desc"], RUTAS[lang]["inicio"], alt) + "<body>" + barra(lang, "inicio") + f"""
<div class="hero"><div><h1>{E(t["h1"])}</h1><p>{E(t["hero"])}</p><p class="sello">{t["sello"]}</p>
<p class="acciones"><a class="cta" href="{RUTAS[lang]["rev"]}">{t["cta"]}</a><a class="cta sec" href="{RUTAS[lang]["tmec"]}">{t["cta2"]}</a></p><div class="cifras">{cifras}</div></div>
{manifiesto(lang, r)}</div></header>
<main id="main" class="wrap">
<section aria-labelledby="h-res"><h2 id="h-res">{t["res_h"]}</h2><p class="lead">{E(t["res_p"])}</p>
<div class="tabla"><table><thead><tr>{"".join(f"<th scope='col'>{c}</th>" for c in t["cols"])}</tr></thead><tbody>{tabla}</tbody></table></div>
<h3>{t["extra_h"]}</h3><ul class="pasos">{extra}</ul></section>
<section aria-labelledby="h-how"><h2 id="h-how">{t["how_h"]}</h2><ol class="pasos">{"".join(f"<li>{E(x)}</li>" for x in t["how"])}</ol></section>
<section aria-labelledby="h-det"><h2 id="h-det">{t["det_h"]}</h2><div class="tabla"><table><thead><tr>{"".join(f"<th scope='col'>{c}</th>" for c in t["det_c"])}</tr></thead><tbody>{td}</tbody></table></div>
<details><summary>{t["campos_h"]}</summary><div class="tabla"><table><thead><tr>{"".join(f"<th scope='col'>{c}</th>" for c in t["campos_c"])}</tr></thead><tbody>{tc}</tbody></table></div></details></section>
<section aria-labelledby="h-tmec"><h2 id="h-tmec">{t["tmec_h"]}</h2><p class="lead">{E(t["tmec_p"])}</p>
<div class="tabla"><table><thead><tr>{"".join(f"<th scope='col'>{c}</th>" for c in t["tmec_c"])}</tr></thead><tbody>{tm}</tbody></table></div><p><a class="cta sec" href="{RUTAS[lang]["tmec"]}">{t["tmec_l"]}</a></p></section>
<section aria-labelledby="h-lim"><h2 id="h-lim">{t["lim_h"]}</h2><ul class="pasos">{"".join(f"<li>{E(x)}</li>" for x in t["lim"])}</ul></section>
<section aria-labelledby="h-files"><h2 id="h-files">{t["files_h"]}</h2><ul>{archivos}</ul><h3>{t["src_h"]}</h3><ul>{fuentes}</ul></section>
</main>{pie(lang)}</body></html>"""


def revision(lang):
    t, es, r = T[lang], lang == "es", P()
    crudo = (ROOT / "web" / "cola.json").read_text(encoding="utf-8")
    cola = crudo.replace("</", "<\\/")
    c0 = json.loads(crudo)["items"][0]
    d0 = c0["revisar"][0]["doc"] if c0["revisar"] else next(iter(c0["docs"]))
    alt = RUTAS["es" if lang == "en" else "en"]["rev"]
    m = "".join(f'<div><dt>{E(x)}</dt><dd id="{i}">—</dd></div>' for x, i in zip(t["rev_m"], ("m-decisiones", "m-tiempo", "m-correcciones", "m-escalados")))
    b = "".join(f'<button type="button" class="btn" id="{i}">{E(x)}</button>' for x, i in zip(t["rev_exp"], ("r-exp-json", "r-exp-csv", "r-exp-agente", "r-borrar")))
    return head(lang, t["rev_title"], t["rev_p"], RUTAS[lang]["rev"], alt) + "<body>" + barra(lang, "rev") + f"""
<div class="hero"><div><h1>{E(t["rev_h1"])}</h1><p>{E(t["rev_p"])}</p></div></div></header>
<main id="main" class="wrap">
<div class="fila"><label for="r-revisor">{t["rev_revisor"]}</label><input id="r-revisor" value="demo" autocomplete="name"><span id="r-estado" class="estado" aria-live="polite"></span></div>
<p id="r-aviso" role="status" class="lead"></p>
<div class="rev"><nav aria-label="{E(t["rev_cola"])}"><h2 class="h-peq">{t["rev_cola"]}</h2><ol id="r-cola" class="cola"></ol></nav>
<div><h2 id="r-titulo">—</h2><div id="r-tabs" class="tabs" role="group" aria-label="{"Documentos" if es else "Documents"}"></div>
<div class="visor"><img id="r-img" src="{c0["docs"][d0]["img"]}" alt="{E(c0["id"])}" width="900" height="{c0["docs"][d0]["alto"]}"><svg id="r-svg" aria-hidden="true" preserveAspectRatio="none"></svg></div></div>
<div><h2>{t["rev_exc"]}</h2><ul id="r-exc" class="excs"></ul><h2>{t["rev_items"]}</h2><ul id="r-items" class="items"></ul></div></div>
<section aria-labelledby="h-met"><h2 id="h-met">{t["rev_metr"]}</h2><dl class="metricas">{m}</dl><div class="fila">{b}</div></section>
</main>{pie(lang)}
<script type="application/json" id="datos-cola">{cola}</script>
<script type="application/json" id="textos-revision">{json.dumps(TXT_REV[lang], ensure_ascii=False)}</script>
<script src="/revision.js"></script></body></html>"""


def pagina_tmec(lang):
    t, es = T[lang], lang == "es"
    d = tmec.cargar()
    datos = {"fabricante": d["fabricante"], "domicilio": d["domicilio"], "importador": d["importador"], "productos": d["productos"], "reglas": d["reglas"], "pistas": d["pistas"],
             "paises": [["MX", "MX"], ["US", "US"], ["CA", "CA"], ["CN", "CN"], ["VN", "VN"], ["", "?" + (" (no determinado)" if es else " (undetermined)")]], "textos": TXT_TMEC[lang]}
    opciones = "".join(f'<option value="{p["id"]}">{E(p[lang])} · HS {p["hs"]}</option>' for p in d["productos"])
    alt = RUTAS["es" if lang == "en" else "en"]["tmec"]
    fuentes = "".join(f'<li><a href="{u}">{E(x)}</a></li>' for x, u in FUENTES[:3])
    return head(lang, t["tmec_title"], t["tmec_intro"], RUTAS[lang]["tmec"], alt) + "<body>" + barra(lang, "tmec") + f"""
<div class="hero"><div><h1>{E(t["tmec_h1"])}</h1><p>{E(t["tmec_intro"])}</p><p class="sello">{t["sello"]}</p></div></div></header>
<main id="main" class="wrap"><section aria-labelledby="h-t"><h2 id="h-t">{E(d["fabricante"])}</h2>
<div class="tmec"><div><label for="t-producto">{t["t_prod"]}</label> <select id="t-producto">{opciones}</select><p id="t-regla" class="lead"></p>
<h3>{t["t_bom"]}</h3><div class="tabla"><table><thead><tr>{"".join(f"<th scope='col'>{c}</th>" for c in t["t_cols"])}</tr></thead><tbody id="t-bom"></tbody></table></div>
<h3>{t["t_sug"]}</h3><ul id="t-sugerencias"></ul></div>
<div class="panel"><h3>{t["t_res"]}</h3><p><span id="t-resultado" class="res" aria-live="polite">—</span></p><p id="t-explicacion"></p>
<dl><div><dt>{t["t_vmn"]}</dt><dd id="t-vmn">—</dd></div><div><dt>{t["t_vt"]}</dt><dd id="t-vt">—</dd></div><div><dt>{t["t_cn"]}</dt><dd id="t-cn">—</dd></div></dl>
<form id="t-form-firma" class="firma"><h3>{t["t_firma"]}</h3><label for="t-nombre">{t["t_nombre"]}</label><input id="t-nombre" autocomplete="name"><label for="t-cargo">{t["t_cargo"]}</label><input id="t-cargo" autocomplete="organization-title">
<label class="chk" for="t-acepto"><input type="checkbox" id="t-acepto"> {E(t["t_acepto"])}</label><button class="cta" type="submit" id="t-firmar">{t["t_btn"]}</button></form>
<p id="t-error" class="err" role="alert"></p><h3>{t["t_cert"]}</h3><dl id="t-certificacion"></dl></div></div></section>
<section aria-labelledby="h-exp"><h2 id="h-exp">{t["t_exp"]}</h2><ul id="t-expediente"></ul><button type="button" class="btn" id="t-exp-borrar">{t["t_borrar"]}</button></section>
<section aria-labelledby="h-src"><h2 id="h-src">{t["src_h"]}</h2><ul>{fuentes}</ul></section>
</main>{pie(lang)}<script type="application/json" id="datos-tmec">{json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")}</script><script src="/tmec.js"></script></body></html>"""


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(ROOT / "web" / "fonts", SITE / "fonts")
    shutil.copytree(ROOT / "web" / "cola", SITE / "cola")
    for f in ("site.css", "revision.js", "tmec.js", "favicon.svg", "vercel.json"):
        shutil.copy(ROOT / "web" / f, SITE / f)
    if (ROOT / "web" / "og.png").exists():
        shutil.copy(ROOT / "web" / "og.png", SITE / "og.png")
    paginas = {}
    for lang in ("en", "es"):
        paginas[RUTAS[lang]["inicio"]] = inicio(lang)
        paginas[RUTAS[lang]["rev"]] = revision(lang)
        paginas[RUTAS[lang]["tmec"]] = pagina_tmec(lang)
    paginas["/"] = paginas[RUTAS["en"]["inicio"]]
    paginas["/es/"] = paginas[RUTAS["es"]["inicio"]]
    for ruta, h in paginas.items():
        d = SITE / ruta.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(h, encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n", encoding="utf-8")
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{URL}{p}</loc></url>" for p in paginas if p not in ("/", "/es/")) + "</urlset>\n", encoding="utf-8")
    print("site/ listo:", sum(1 for _ in SITE.rglob("*") if _.is_file()), "archivos")


if __name__ == "__main__":
    main()
    import seo  # SEO: og/twitter/JSON-LD que falten (scripts/seo.py)
    print("SEO completado en", seo.completar(ROOT), "páginas")
