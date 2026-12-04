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

### ¿Para quién está pensado el servicio de auditoría de documentos pre-despacho?

Para el gerente de operaciones de un forwarder de Miami que mueve carga a República Dominicana y México y, con el módulo T-MEC, para la gerente de exportaciones de una fábrica que tiene que sustentar el origen.

### ¿Cómo contrato la auditoría pre-despacho como servicio para mi agencia de carga?

La página enlaza a la oferta de negocio basada en esta demo. Antes de empezar se acuerda una propuesta escrita con alcance, plazo y precio; si la página y la propuesta no coinciden, vale la propuesta.

### ¿En qué moneda se cotiza y quién procesa el pago?

Los precios están en dólares estadounidenses y son de partida. Los pagos en línea los procesa Creem como comerciante registrado, y también se aplican sus condiciones de compra.

### ¿Puedo cancelar el proyecto y recuperar lo pagado?

Si cancela antes de empezar, se devuelve lo pagado menos las comisiones del procesador; una vez empezado, se cobra el trabajo hecho hasta ese día. Los planes mensuales se cancelan con 30 días de aviso.

### ¿Qué pasa con las facturas y conocimientos de embarque de mis clientes al terminar?

Se usan solo para el trabajo acordado, no se publican ni se guardan en repositorios públicos, y se borran a los 30 días de terminar salvo que pida otra cosa por escrito.

### ¿De quién es la configuración de la auditoría una vez entregada?

Al pagar por completo, los entregables hechos para usted pasan a ser suyos. Jeiperd Solutions conserva sus herramientas y métodos, y el código abierto mantiene su licencia MIT.

### ¿Puedo hacer un piloto con mis propios documentos de embarque reales?

Es el siguiente paso previsto: documentos reales de un cliente, anonimizados y solo con un acuerdo firmado. Hay que esperar cifras más bajas que con el dataset sintético.

### ¿Voy a obtener el mismo 96,9 % de precisión con los documentos de mi empresa?

Probablemente no. Los documentos de la demo son generados y más limpios que los reales, así que un piloto con sus archivos dará cifras más bajas; por eso cada campo dudoso va a una persona.

### ¿Quién decide las tolerancias de mi operación, por ejemplo cuántos kilos de diferencia se aceptan?

Están en una configuración editable por cliente. Los valores de la demo son de muestra; los reales se fijan con el agente aduanal.

### ¿Qué tengo que entregar para empezar?

Información correcta y los accesos acordados a tiempo, documentos de muestra con un acuerdo firmado y su maestro de partes y puertos para poder cruzar los nombres. Los retrasos en esos puntos mueven los plazos.

### ¿Por qué la auditoría necesita mi lista de embarcadores, consignatarios y puertos?

Porque los nombres y puertos se normalizan contra ese maestro. El OCR a veces pierde acentos o letras, y comparar con su catálogo evita falsas discrepancias.

### ¿Tengo que cambiar el sistema de mi agente aduanal para usar lo que exporta?

No necesariamente. Genera un archivo plano delimitado por «|» pensado para el sistema del agente, más CSV y JSON; si su sistema lo importa tal cual hay que comprobarlo en un piloto.

### Mi proveedor manda la factura en inglés y los documentos del consignatario vienen en español. ¿Es un problema?

No. El idioma de cada documento se detecta por sus etiquetas, y los juegos de prueba mezclaban al azar documentos en inglés y en español dentro del mismo embarque.

### ¿Mis escaneos tienen que estar perfectamente derechos y nítidos?

No. Las páginas se enderezan antes de leerlas, pero un escaneo torcido, borroso o de baja resolución baja la confianza de sus campos, y esos campos van a revisión en lugar de aceptarse.

### ¿Qué ve mi equipo al revisar un embarque?

Una cola ordenada por riesgo, el documento con el campo dudoso resaltado, las excepciones explicadas en español e inglés y tres botones: aprobar, corregir o escalar.

### ¿Qué diferencia hay entre una excepción y un campo de baja confianza?

Una excepción es una discrepancia entre documentos que detecta una regla de conciliación; un campo de baja confianza es uno que el OCR no está seguro de haber leído bien. Los dos van a la cola de revisión.

### ¿Las excepciones tienen niveles de gravedad?

Sí, cada excepción va marcada como alta o media. Por ejemplo, una cantidad o un consignatario distintos son de gravedad alta, y una lista de empaque que cita otra factura es media.

### ¿Queda registrada cada decisión del revisor para tener trazabilidad?

Sí: quién decidió, cuándo, el valor anterior y los segundos que tardó. La demo lo guarda en el navegador; en producción hace falta un registro inalterable en un servidor.

### ¿Pueden revisar varias personas de mi equipo con su propia cuenta?

En la demo no: solo pide el nombre de quien revisa. Las cuentas nominales son parte de lo que necesita una versión de producción, junto con un servidor y una base de datos cifrada por cliente.

### ¿Cómo sé si la auditoría de verdad le ahorra tiempo a mi equipo?

La pantalla de revisión mide decisiones, tiempo medio de revisión, correcciones y escalados por sesión, y el pipeline informa cuántos embarques pasaron sin que nadie los tocara.

### ¿Qué significa escalar un campo en la cola de revisión?

En vez de aprobarlo o corregirlo, quien revisa lo marca para alguien con más autoridad, como el agente aduanal. El escalado queda registrado como cualquier otra decisión.

### ¿Qué pasa si la cantidad de la factura no cuadra con la lista de empaque?

La regla R01 levanta una excepción de gravedad alta con la línea y las dos cantidades, explicada en español e inglés, y los dos campos van a la cola de revisión.

### El peso bruto del conocimiento de embarque difiere unos kilos de la lista de empaque. ¿Lo marca?

Solo si supera la tolerancia. En la configuración de la demo es un 2 % con un mínimo de 5 kg; por encima, la regla R02 levanta una excepción con los dos pesos.

### ¿Qué pasa si la lista de empaque cita otro número de factura?

La regla R00 levanta una excepción de gravedad media que dice qué factura cita la lista de empaque y cuál es la factura recibida.

### ¿Detecta un consignatario con otro nombre en el conocimiento de embarque?

Sí. La regla R05 compara exportador y consignatario entre documentos y levanta una excepción de gravedad alta cuando uno difiere de la factura.

### ¿Y si la factura está en dólares pero el valor del conocimiento de embarque viene en otra moneda?

La regla R06 levanta una excepción de gravedad alta que muestra la moneda de la factura y la del valor del B/L.

### ¿Revisa que los importes de las líneas de la factura sumen el total?

Sí. La regla R07 marca cuando la suma de importes no coincide con el total de la factura y cuando el valor declarado en el B/L difiere de ese total.

### ¿Qué pasa si la factura tiene más líneas que la lista de empaque?

La regla R08 levanta una excepción de gravedad alta con el número de líneas de cada documento, y también marca las líneas cuya descripción no coincide.

### ¿Marca una certificación T-MEC a la que le falta la firma?

Sí. La regla R09 revisa los nueve elementos mínimos y levanta una excepción por cualquiera que falte o no se lea, firma incluida.

### ¿Exige certificación T-MEC en los embarques a República Dominicana?

No. Las reglas T-MEC solo se aplican cuando hay una certificación, y las rutas de EE. UU. a República Dominicana de los datos de prueba no la llevan.

### Mis proveedores de EE. UU. escriben las fechas mes/día. ¿Las confunde con día/mes?

Las fechas se validan contra esa ambigüedad, y una fecha que no pasa la validación baja la confianza del campo para que una persona la revise antes de aceptarla.

### ¿Una fábrica de muebles en México puede usar el módulo T-MEC para revisar un producto?

Sí, como apoyo de revisión: carga la lista de materiales, confirma las fracciones sugeridas y obtiene un resultado explicado. La decisión la toman quien firma la certificación y el agente aduanal.

### ¿Qué datos necesita el módulo T-MEC de mi lista de materiales?

Un CSV con la fracción HS, el país de origen y el costo en dólares de cada insumo. Un insumo sin fracción o sin origen documentado no puede contar como originario.

### ¿Qué pasa si cambio de proveedor y cambia el origen de un insumo?

Cambie el origen o la fracción del insumo en el módulo y el resultado, el valor de materiales no originarios y el VCR se recalculan al momento.

### ¿Dónde se guarda el expediente T-MEC de cinco años?

En la demo se guarda en el navegador. Una versión de producción lo guardaría en un servidor con una base de datos cifrada por cliente.

### ¿En qué zona horaria e idiomas se trabaja?

Jeiperd Solutions trabaja desde República Dominicana (UTC-4), en español e inglés, por correo o WhatsApp.

### ¿Es una plataforma en línea lista para entrar y usar hoy?

No. Es una demo funcional con un sitio estático. Una versión de producción todavía necesita servidor, cuentas nominales, registro de decisiones inalterable y una base de datos cifrada por cliente.

### ¿Los documentos de mis clientes se envían a un servicio de IA de terceros?

No. El OCR corre en local con Tesseract y no interviene ningún modelo de lenguaje, así que los documentos no salen de la máquina que los procesa.

### ¿La auditoría puede reemplazar a mi auxiliar de documentación?

No. Decide qué necesita la mirada de una persona; con los datos escaneados de prueba solo el 2 % de los embarques pasó sin intervención, así que una persona sigue revisando la mayoría.

### ¿Lee guías aéreas u otros documentos de comercio exterior?

Solo se construyeron y midieron cuatro tipos: factura comercial, lista de empaque, conocimiento de embarque y certificación T-MEC. Cualquier otro necesitaría nuevos esquemas de extracción y pruebas.

### ¿Sirve para rutas distintas de Miami a República Dominicana y México?

Se construyó y probó con esas rutas. Las comprobaciones comparan los documentos entre sí, pero otras rutas no se han medido.

### ¿Esto asegura que mi embarque pase la aduana sin problemas?

No. Detecta discrepancias antes de que firme el agente, pero no promete el resultado del despacho, y nada del sitio es asesoría legal ni fiscal.

### ¿Cuál es el límite de responsabilidad si algo sale mal?

En la medida que lo permita la ley, la responsabilidad total se limita a lo que pagó por el servicio en los 3 meses anteriores al reclamo y no cubre daños indirectos como ventas perdidas.

### ¿Qué ley rige los términos del servicio?

Los términos se rigen por las leyes de la República Dominicana, y los trabajos ya acordados siguen con los términos vigentes al firmar.

### ¿Este sitio me rastrea con cookies?

No. El sitio no usa cookies; las visitas se cuentan de forma agregada con Vercel Web Analytics, y las herramientas de la demo funcionan en su navegador sin enviar lo que escribe.

### ¿Puedo probar la pantalla de revisión antes de contactar a nadie?

Sí. La demo de revisión abre con 12 embarques escaneados de alto riesgo y puede aprobar, corregir o escalar campos al momento, sin registrarse.

### ¿Por qué una persona debe aprobar los documentos antes de que firme el agente aduanal?

Porque el agente firma y responde por el despacho. El sistema solo señala discrepancias y lecturas dudosas, y una persona decide cada una antes de que los papeles lleguen al agente.

### ¿Puedo descargar el registro de revisión para mis archivos?

Sí. La pantalla de revisión exporta el registro en JSON o CSV y los datos aprobados en un TXT para el agente.

### ¿Mi equipo tendrá que revisar cada campo de cada documento?

No. Solo van a la cola los campos bajo el umbral de confianza o citados por una excepción; el resto se acepta solo, y ahí es donde aparecieron los errores no marcados del 0,4 % en escaneados.

### ¿El OCR necesita una GPU o equipo especial?

No. Corre en una CPU normal con Tesseract local, a unos 1,8 segundos por página.
