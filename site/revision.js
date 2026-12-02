// Pantalla de revisión humana (demo estática): cola ordenada por riesgo, documento escaneado a la izquierda con el campo
// resaltado, datos y excepciones a la derecha, y aprobar / corregir / escalar. Cada decisión queda registrada (quién, cuándo,
// valor anterior, valor nuevo, segundos) en localStorage de ESTE navegador. Nada sale del navegador.
"use strict";
(function () {
  const nodo = document.getElementById("datos-cola");
  if (!nodo) return;
  const C = JSON.parse(nodo.textContent);
  const T = JSON.parse(document.getElementById("textos-revision").textContent);
  const lang = document.documentElement.lang === "es" ? "es" : "en";
  const $ = (id) => document.getElementById(id);
  const el = (tag, txt, cls) => { const e = document.createElement(tag); if (txt !== undefined && txt !== null) e.textContent = txt; if (cls) e.className = cls; return e; };
  const SVG = "http://www.w3.org/2000/svg";
  const KEY = "pp07-registro";
  const leer = () => { try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch (e) { return []; } };
  const guardar = () => { try { localStorage.setItem(KEY, JSON.stringify(registro)); } catch (e) { /* sin almacenamiento */ } };
  let registro = leer();
  let actual = null, docActual = null, itemActual = null, desde = performance.now();

  const decision = (jid, doc, ruta) => { for (let i = registro.length - 1; i >= 0; i--) { const r = registro[i]; if (r.juego === jid && r.doc === doc && r.ruta === ruta) return r; } return null; };
  const fmt = (v) => (v === null || v === undefined ? "—" : String(v));
  const nombreCampo = (doc, ruta) => `${T.docs[doc]} · ${ruta.replace(/lineas\[(\d+)\]\./, (m, n) => `${T.linea} ${Number(n) + 1} · `)}`;

  function pintarCola() {
    const ol = $("r-cola");
    ol.replaceChildren();
    for (const it of C.items) {
      const li = el("li");
      const b = el("button", null, "cola-item");
      b.type = "button";
      b.dataset.id = it.id;
      const pend = it.revisar.filter((x) => !decision(it.id, x.doc, x.ruta)).length;
      b.append(el("strong", it.id), el("span", `${T.riesgo} ${it.riesgo}`, "riesgo"), el("span", `${it.excepciones.length} ${T.excepciones} · ${pend} ${T.pendientes}`));
      if (actual && actual.id === it.id) b.setAttribute("aria-current", "true");
      b.addEventListener("click", () => abrir(it.id));
      li.append(b);
      ol.append(li);
    }
  }

  function pintarDocs() {
    const tabs = $("r-tabs");
    tabs.replaceChildren();
    for (const d of Object.keys(actual.docs)) {
      const b = el("button", T.docs[d], "tab");
      b.type = "button";
      b.setAttribute("aria-pressed", String(d === docActual));
      b.addEventListener("click", () => { docActual = d; itemActual = null; pintarDocs(); pintarVisor(); });
      tabs.append(b);
    }
  }

  function pintarVisor() {
    const d = actual.docs[docActual];
    const img = $("r-img");
    img.src = d.img;
    img.alt = `${T.docs[docActual]} ${actual.id} (${T.escaneado})`;
    const svg = $("r-svg");
    svg.setAttribute("viewBox", `0 0 900 ${d.alto}`);
    svg.replaceChildren();
    for (const x of actual.revisar.filter((r) => r.doc === docActual)) {
      const f = d.campos.find((c) => c.ruta === x.ruta);
      if (!f || !f.caja) continue;
      const r = document.createElementNS(SVG, "rect");
      const [cx, cy, w, h] = f.caja;
      r.setAttribute("x", cx - 6); r.setAttribute("y", cy - 6); r.setAttribute("width", w + 12); r.setAttribute("height", h + 12); r.setAttribute("rx", 4);
      r.setAttribute("class", itemActual && itemActual.ruta === x.ruta && itemActual.doc === x.doc ? "caja activa" : "caja");
      svg.append(r);
    }
  }

  function decidir(x, accion, nuevo) {
    const revisor = $("r-revisor").value.trim();
    if (!revisor) { $("r-aviso").textContent = T.falta_revisor; $("r-revisor").focus(); return; }
    const prev = decision(actual.id, x.doc, x.ruta);
    registro.push({ juego: actual.id, doc: x.doc, ruta: x.ruta, accion, valor_anterior: prev && prev.valor_nuevo !== undefined ? prev.valor_nuevo : x.valor,
      valor_nuevo: accion === "corregir" ? nuevo : prev && prev.valor_nuevo !== undefined ? prev.valor_nuevo : x.valor, revisor, cuando: new Date().toISOString(),
      segundos: Math.round((performance.now() - desde) / 100) / 10 });
    desde = performance.now();
    guardar();
    $("r-aviso").textContent = `${T.acciones[accion]}: ${nombreCampo(x.doc, x.ruta)}`;
    pintarItems();
    pintarCola();
    pintarMetricas();
  }

  function pintarItems() {
    const ul = $("r-items");
    ul.replaceChildren();
    actual.revisar.forEach((x, i) => {
      const li = el("li", null, "item");
      const dec = decision(actual.id, x.doc, x.ruta);
      const cab = el("button", null, "item-cab");
      cab.type = "button";
      cab.append(el("span", nombreCampo(x.doc, x.ruta), "item-nom"), el("span", `${T.conf} ${Math.round(x.conf * 100)} %`, x.conf < C.umbral ? "conf baja" : "conf"));
      cab.addEventListener("click", () => { itemActual = x; docActual = x.doc; pintarDocs(); pintarVisor(); desde = performance.now(); });
      const val = el("p", null, "item-val");
      val.append(el("span", `${T.leido}: `), el("code", fmt(dec && dec.valor_nuevo !== undefined ? dec.valor_nuevo : x.valor)));
      const mot = el("p", x.motivos.map((m) => T.motivos[m]).join(" · "), "item-mot");
      const acc = el("div", null, "item-acc");
      const ap = el("button", T.acciones.aprobar, "btn ok"); ap.type = "button"; ap.id = `r-aprobar-${i}`;
      ap.addEventListener("click", () => decidir(x, "aprobar"));
      const inp = el("input"); inp.id = `r-valor-${i}`; inp.setAttribute("aria-label", `${T.nuevo_valor}: ${nombreCampo(x.doc, x.ruta)}`); inp.placeholder = T.nuevo_valor;
      const co = el("button", T.acciones.corregir, "btn"); co.type = "button"; co.id = `r-corregir-${i}`;
      co.addEventListener("click", () => { if (inp.value.trim()) decidir(x, "corregir", inp.value.trim()); else { $("r-aviso").textContent = T.falta_valor; inp.focus(); } });
      const es = el("button", T.acciones.escalar, "btn esc"); es.type = "button"; es.id = `r-escalar-${i}`;
      es.addEventListener("click", () => decidir(x, "escalar"));
      acc.append(ap, inp, co, es);
      li.append(cab, val, mot, acc);
      if (dec) li.append(el("p", `${T.acciones[dec.accion]} · ${dec.revisor} · ${dec.cuando.replace("T", " ").slice(0, 19)} · ${T.antes}: ${fmt(dec.valor_anterior)}`, "item-dec"));
      ul.append(li);
    });
    const pend = actual.revisar.filter((x) => !decision(actual.id, x.doc, x.ruta)).length;
    const esc = actual.revisar.some((x) => { const d = decision(actual.id, x.doc, x.ruta); return d && d.accion === "escalar"; });
    const est = $("r-estado");
    est.textContent = pend ? `${pend} ${T.pendientes}` : esc ? T.estado_escalado : T.estado_listo;
    est.className = pend ? "estado" : esc ? "estado escalado" : "estado listo";
  }

  function abrir(id) {
    actual = C.items.find((i) => i.id === id);
    docActual = actual.revisar.length ? actual.revisar[0].doc : Object.keys(actual.docs)[0];
    itemActual = null;
    desde = performance.now();
    $("r-titulo").textContent = `${actual.id} · ${T.riesgo} ${actual.riesgo}`;
    const ex = $("r-exc");
    ex.replaceChildren();
    if (!actual.excepciones.length) ex.append(el("li", T.sin_excepciones));
    for (const e of actual.excepciones) {
      const li = el("li", null, `exc ${e.severidad}`);
      li.append(el("span", e.regla, "regla"), el("span", e[lang]));
      if (e.lectura_dudosa) li.append(el("span", T.lectura_dudosa, "dudosa"));
      ex.append(li);
    }
    pintarCola();
    pintarDocs();
    pintarVisor();
    pintarItems();
  }

  function pintarMetricas() {
    const n = registro.length;
    const seg = registro.map((r) => r.segundos).filter((s) => typeof s === "number");
    $("m-decisiones").textContent = String(n);
    $("m-tiempo").textContent = seg.length ? `${(seg.reduce((a, b) => a + b, 0) / seg.length).toFixed(1)} s` : "—";
    $("m-correcciones").textContent = String(registro.filter((r) => r.accion === "corregir").length);
    $("m-escalados").textContent = String(registro.filter((r) => r.accion === "escalar").length);
  }

  function descargar(nombre, tipo, texto) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([texto], { type: tipo }));
    a.download = nombre;
    document.body.append(a);
    a.click();
    a.remove();
  }
  const csv = (v) => `"${String(v === null || v === undefined ? "" : v).replace(/"/g, '""')}"`;
  $("r-exp-json").addEventListener("click", () => descargar("registro-revision.json", "application/json", JSON.stringify(registro, null, 1)));
  $("r-exp-csv").addEventListener("click", () => {
    const cols = ["juego", "doc", "ruta", "accion", "valor_anterior", "valor_nuevo", "revisor", "cuando", "segundos"];
    descargar("registro-revision.csv", "text/csv", [cols.join(","), ...registro.map((r) => cols.map((c) => csv(r[c])).join(","))].join("\n"));
  });
  $("r-exp-agente").addEventListener("click", () => {
    // Formato plano para el sistema del agente: un campo por línea con el valor final tras la revisión
    const lineas = ["juego|documento|campo|valor_final|estado"];
    for (const it of C.items) for (const [doc, d] of Object.entries(it.docs)) for (const f of d.campos) {
      const dec = decision(it.id, doc, f.ruta);
      const enRev = it.revisar.some((x) => x.doc === doc && x.ruta === f.ruta);
      lineas.push([it.id, doc, f.ruta, fmt(dec && dec.valor_nuevo !== undefined ? dec.valor_nuevo : f.valor), dec ? dec.accion.toUpperCase() : enRev ? "PENDIENTE" : "AUTO"].join("|"));
    }
    descargar("para-agente.txt", "text/plain", lineas.join("\n"));
  });
  $("r-borrar").addEventListener("click", () => { registro = []; guardar(); if (actual) abrir(actual.id); pintarMetricas(); $("r-aviso").textContent = T.borrado; });
  abrir(C.items[0].id);
  pintarMetricas();
})();
