---
title: "Auditoría pre-despacho para agentes de carga | Jeiperd"
description: "Demo con código: lee factura, lista de empaque, conocimiento de embarque y certificación T-MEC, los cruza y marca las dudas. Pruebe la revisión."
url: "https://pp07-auditoria-predespacho.vercel.app/es/auditoria-predespacho/"
lang: "es"
updated: "2026-12-04"
---

## Resultados frente a las metas

Medido en los 100 juegos de evaluación (S051-S150); los juegos S001-S050 solo se usaron para fijar el umbral de confianza. El script de la página copia las cifras de verificacion/pipeline.json.

| Métrica | Meta | Limpios | Escaneados | ¿Cumple? |
| Precisión por campo | ≥ 97 % / ≥ 90 % | 99,6 % | 96,9 % | sí |
| Errores sembrados detectados | ≥ 95 % | 100 % | 98,9 % | sí |
| Campos de baja confianza enviados a revisión humana | 100 % |  | 100 % (464/464) | sí |

### Lo que las metas no enseñan

- Campos mal leídos que se aceptaron solos sin aviso (errores no marcados): 2 (0 %) en limpios, 21 (0,4 %) en escaneados. Son los peligrosos: pasan la cola salvo que una excepción los atrape.
- Campos manuscritos simulados: 50,9 % leídos bien. Tesseract lee mal la letra a mano; el sistema detecta letras más altas que las del documento y las manda a revisión.
- Falsas alarmas en escaneados: 20 de 31 juegos sin error sembrado levantaron al menos una excepción, casi siempre por un número mal leído; 80 de esas 91 excepciones iban marcadas como lectura dudosa.
- Juegos que pasaron sin tocar: 21 % limpios, 2 % escaneados (solo 31 de 100 juegos no tenían error sembrado).
- Umbral de confianza: 0,61, el valor más bajo con ≤0,5 % de errores entre los campos aceptados solos en los juegos de calibración.
- OCR: 1,83 s por página en CPU, Tesseract 5 local. No se usó ningún modelo de lenguaje: la extracción es búsqueda de etiquetas más reglas de validación.

## Cómo funciona

- Dataset sintético: 150 juegos de empresas ficticias (570 documentos), cada documento en inglés o español al azar y con dos plantillas; una versión limpia y otra escaneada (rotación, desenfoque, baja resolución, ruido, JPEG, letra a mano simulada). 128 errores sembrados de 10 tipos, listados en verificacion/errores_sembrados.json.
- Extracción: OCR Tesseract con confianza por palabra; el tipo de documento y el idioma se detectan por las etiquetas; cada campo se busca por coincidencia difusa de etiqueta (sin coordenadas fijas), se normaliza y se valida (formatos numéricos, fechas dd/mm frente a mm/dd, maestro de partes y puertos del cliente, aritmética). Confianza por campo = la menor de sus palabras, rebajada si falla una validación.
- Conciliación: 11 reglas entre factura ↔ lista de empaque ↔ B/L ↔ certificación T-MEC, con tolerancias en config/tolerancias.json. Cada excepción se explica en español e inglés.
- Revisión: todo campo bajo el umbral y todo campo citado por una excepción va a la cola. Aprobar, corregir o escalar; cada decisión queda registrada.
- Exportación: CSV de campos, JSON por juego y archivo plano delimitado por «|» para el sistema del agente (verificacion/exportacion/).

## Errores sembrados detectados, por tipo (juegos de evaluación)

| Tipo de error | Regla | Limpios | Escaneados |
| cantidad que no cuadra | R01 · Cantidades | 13/13 | 13/13 |
| peso distinto | R02 · Pesos | 13/13 | 13/13 |
| bultos distintos | R03 · Bultos | 7/7 | 6/7 |
| fracción HS incoherente | R04 · Clasificación HS | 8/8 | 8/8 |
| consignatario distinto | R05 · Partes | 11/11 | 11/11 |
| moneda distinta | R06 · Moneda | 14/14 | 14/14 |
| total que no suma | R07 · Valores | 4/4 | 4/4 |
| descripción distinta | R08 · Descripciones | 9/9 | 9/9 |
| falta la firma T-MEC | R09 · Elementos mínimos T-MEC | 5/5 | 5/5 |
| periodo general > 12 meses | R10 · Periodo general T-MEC | 6/6 | 6/6 |

### Precisión por campo

| Campo | Limpios | Escaneados |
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
| `certificacion.firma` | 100 % | 68,8 % |
| `certificacion.importador` | 100 % | 100 % |
| `certificacion.lineas.criterio` | 100 % | 89,4 % |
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
| `empaque.lineas.peso_neto` | 100 % | 95,5 % |
| `empaque.total_bultos` | 100 % | 88 % |
| `empaque.total_peso_bruto` | 100 % | 79 % |
| `factura.consignatario` | 100 % | 100 % |
| `factura.exportador` | 100 % | 99 % |
| `factura.fecha` | 100 % | 100 % |
| `factura.incoterm` | 100 % | 100 % |
| `factura.lineas.cantidad` | 100 % | 99,5 % |
| `factura.lineas.descripcion` | 100 % | 100 % |
| `factura.lineas.hs` | 100 % | 100 % |
| `factura.lineas.importe` | 100 % | 100 % |
| `factura.lineas.precio` | 100 % | 100 % |
| `factura.moneda` | 100 % | 100 % |
| `factura.numero` | 100 % | 100 % |
| `factura.total` | 100 % | 100 % |

## Módulo T-MEC: 5 productos de demostración

Fabricante ficticio «Muebles Sierra Gorda (demo)». Reglas de ejemplo (no el texto del Anexo 4-B), cargadas desde un archivo editable. El resultado esperado se calculó a mano antes de correr el motor.

| Producto | HS | Esperado (a mano) | Motor | Coincide |
| Silla de comedor de pino | 9401.69 | CALIFICA | CALIFICA | sí |
| Mesa de comedor de madera | 9403.60 | NO CALIFICA | NO CALIFICA | sí |
| Sofá tapizado de tres plazas | 9401.61 | CALIFICA | CALIFICA | sí |
| Alacena de cocina de madera | 9403.40 | FALTA INFORMACIÓN | FALTA INFORMACIÓN | sí |
| Escritorio de oficina | 9403.30 | NO CALIFICA | NO CALIFICA | sí |

[Probar el módulo](https://pp07-auditoria-predespacho.vercel.app/es/origen-tmec/)

## Límites, dichos claro

- Datos y empresas 100 % ficticios; no se usaron documentos reales de terceros.
- No sustituye a un agente aduanal licenciado: nunca certifica origen, ni clasifica, ni da dictamen.
- Los documentos son generados: su formato es más limpio que el papeleo real; un piloto con documentos reales dará cifras más bajas.
- La pantalla de revisión de la demo guarda su registro en el localStorage de este navegador. En producción hacen falta cuentas nominales y un registro inalterable en el servidor.
- Stack simplificado frente al prompt (FastAPI, Next.js, Postgres): pipeline en Python más un sitio estático, para que cualquiera lo pueda volver a correr.

## Archivos

- [`verificacion/pipeline.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/pipeline.json)
- [`verificacion/errores_sembrados.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/errores_sembrados.json)
- [`verificacion/resultados.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/resultados.json)
- [`verificacion/exportacion/agente.txt`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/verificacion/exportacion/agente.txt)
- [`config/tolerancias.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/config/tolerancias.json)
- [`config/reglas_origen_demo.json`](https://github.com/lopezyjeremy321-gif/pp07-auditoria-predespacho/blob/main/config/reglas_origen_demo.json)

### Fuentes

- [USMCA Chapter 4, Rules of Origin (Art. 4.2, 4.5)](https://ustr.gov/sites/default/files/files/agreements/FTA/USMCA/Text/04-Rules-of-Origin.pdf)
- [USMCA Chapter 5 (Annex 5-A, Art. 5.8)](https://www.trade.gov/sites/default/files/2023-09/us5.pdf)
- [CBP · USMCA FAQs (9 minimum data elements)](https://www.cbp.gov/trade/priority-issues/trade-agreements/free-trade-agreements/USMCA/FAQs)
- [FreightWaves · ~8 % of shipping documents with errors](https://www.freightwaves.com/news/how-shipping-document-automation-drives-profitability)
- [Tesseract OCR (Apache-2.0)](https://github.com/tesseract-ocr/tesseract)

## Preguntas frecuentes

### ¿La auditoría pre-despacho reemplaza a mi agente aduanal licenciado?

No. Nunca certifica origen, ni clasifica, ni da dictamen: cruza los documentos y manda cada discrepancia o dato dudoso a una persona antes de que firme el agente aduanal.

### ¿Qué documentos de embarque cruza y en qué idiomas?

Factura, lista de empaque, conocimiento de embarque y certificación T-MEC, en español o inglés, digitales o escaneados. Aplica 11 reglas de conciliación entre ellos y cada excepción se explica en español e inglés.

### ¿Qué tan preciso es el OCR con facturas y conocimientos de embarque escaneados?

En 100 juegos sintéticos de evaluación leyó bien el 96,9 % de los campos escaneados y el 99,6 % de los limpios, y detectó el 98,9 % de los errores sembrados en escaneados. Los documentos son generados, así que un piloto con documentos reales dará cifras más bajas.

### ¿Qué pasa si un campo viene escrito a mano o no se lee bien?

Va a la cola de revisión humana, como todo campo bajo el umbral de confianza o citado por una excepción, para aprobarlo, corregirlo o escalarlo, y cada decisión queda registrada. La letra a mano simulada solo se leyó bien en el 50,9 % de los casos.

### ¿Usa un modelo de lenguaje para leer los documentos aduanales?

No se usó ningún modelo de lenguaje. La extracción es OCR Tesseract 5 local más búsqueda difusa de etiquetas y reglas de validación, a unos 1,83 s por página en CPU.

### ¿Qué exporta para el sistema de mi agente aduanal?

Un CSV de campos, un JSON por juego de documentos y un archivo plano delimitado por «|» para el sistema del agente.

### ¿Qué es una auditoría de documentos pre-despacho para un forwarder?

Es comprobar que factura comercial, lista de empaque, conocimiento de embarque y certificación de origen cuadran entre sí antes de que el agente aduanal presente el pedimento. Esta demo automatiza ese cruce y manda cada duda a una persona.

### ¿El código de esta demo de OCR para documentos aduanales es de código abierto?

Sí. El repositorio está en GitHub con licencia MIT e incluye el generador de datos, el pipeline de OCR, las reglas de conciliación y el sitio.

### ¿Los embarques de la demo son documentos reales de clientes?

No. Son 150 juegos ficticios (570 documentos) de empresas inventadas marcadas «(demo)»; no se usaron documentos reales de terceros.

### ¿Por qué probar el OCR aduanal con documentos sintéticos y no con papeles reales?

Porque se conoce de antemano el valor real de cada campo y cada error sembrado, así que la precisión se mide con exactitud. Las imágenes se regeneran idénticas con una semilla fija y cualquiera puede repetir las cifras.

### ¿Qué tipos de errores se sembraron en los documentos de prueba?

128 errores de 10 tipos: cantidades, pesos, bultos, fracción HS incoherente, consignatario distinto, moneda distinta, total que no suma, descripción distinta, falta de firma T-MEC y periodo general de más de 12 meses.

### ¿Qué error sembrado se le escapó a la auditoría en los escaneados?

Uno de los siete de «bultos distintos», así que detectó 89 de 90 errores sembrados en escaneados. En los archivos limpios detectó los 90.

### ¿Qué es un error no marcado en el OCR de documentos y cuántos tuvo la demo?

Un campo mal leído que se acepta sin revisión. Hubo 2 en limpios (0,04 %) y 21 en escaneados (0,4 %); son los peligrosos, porque solo se atrapan si una regla de conciliación los cita.

### ¿Cuántas falsas alarmas levanta la auditoría con documentos escaneados?

20 de los 31 juegos escaneados sin error sembrado levantaron al menos una excepción, casi siempre por un peso o unos bultos mal leídos; 80 de esas 91 iban marcadas como lectura dudosa. En limpios no hubo ninguna.

### ¿Cómo se eligió el umbral de confianza del OCR?

Es 0,61, el valor más bajo que dejó en 0,5 % o menos los errores entre los campos aceptados solos, fijado solo con los juegos de calibración S001 a S050.

### ¿Por qué se separan los juegos de calibración de los de evaluación?

Elegir el umbral con los mismos datos con que se mide inflaría los resultados. Por eso S001 a S050 solo fijan el umbral y todas las cifras publicadas salen de S051 a S150.

### ¿Cómo se calcula la confianza de cada campo extraído?

Cada campo toma la confianza más baja de sus palabras, y baja más si falla una validación, como el formato de un número, una fecha o la aritmética.

### ¿La extracción depende de plantillas fijas o de coordenadas de campos?

No. Cada campo se busca por coincidencia difusa de su etiqueta, sin coordenadas fijas, y el dataset usa dos plantillas de etiquetas por tipo de documento para probarlo.

### ¿Cómo detecta el tipo de documento y el idioma de cada página?

Por las etiquetas que lee: las palabras de la página indican si es factura, lista de empaque, conocimiento de embarque o certificación T-MEC, y si está en inglés o en español.

### ¿Qué campos lee peor el OCR en los documentos escaneados?

La firma de la certificación T-MEC (68,8 %), el peso bruto total de la lista de empaque (79 %), el peso bruto del B/L (80 %) y sus bultos (83 %). Casi todos los demás campos quedaron en o cerca del 100 %.

### ¿Cómo nota el sistema la letra a mano en un formulario aduanal impreso?

Si una palabra de un campo es al menos un 30 % más alta que la letra del documento, se trata como probable manuscrito y el campo va a revisión.

### ¿Qué defectos de imagen se simularon en las versiones escaneadas?

Rotación, desenfoque, baja resolución, ruido, compresión JPEG y campos a mano con una fuente manuscrita. Cada documento existe en versión limpia y escaneada.

### ¿Qué pasa cuando no se puede leer una fila de la tabla de la lista de empaque?

Se convierte en una fila vacía con confianza 0 en lugar de saltarse. Saltarla desalineaba todas las filas siguientes respecto a la factura.

### ¿Qué es Tesseract y por qué se usó para documentos aduanales?

Tesseract es un motor de OCR de código abierto con licencia Apache-2.0. La versión 5 corre en local con datos de inglés y español, así que los documentos se leen sin un servicio en la nube.

### ¿Puedo ejecutar la demo de auditoría pre-despacho en mi computadora?

Sí. Instale los requisitos de Python y Tesseract 5 con inglés y español, genere el dataset, ejecute el script de procesamiento y construya el sitio; el README trae los comandos y el OCR tarda unos 4 minutos con 10 procesos.

### ¿Qué permite hacer la pantalla de revisión humana de la demo?

Carga los 12 juegos escaneados de evaluación con más riesgo. Pulsa un campo para resaltarlo en el documento y lo aprueba, corrige o escala; cada decisión queda registrada con quién, cuándo, valor anterior y segundos.

### ¿La demo de revisión envía lo que escribo a un servidor?

No. Las decisiones se guardan en el localStorage de su navegador y nada sale de él; puede descargar el registro en JSON o CSV, o borrarlo.

### ¿Qué hace el módulo de origen T-MEC de esta demo?

Carga una lista de materiales, sugiere fracciones HS para confirmar, aplica reglas de origen de ejemplo y explica el resultado. El borrador de certificación solo se genera después de que firma una persona.

### ¿Qué diferencia hay entre el método de valor de transacción y el de costo neto para el VCR del T-MEC?

Los dos restan el valor de materiales no originarios y dividen, uno entre el valor de transacción y otro entre el costo neto (art. 4.5 del T-MEC). Las reglas de ejemplo usan 60 % y 50 %, pero el umbral real depende de la regla de cada producto.

### ¿Qué significa una regla de origen por cambio de partida arancelaria?

Que cada material no originario debe clasificarse en una partida de cuatro dígitos distinta a la del bien terminado. En la demo, un tablero de fuera de la región en la misma partida 9403 rompe esa regla.

### ¿Las reglas de origen de la demo son el texto oficial del Anexo 4-B del T-MEC?

No. Son reglas de ejemplo en un archivo editable, con las fórmulas del art. 4.5 y umbrales habituales, y hay que revisarlas con un agente aduanal antes de cualquier uso real.

### ¿Qué muebles se probaron en el módulo T-MEC y coincidió el motor con el cálculo a mano?

Cinco productos ficticios: la silla de pino y el sofá califican, la mesa de madera y el escritorio no, y a la alacena le falta información. El motor coincidió con el cálculo a mano en los cinco.

### ¿Por qué un resultado de origen T-MEC puede decir «falta información» en vez de sí o no?

Porque el motor no adivina. En la alacena de la demo, los herrajes de China no tienen fracción HS en la lista de materiales, así que no se puede saber si cambian de partida.

### ¿Qué pasa con un insumo sin origen documentado en un cálculo T-MEC?

Cuenta como no originario. En el escritorio de la demo, un laminado sin origen documentado deja el contenido regional bajo el umbral; si se documenta como mexicano, el VCR por valor de transacción subiría al 96,7 %.

### ¿Cuáles son los nueve elementos mínimos de la certificación de origen T-MEC?

Rol de quien certifica, nombre de quien certifica, exportador, productor, importador, descripción y fracción HS de los bienes, criterio de origen, periodo general y firma autorizada con fecha, según el Anexo 5-A. La regla R09 marca cualquiera ausente o ilegible.

### ¿Por qué el módulo T-MEC no genera la certificación sin una firma?

Porque una persona tiene que hacerse responsable del origen. El borrador con los nueve elementos solo se genera tras la firma, y lo comprueban una prueba automática y una prueba en el navegador.

### ¿Cuánto tiempo hay que conservar los registros de origen del T-MEC?

El art. 5.8 del T-MEC pide conservarlos al menos cinco años, así que el módulo guarda cada borrador y su lista de materiales con fecha de conservación a cinco años. Confirme sus obligaciones con su agente aduanal.

### ¿Qué es el periodo general (blanket) del T-MEC y qué revisa la regla R10?

Una certificación general cubre varios embarques de bienes idénticos durante un periodo de hasta 12 meses. R10 levanta una excepción si el periodo de la certificación es más largo.

### ¿Cuáles son las 11 reglas de conciliación R00 a R10?

Referencia de factura, cantidades, pesos, bultos, clasificación HS, partes, moneda, valores, descripciones, elementos mínimos T-MEC y periodo general T-MEC.

### ¿Qué tolerancias permite la demo para pesos y bultos?

Los pesos pueden diferir un 2 % con un mínimo de 5 kg, y cantidades y bultos deben coincidir exactamente. Son valores de demostración en un archivo editable; los reales los fija el agente aduanal.

### ¿Cómo maneja los nombres de empresa que pierden los acentos en el OCR?

Los nombres y puertos se normalizan contra el maestro del cliente y se comparan sin acentos ni mayúsculas, así que una lectura como «Rio» por «Río» no levanta una falsa discrepancia de consignatario.

### ¿Cómo revisa la auditoría las fracciones HS de la factura?

La regla R04 compara la fracción de la factura con la de la certificación T-MEC y con la descripción del producto, y sugiere una fracción que confirma el agente aduanal. Es una revisión asistida, no una clasificación.

### ¿Por qué el campo de criterio de origen solo acepta de la A a la D?

Porque el criterio de origen del T-MEC es una sola letra. Cuando el OCR lee la C como «el» o «cl», se corrige a C, pero el campo va igualmente a revisión.

### ¿Un OCR de escritura a mano o un modelo local de IA podría mejorar los resultados?

Está en pendientes: un OCR de escritura a mano o un modelo local para subir el acierto de unos 50 % en letra a mano, siempre con la misma cola de revisión humana.

### ¿Con qué tecnología está hecha la demo de pre-despacho?

Un pipeline en Python más un sitio estático con JavaScript, sin FastAPI, Next.js ni Postgres, para que cualquiera lo pueda volver a correr. La revisión y el expediente usan el almacenamiento del navegador.

### ¿Qué muestra la cuadrícula de 150 cuadros del caso de estudio?

Un cuadro por juego escaneado: 68 errores sembrados detectados, 1 no detectado, 29 a revisión por lectura dudosa o falsa alarma, 2 sin intervención y 50 juegos de calibración que no se puntúan.

### ¿La página del caso es accesible en móvil y en modo oscuro?

Sí. axe encontró 0 violaciones en 6 páginas en modo claro y oscuro, y a 390 px de ancho no hay scroll horizontal.

### ¿Dónde puedo comprobar las cifras en bruto del caso de estudio?

En los archivos del repositorio verificacion/pipeline.json, resultados.json y errores_sembrados.json; el script de la página copia de ahí sus cifras.

### ¿Qué tan frecuentes son los errores en los documentos de embarque?

La página cita una estimación de FreightWaves de cerca del 8 % de documentos de embarque con errores. Es una cifra externa; esta demo solo mide su propio dataset sintético.

### ¿Quién hizo el caso de estudio de auditoría pre-despacho?

Jeremy López, de Jeiperd Solutions, en República Dominicana (UTC-4). Se le puede escribir por correo o WhatsApp desde el pie de la página.
