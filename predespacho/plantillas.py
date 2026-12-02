"""Etiquetas de cada tipo de documento en inglés y español, con dos plantillas (A y B) que usan sinónimos distintos.

El renderizador elige una etiqueta según idioma y plantilla; el extractor conoce TODAS (no usa coordenadas fijas):
así se simula que cada proveedor rotula sus documentos a su manera.
"""
from __future__ import annotations

TITULOS = {
    "factura": {"en": ("COMMERCIAL INVOICE", "INVOICE"), "es": ("FACTURA COMERCIAL", "FACTURA")},
    "empaque": {"en": ("PACKING LIST", "PACKING SLIP"), "es": ("LISTA DE EMPAQUE", "LISTA DE EMBALAJE")},
    "bl": {"en": ("BILL OF LADING", "OCEAN BILL OF LADING"), "es": ("CONOCIMIENTO DE EMBARQUE", "CONOCIMIENTO DE EMBARQUE MARITIMO")},
    "certificacion": {"en": ("USMCA CERTIFICATION OF ORIGIN", "CERTIFICATION OF ORIGIN USMCA"), "es": ("CERTIFICACION DE ORIGEN T-MEC", "CERTIFICACION DE ORIGEN T MEC")},
}

# campo -> {idioma: (plantilla A, plantilla B)}
ETIQUETAS = {
    "factura": {
        "numero": {"en": ("Invoice No.", "Invoice Number"), "es": ("Factura No.", "Numero de factura")},
        "fecha": {"en": ("Invoice Date", "Date"), "es": ("Fecha de factura", "Fecha")},
        "exportador": {"en": ("Seller / Exporter", "Exporter"), "es": ("Vendedor / Exportador", "Exportador")},
        "consignatario": {"en": ("Consignee", "Ship To"), "es": ("Consignatario", "Destinatario")},
        "moneda": {"en": ("Currency", "Invoice Currency"), "es": ("Moneda", "Moneda de factura")},
        "incoterm": {"en": ("Incoterm", "Terms of Sale"), "es": ("Incoterm", "Condiciones de venta")},
    },
    "empaque": {
        "factura_ref": {"en": ("Invoice Ref.", "Related Invoice"), "es": ("Ref. factura", "Factura relacionada")},
        "exportador": {"en": ("Shipper / Exporter", "Exporter"), "es": ("Embarcador / Exportador", "Exportador")},
        "consignatario": {"en": ("Consignee", "Deliver To"), "es": ("Consignatario", "Entregar a")},
        "total_bultos": {"en": ("Total packages", "Total cartons"), "es": ("Total de bultos", "Total de cajas")},
        "total_peso_bruto": {"en": ("Total gross weight kg", "Gross weight total kg"), "es": ("Peso bruto total kg", "Total peso bruto kg")},
    },
    "bl": {
        "numero": {"en": ("B/L No.", "Bill of Lading No."), "es": ("B/L No.", "Numero de conocimiento")},
        "embarcador": {"en": ("Shipper", "Shipper / Exporter"), "es": ("Embarcador", "Cargador")},
        "consignatario": {"en": ("Consignee", "Consigned To"), "es": ("Consignatario", "Consignado a")},
        "puerto_carga": {"en": ("Port of Loading", "Loading Port"), "es": ("Puerto de carga", "Puerto de embarque")},
        "puerto_descarga": {"en": ("Port of Discharge", "Discharge Port"), "es": ("Puerto de descarga", "Puerto de destino")},
        "buque": {"en": ("Vessel / Voyage", "Vessel and Voyage"), "es": ("Buque / Viaje", "Buque y viaje")},
        "bultos": {"en": ("Number of Packages", "Packages"), "es": ("Numero de bultos", "Bultos")},
        "peso_bruto": {"en": ("Gross Weight kg", "Total Gross Weight kg"), "es": ("Peso bruto kg", "Peso bruto total kg")},
        "valor_declarado": {"en": ("Declared Value", "Value Declared"), "es": ("Valor declarado", "Valor en aduana declarado")},
    },
    "certificacion": {
        "rol_certificador": {"en": ("1. Certifier Role", "1. Certification By"), "es": ("1. Tipo de certificador", "1. Certifica el")},
        "certificador": {"en": ("2. Certifier", "2. Certifier Name"), "es": ("2. Certificador", "2. Nombre del certificador")},
        "exportador": {"en": ("3. Exporter", "3. Exporter Name"), "es": ("3. Exportador", "3. Nombre del exportador")},
        "productor": {"en": ("4. Producer", "4. Producer Name"), "es": ("4. Productor", "4. Nombre del productor")},
        "importador": {"en": ("5. Importer", "5. Importer Name"), "es": ("5. Importador", "5. Nombre del importador")},
        "periodo": {"en": ("8. Blanket Period", "8. Blanket Period From To"), "es": ("8. Periodo general", "8. Periodo que cubre")},
        "firma": {"en": ("9. Authorized Signature", "9. Signature"), "es": ("9. Firma autorizada", "9. Firma")},
        "fecha_firma": {"en": ("Date Signed", "Signature Date"), "es": ("Fecha de firma", "Fecha")},
    },
}

TOTAL_FACTURA = {"en": ("TOTAL", "Invoice Total"), "es": ("TOTAL", "Total de la factura")}

CABECERAS = {
    "factura": {"en": ("Description", "HS Code", "Qty", "Unit Price", "Amount"), "es": ("Descripcion", "Fraccion HS", "Cant.", "Precio unit.", "Importe")},
    "empaque": {"en": ("Description", "Qty", "Pkgs", "Net kg", "Gross kg"), "es": ("Descripcion", "Cant.", "Bultos", "Neto kg", "Bruto kg")},
    "certificacion": {"en": ("6. Description of Good", "HS Class.", "7. Origin Criterion"), "es": ("6. Descripcion del bien", "Clasif. HS", "7. Criterio de origen")},
}

ROLES = {"exportador": {"en": "Exporter", "es": "Exportador"}, "productor": {"en": "Producer", "es": "Productor"}, "importador": {"en": "Importer", "es": "Importador"}}
UNIDAD = {"en": "PCS", "es": "PZA"}


def etiqueta(doc: str, campo: str, idioma: str, plantilla: str) -> str:
    return ETIQUETAS[doc][campo][idioma][0 if plantilla == "A" else 1]


def numero(x: float, idioma: str, dec: int = 2) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if idioma == "es" else s


def entero(x: int, idioma: str) -> str:
    s = f"{x:,}"
    return s.replace(",", ".") if idioma == "es" else s


def fecha(iso: str, idioma: str) -> str:
    a, m, d = iso.split("-")
    return f"{d}/{m}/{a}" if idioma == "es" else f"{m}/{d}/{a}"
