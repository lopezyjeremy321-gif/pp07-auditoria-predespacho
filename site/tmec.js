// Módulo T-MEC en el navegador: misma lógica que predespacho/tmec.py (un test las compara con node).
// Reglas de EJEMPLO; no es asesoría aduanal. El borrador de certificación solo se genera con firma humana.
// El expediente se guarda en localStorage de este navegador (demo).
"use strict";
const TMEC = {
  r1(x) { return Math.floor(x * 10 + 0.5) / 10; },
  mismo(nivel, a, b) {
    const n = nivel === "capitulo" ? 2 : nivel === "partida" ? 4 : 6;
    return a.replace(/\./g, "").slice(0, n) === b.replace(/\./g, "").slice(0, n);
  },
  evaluar(producto, reglas, materiales) {
    const mats = materiales || producto.materiales;
    const regla = reglas.reglas[producto.hs];
    if (!regla) return { resultado: "falta_informacion", motivo: "sin_regla", regla: null, vmn: null, vcr_vt: null, vcr_cn: null, ctc: null, vcr: null, bloquean: [], faltan: [], indeterminados: [] };
    const tmec = new Set(reglas.paises_tmec);
    const noOrig = mats.map((m, i) => i).filter((i) => !tmec.has(mats[i].origen));
    const indeterminados = noOrig.filter((i) => !mats[i].origen);
    const vmn = Math.floor(noOrig.reduce((s, i) => s + mats[i].costo, 0) * 100 + 0.5) / 100;
    let ctc = null, vcr = null, bloquean = [], faltan = [];
    if (regla.tipo.includes("CTC")) {
      faltan = noOrig.filter((i) => !mats[i].hs);
      bloquean = noOrig.filter((i) => mats[i].hs && TMEC.mismo(regla.nivel, mats[i].hs, producto.hs));
      ctc = bloquean.length ? false : faltan.length ? null : true;
    }
    let vt = null, cn = null;
    if (regla.tipo.includes("VCR")) {
      vt = producto.vt ? TMEC.r1(((producto.vt - vmn) / producto.vt) * 100) : null;
      cn = producto.cn ? TMEC.r1(((producto.cn - vmn) / producto.cn) * 100) : null;
      const oks = [[vt, regla.vt], [cn, regla.cn]].filter(([v, u]) => v !== null && u !== undefined && u !== null);
      vcr = oks.length ? oks.some(([v, u]) => v >= u) : null;
    }
    const t = regla.tipo;
    let ok;
    if (t === "CTC") ok = ctc;
    else if (t === "VCR") ok = vcr;
    else if (t === "CTC+VCR") ok = ctc === false || vcr === false ? false : ctc === null || vcr === null ? null : true;
    else ok = ctc === true || vcr === true ? true : ctc === null || vcr === null ? null : false;
    if (ok) bloquean = [];
    return { resultado: ok ? "califica" : ok === null ? "falta_informacion" : "no_califica", regla: t, vmn, vcr_vt: vt, vcr_cn: cn, ctc, vcr, bloquean, faltan, indeterminados };
  },
  borrador(datos, producto, resultado, firma) {
    if (resultado.resultado !== "califica") throw new Error("no_califica");
    if (!firma || !String(firma.nombre || "").trim() || !String(firma.cargo || "").trim() || firma.acepto !== true || !firma.fecha) throw new Error("sin_firma");
    return {
      estado: "BORRADOR (demo): no es dictamen ni certificación válida hasta que el certificador la revise con su agente aduanal",
      "1_certificador_tipo": "productor",
      "2_certificador": `${firma.nombre.trim()}, ${firma.cargo.trim()} · ${datos.fabricante} · ${datos.domicilio}`,
      "3_exportador": datos.fabricante, "4_productor": datos.fabricante, "5_importador": datos.importador,
      "6_descripcion_hs": `${producto.es} / ${producto.en} · HS ${producto.hs}`,
      "7_criterio_origen": "por confirmar por el certificador (art. 4.2)", "8_periodo": firma.periodo || "",
      "9_firma_fecha": `${firma.nombre.trim()} · ${firma.fecha}`,
    };
  },
  conservarHasta(fechaIso, anios = 5) {
    const [y, m, d] = fechaIso.split("-").map(Number);
    const dd = m === 2 && d === 29 ? 28 : d;
    return `${String(y + anios).padStart(4, "0")}-${String(m).padStart(2, "0")}-${String(dd).padStart(2, "0")}`;
  },
  sinAcentos(s) { return s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase(); },
  sugerirHs(texto, pistas) {
    const palabras = new Set(TMEC.sinAcentos(texto).replace(/[,()]/g, " ").split(/\s+/).filter(Boolean));
    return pistas.filter((p) => p.palabras.some((x) => palabras.has(TMEC.sinAcentos(x)))).map((p) => ({ hs: p.hs, es: p.es, en: p.en, confirmar: true }));
  },
};
if (typeof module !== "undefined") module.exports = TMEC;

if (typeof document !== "undefined" && document.getElementById("datos-tmec")) {
  const D = JSON.parse(document.getElementById("datos-tmec").textContent);
  const lang = document.documentElement.lang === "es" ? "es" : "en";
  const T = D.textos;
  const $ = (id) => document.getElementById(id);
  const KEY = "pp07-expediente";
  const leerExp = () => { try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch (e) { return []; } };
  const guardarExp = (x) => { try { localStorage.setItem(KEY, JSON.stringify(x)); } catch (e) { /* sin almacenamiento: la demo sigue */ } };
  let exp = leerExp();
  let mats = [];
  const prod = () => D.productos.find((p) => p.id === $("t-producto").value);
  const hoy = () => new Date().toISOString().slice(0, 10);
  const el = (tag, txt, cls) => { const e = document.createElement(tag); if (txt !== undefined) e.textContent = txt; if (cls) e.className = cls; return e; };

  function pintarBom() {
    const p = prod();
    mats = p.materiales.map((m) => ({ ...m }));
    const tb = $("t-bom");
    tb.replaceChildren();
    mats.forEach((m, i) => {
      const tr = el("tr");
      tr.append(el("td", m[lang]));
      const tdHs = el("td");
      const hs = el("input");
      hs.value = m.hs; hs.id = `t-hs-${i}`; hs.setAttribute("aria-label", `${T.hs}: ${m[lang]}`); hs.inputMode = "decimal"; hs.size = 8;
      hs.addEventListener("input", () => { mats[i].hs = hs.value.trim(); evaluarYpintar(); });
      tdHs.append(hs);
      const tdO = el("td");
      const sel = el("select");
      sel.id = `t-origen-${i}`; sel.setAttribute("aria-label", `${T.origen}: ${m[lang]}`);
      for (const [v, n] of D.paises) { const o = el("option", n); o.value = v; if (v === m.origen) o.selected = true; sel.append(o); }
      sel.addEventListener("change", () => { mats[i].origen = sel.value; evaluarYpintar(); });
      tdO.append(sel);
      tr.append(tdHs, tdO, el("td", m.costo.toFixed(2), "num"));
      tb.append(tr);
    });
    const reg = D.reglas.reglas[p.hs];
    $("t-regla").textContent = `HS ${p.hs} · ${reg ? reg[lang] : "—"} · VT ${p.vt.toFixed(2)} · CN ${p.cn.toFixed(2)}`;
    const sug = $("t-sugerencias");
    sug.replaceChildren();
    for (const s of TMEC.sugerirHs(p.es + " " + p.en, D.pistas)) sug.append(el("li", `${s.hs} · ${s[lang]} (${T.confirmar})`));
    evaluarYpintar();
  }

  function explicar(p, r) {
    const nom = (i) => mats[i][lang];
    let t = T.res[r.resultado];
    if (r.bloquean.length) t += ` ${T.bloquean} ${r.bloquean.map(nom).join(", ")}.`;
    if (r.faltan.length) t += ` ${T.faltan} ${r.faltan.map(nom).join(", ")}.`;
    if (r.indeterminados.length) t += ` ${T.indeterminados} ${r.indeterminados.map(nom).join(", ")}.`;
    return t + " " + T.confirma;
  }

  let ultimo = null;
  function evaluarYpintar() {
    const p = prod();
    const r = TMEC.evaluar(p, D.reglas, mats);
    ultimo = r;
    const out = $("t-resultado");
    out.textContent = T.etiquetas[r.resultado];
    out.className = `res res-${r.resultado}`;
    $("t-explicacion").textContent = explicar(p, r);
    $("t-vmn").textContent = r.vmn === null ? "—" : r.vmn.toFixed(2);
    $("t-vt").textContent = r.vcr_vt === null ? "—" : `${r.vcr_vt} %`;
    $("t-cn").textContent = r.vcr_cn === null ? "—" : `${r.vcr_cn} %`;
    $("t-firmar").disabled = r.resultado !== "califica";
    $("t-certificacion").replaceChildren();
    $("t-error").textContent = r.resultado === "califica" ? "" : T.solo_califica;
  }

  function pintarExp() {
    const ul = $("t-expediente");
    ul.replaceChildren();
    if (!exp.length) ul.append(el("li", T.exp_vacio));
    for (const e of exp) ul.append(el("li", `${e.fecha} · ${e.tipo} · ${e.descripcion} · ${T.hasta} ${e.conservar_hasta}`));
  }

  $("t-producto").addEventListener("change", pintarBom);
  $("t-form-firma").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const p = prod();
    const firma = { nombre: $("t-nombre").value, cargo: $("t-cargo").value, acepto: $("t-acepto").checked, fecha: hoy() };
    const dl = $("t-certificacion");
    dl.replaceChildren();
    try {
      const c = TMEC.borrador(D, p, ultimo, firma);
      for (const [k, v] of Object.entries(c)) { const d = el("div"); d.append(el("dt", T.elementos[k] || k), el("dd", v)); dl.append(d); }
      $("t-error").textContent = "";
      const f = hoy();
      exp.unshift({ tipo: T.exp_cert, descripcion: `${p[lang]} · HS ${p.hs} · ${firma.nombre.trim()}`, fecha: f, conservar_hasta: TMEC.conservarHasta(f) });
      exp.unshift({ tipo: T.exp_bom, descripcion: `${p[lang]} · ${mats.map((m) => `${m[lang]} ${m.origen || "?"}`).join("; ")}`, fecha: f, conservar_hasta: TMEC.conservarHasta(f) });
      guardarExp(exp);
      pintarExp();
    } catch (e) {
      $("t-error").textContent = e.message === "sin_firma" ? T.sin_firma : T.solo_califica;
    }
  });
  $("t-exp-borrar").addEventListener("click", () => { exp = []; guardarExp(exp); pintarExp(); });
  pintarBom();
  pintarExp();
}
