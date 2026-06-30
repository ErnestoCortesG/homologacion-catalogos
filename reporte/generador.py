import base64
import json
from io import BytesIO
from pathlib import Path

import pandas as pd
from jinja2 import Template

from revision.analisis import _COLORES_CATEGORIA, _CATEGORIA_ORDEN


_ETIQUETAS = {
    "EXISTENTE":      "Coincidencia exacta",
    "ANIO_NUEVO":     "Año nuevo",
    "VERSION_NUEVA":  "Version nueva",
    "SUBMARCA_NUEVA": "Submarca nueva",
    "MARCA_NUEVA":    "Marca nueva",
}

_COLORES_HEX = {
    "EXISTENTE":      "#28a745",
    "ANIO_NUEVO":     "#17a2b8",
    "VERSION_NUEVA":  "#ffc107",
    "SUBMARCA_NUEVA": "#fd7e14",
    "MARCA_NUEVA":    "#dc3545",
}

_TEMPLATE_HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ titulo }}</title>
  <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
  <style>
    *, *::before, *::after { box-sizing: border-box; }
    body { font-family: 'Segoe UI', sans-serif; background: #f4f6f9; margin: 0; padding: 0; color: #333; }
    header { background: #1a3a5c; color: white; padding: 20px 36px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
    header h1 { margin: 0; font-size: 1.5rem; }
    header p  { margin: 4px 0 0; opacity: .7; font-size: .85rem; }
    .btn-excel { display: inline-flex; align-items: center; gap: 8px; background: #217346; color: white; padding: 9px 18px; border-radius: 6px; text-decoration: none; font-size: .85rem; font-weight: 600; white-space: nowrap; }
    .btn-excel:hover { background: #185c38; }
    .container { max-width: 1400px; margin: 0 auto; padding: 24px 36px; }

    /* ── Filtros ── */
    .filtros-bar { background: white; border-radius: 10px; padding: 16px 20px; box-shadow: 0 2px 6px rgba(0,0,0,.08); margin-bottom: 24px; display: flex; flex-wrap: wrap; gap: 14px; align-items: flex-end; }
    .filtro-grupo { display: flex; flex-direction: column; gap: 4px; min-width: 140px; }
    .filtro-grupo label { font-size: .72rem; font-weight: 700; color: #666; text-transform: uppercase; letter-spacing: .04em; }
    .filtro-grupo select { border: 1px solid #cdd5df; border-radius: 6px; padding: 7px 10px; font-size: .82rem; background: #fafbfc; color: #333; outline: none; }
    .filtro-grupo select:focus { border-color: #1a3a5c; }
    .btn-limpiar { background: #e9edf2; border: none; border-radius: 6px; padding: 8px 16px; font-size: .82rem; cursor: pointer; color: #1a3a5c; font-weight: 600; align-self: flex-end; }
    .btn-limpiar:hover { background: #d1d9e0; }
    .filtro-activo-badge { font-size: .75rem; background: #1a3a5c; color: white; padding: 3px 10px; border-radius: 12px; align-self: flex-end; display: none; }

    /* ── KPIs ── */
    .section-title { font-size: 1rem; font-weight: 700; color: #1a3a5c; margin: 28px 0 14px; border-left: 4px solid #1a3a5c; padding-left: 10px; }
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px; margin-bottom: 20px; }
    .kpi { background: white; border-radius: 10px; padding: 16px 20px; box-shadow: 0 2px 6px rgba(0,0,0,.08); }
    .kpi .valor { font-size: 1.8rem; font-weight: 700; color: #1a3a5c; }
    .kpi .etiqueta { font-size: .75rem; color: #888; margin-top: 3px; }

    /* ── Bloques de novedad ── */
    .novedad-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 20px; }
    .novedad-kpi { border-radius: 10px; padding: 14px 16px; color: white; box-shadow: 0 2px 6px rgba(0,0,0,.15); cursor: pointer; transition: transform .15s, box-shadow .15s; border: 3px solid transparent; }
    .novedad-kpi:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,.2); }
    .novedad-kpi.activo { border-color: rgba(255,255,255,.9); box-shadow: 0 0 0 3px rgba(0,0,0,.35); }
    .novedad-kpi .nval { font-size: 1.6rem; font-weight: 700; }
    .novedad-kpi .nlbl { font-size: .72rem; opacity: .9; margin-top: 2px; }
    .novedad-kpi .npct { font-size: .75rem; opacity: .75; }

    /* ── Charts ── */
    .chart-grid   { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }
    .chart-grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px; margin-bottom: 20px; }
    .chart-box { background: white; border-radius: 10px; padding: 18px 20px; box-shadow: 0 2px 6px rgba(0,0,0,.08); }
    .chart-box.full { grid-column: 1 / -1; }
    .chart-box h2 { font-size: .9rem; color: #1a3a5c; margin: 0 0 10px; font-weight: 700; }

    /* ── Tabla ── */
    .tbl-wrap { overflow-x: auto; max-height: 420px; overflow-y: auto; }
    table { width: 100%; border-collapse: collapse; font-size: .8rem; }
    thead th { background: #1a3a5c; color: white; padding: 9px 11px; text-align: left; white-space: nowrap; position: sticky; top: 0; z-index: 2; }
    tbody tr:nth-child(even) { background: #f0f4f8; }
    tbody tr:hover { background: #e3eaf3; }
    tbody td { padding: 8px 11px; border-bottom: 1px solid #e0e6ed; white-space: nowrap; }
    .badge { display: inline-block; padding: 2px 9px; border-radius: 11px; font-size: .72rem; font-weight: 700; }
    .EXISTENTE      { background: #d4edda; color: #155724; }
    .ANIO_NUEVO     { background: #d1ecf1; color: #0c5460; }
    .VERSION_NUEVA  { background: #fff3cd; color: #856404; }
    .SUBMARCA_NUEVA { background: #ffe0b2; color: #bf360c; }
    .MARCA_NUEVA    { background: #f8d7da; color: #721c24; }
    .paginacion { display: flex; gap: 8px; align-items: center; margin-top: 10px; font-size: .8rem; }
    .paginacion button { border: 1px solid #cdd5df; background: white; border-radius: 5px; padding: 4px 12px; cursor: pointer; }
    .paginacion button:disabled { opacity: .4; cursor: default; }
    .paginacion span { color: #666; }
    .nota { font-size: .72rem; color: #aaa; margin-top: 8px; }
    footer { text-align: center; padding: 18px; font-size: .72rem; color: #aaa; }
    @media (max-width: 900px) {
      .chart-grid, .chart-grid-3 { grid-template-columns: 1fr; }
      .chart-box.full { grid-column: 1; }
    }
  </style>
</head>
<body>

<header>
  <div>
    <h1>{{ titulo }}</h1>
    <p>Generado el {{ fecha }}</p>
  </div>
  <a class="btn-excel"
     href="data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{{ excel_b64 }}"
     download="catalogo_homologado.xlsx">&#8659; Descargar Excel</a>
</header>

<div class="container">

  <!-- ── Filtros ── -->
  <div class="filtros-bar">
    <div class="filtro-grupo"><label>Aseguradora</label><select id="f-ase"><option value="">Todas</option></select></div>
    <div class="filtro-grupo"><label>Tipo de novedad</label><select id="f-cat"><option value="">Todas</option></select></div>
    <div class="filtro-grupo"><label>Marca</label><select id="f-marca"><option value="">Todas</option></select></div>
    <div class="filtro-grupo"><label>Submarca</label><select id="f-sub"><option value="">Todas</option></select></div>
    <div class="filtro-grupo"><label>Año</label><select id="f-anio"><option value="">Todos</option></select></div>
    <button class="btn-limpiar" onclick="limpiarFiltros()">✕ Limpiar filtros</button>
    <span class="filtro-activo-badge" id="badge-filtro">Filtro activo</span>
  </div>

  <!-- ── KPIs ── -->
  <div class="section-title">Resumen</div>
  <div class="kpi-grid">
    <div class="kpi"><div class="valor">{{ kpis.total_base }}</div><div class="etiqueta">Registros en catálogo base</div></div>
    <div class="kpi"><div class="valor">{{ kpis.total_ase }}</div><div class="etiqueta">Registros de aseguradoras</div></div>
    <div class="kpi"><div class="valor">{{ kpis.coincidencias }}</div><div class="etiqueta">Coincidencias exactas</div></div>
    <div class="kpi"><div class="valor">{{ kpis.pct_base_cubierta }}%</div><div class="etiqueta">% base cubierta</div></div>
    <div class="kpi"><div class="valor" id="kpi-nuevos">{{ kpis.total_nuevos }}</div><div class="etiqueta">Registros nuevos</div></div>
  </div>

  <!-- ── Bloques de novedad ── -->
  <div class="section-title">Nuevos registros por tipo <span style="font-size:.75rem;font-weight:400;color:#888">(haz clic para filtrar)</span></div>
  <div class="novedad-grid" id="novedad-grid"></div>

  <!-- ── Visión general (todo client-side) ── -->
  <div class="section-title">Visión general</div>
  <div class="chart-grid">
    <div class="chart-box">
      <h2>Distribución de registros por tipo</h2>
      <div id="chart-pie" style="min-height:300px"></div>
    </div>
    <div class="chart-box">
      <h2>Cobertura del catálogo base por aseguradora</h2>
      <div id="chart-cobertura" style="min-height:300px"></div>
    </div>
    <div class="chart-box full">
      <h2>Composición de registros nuevos por aseguradora</h2>
      <div id="chart-nuevos-ase" style="min-height:300px"></div>
    </div>
  </div>

  <!-- ── Análisis de nuevos (dinámico) ── -->
  <div class="section-title">Análisis de nuevos registros <span style="font-size:.75rem;font-weight:400;color:#888">(reactivo a filtros)</span></div>
  <div class="chart-grid-3">
    <div class="chart-box"><h2>Top 15 marcas</h2><div id="chart-marcas" style="min-height:320px"></div></div>
    <div class="chart-box"><h2>Distribución por año</h2><div id="chart-anio" style="min-height:320px"></div></div>
    <div class="chart-box"><h2>Top submarcas</h2><div id="chart-sub" style="min-height:320px"></div></div>
  </div>
  <div class="chart-box" id="box-drilldown" style="display:none; margin-bottom:20px;">
    <h2 id="drilldown-title">Desglose por tipo</h2>
    <div id="chart-drilldown" style="min-height:260px"></div>
  </div>

  <!-- ── Tabla de detalle ── -->
  <div class="section-title">Detalle de registros nuevos</div>
  <div class="chart-box">
    <div class="tbl-wrap">
      <table>
        <thead><tr><th>Aseguradora</th><th>Tipo</th><th>Marca</th><th>Submarca</th><th>Versión</th><th>Año</th></tr></thead>
        <tbody id="tbl-body"></tbody>
      </table>
    </div>
    <div class="paginacion">
      <button id="btn-prev" onclick="cambiarPag(-1)">&#8592;</button>
      <span id="pag-info"></span>
      <button id="btn-next" onclick="cambiarPag(1)">&#8594;</button>
    </div>
    <p class="nota">El Excel descargable contiene todos los registros completos.</p>
  </div>

  <!-- ── Tabla resumen por aseguradora ── -->
  <div class="section-title">Resumen por aseguradora</div>
  <div class="chart-box">
    <div class="tbl-wrap">
      <table>
        <thead><tr>
          <th>Aseguradora</th><th>Registros ase.</th><th>Base</th>
          <th>Coincidencias</th><th>% base cubierta</th>
          <th>Año nuevo</th><th>Version nueva</th><th>Submarca nueva</th><th>Marca nueva</th>
        </tr></thead>
        <tbody>
          {% for r in resumen %}
          <tr>
            <td>{{ r['Aseguradora'] }}</td>
            <td>{{ r['Registros aseguradora'] }}</td>
            <td>{{ r['Registros base'] }}</td>
            <td>{{ r['Coincidencias exactas'] }}</td>
            <td>{{ r['% base cubierta'] }}%</td>
            <td>{{ r['Año nuevo'] }}</td>
            <td>{{ r['Version nueva'] }}</td>
            <td>{{ r['Submarca nueva'] }}</td>
            <td>{{ r['Marca nueva'] }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>

</div>
<footer>Homologacion de Catalogos &mdash; Grupo Click Seguros y Fianzas</footer>

<script>
// ── Datos embebidos ──────────────────────────────────────────────────────────
const DATA_NUEVOS  = {{ data_nuevos_json | safe }};
const DATA_RESUMEN = {{ data_resumen_json | safe }};
const COLORES      = {{ colores_json | safe }};
const ETIQUETAS    = {{ etiquetas_json | safe }};
const CATEGORIA_ORDEN = {{ categoria_orden_json | safe }};

const LAYOUT_BASE = { margin: { t: 16, b: 20, l: 10, r: 10 }, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { family: "'Segoe UI', sans-serif", size: 11 } };
// Margen izquierdo dinámico para barras horizontales (7px por carácter aprox.)
const leftM = labels => Math.min(260, Math.max(140, Math.max(...labels.map(l => String(l).length)) * 7));
const OPTS = { responsive: true, displayModeBar: false };

// ── Estado ───────────────────────────────────────────────────────────────────
const F = { aseguradora: "", categoria: "", marca: "", submarca: "", anio: "" };
const PAGE_SIZE = 50;
let pagina = 1;
let filtrados = DATA_NUEVOS;

// ── Arranque ─────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  poblarSelectores();
  renderCobertura();
  renderNuevosPorAse();
  aplicar();
});

// ── Utilidades ───────────────────────────────────────────────────────────────
const uniq = arr => [...new Set(arr)].filter(Boolean).sort();
const count = (data, key) => data.reduce((m, r) => { m[r[key]] = (m[r[key]] || 0) + 1; return m; }, {});
const sorted = (obj, n = 999) => Object.entries(obj).sort((a, b) => b[1] - a[1]).slice(0, n);

function poblarSelectores() {
  const add = (id, vals) => {
    const sel = document.getElementById(id);
    vals.forEach(v => { const o = new Option(v, v); sel.add(o); });
  };
  add("f-ase",   uniq(DATA_NUEVOS.map(r => r.aseguradora)));
  add("f-marca", uniq(DATA_NUEVOS.map(r => r.marca)));
  add("f-sub",   uniq(DATA_NUEVOS.map(r => r.submarca)));
  add("f-anio",  uniq(DATA_NUEVOS.map(r => String(r.anio))).sort());

  // categorías con etiqueta
  const fc = document.getElementById("f-cat");
  CATEGORIA_ORDEN.filter(c => c !== "EXISTENTE").forEach(c => {
    fc.add(new Option(ETIQUETAS[c], c));
  });

  ["f-ase","f-cat","f-marca","f-sub","f-anio"].forEach(id =>
    document.getElementById(id).addEventListener("change", onCambio));
}

function onCambio() {
  F.aseguradora = document.getElementById("f-ase").value;
  F.categoria   = document.getElementById("f-cat").value;
  F.marca       = document.getElementById("f-marca").value;
  F.submarca    = document.getElementById("f-sub").value;
  F.anio        = document.getElementById("f-anio").value;
  aplicar();
}

function limpiarFiltros() {
  ["f-ase","f-cat","f-marca","f-sub","f-anio"].forEach(id => document.getElementById(id).value = "");
  Object.keys(F).forEach(k => F[k] = "");
  aplicar();
}

function filtrar(data) {
  return data.filter(r =>
    (!F.aseguradora || r.aseguradora === F.aseguradora) &&
    (!F.categoria   || r.categoria_novedad === F.categoria) &&
    (!F.marca       || r.marca === F.marca) &&
    (!F.submarca    || r.submarca === F.submarca) &&
    (!F.anio        || String(r.anio) === F.anio)
  );
}

function aplicar() {
  filtrados = filtrar(DATA_NUEVOS);
  pagina = 1;
  const activo = Object.values(F).some(v => v);
  document.getElementById("badge-filtro").style.display = activo ? "inline-block" : "none";
  document.getElementById("kpi-nuevos").textContent = filtrados.length.toLocaleString();

  renderNovedadGrid(filtrados);
  renderPie(filtrados);
  renderMarcas(filtrados);
  renderAnio(filtrados);
  renderSubmarcas(filtrados);
  renderDrilldown(filtrados);
  renderTabla(filtrados);
}

// ── Gráfica: bloques de novedad ──────────────────────────────────────────────
function renderNovedadGrid(data) {
  const cnt  = count(data, "categoria_novedad");
  const total = data.length;
  const grid  = document.getElementById("novedad-grid");
  grid.innerHTML = "";
  CATEGORIA_ORDEN.filter(c => c !== "EXISTENTE").forEach(cat => {
    const n   = cnt[cat] || 0;
    const pct = total ? ((n / total) * 100).toFixed(1) : 0;
    const div = document.createElement("div");
    div.className = "novedad-kpi" + (F.categoria === cat ? " activo" : "");
    div.style.background = COLORES[cat];
    div.innerHTML = `<div class="nval">${n.toLocaleString()}</div>
      <div class="nlbl">${ETIQUETAS[cat]}</div>
      <div class="npct">${pct}% del total</div>`;
    div.addEventListener("click", () => {
      F.categoria = F.categoria === cat ? "" : cat;
      document.getElementById("f-cat").value = F.categoria;
      aplicar();
    });
    grid.appendChild(div);
  });
}

// ── Gráfica: pie dinámico ────────────────────────────────────────────────────
function renderPie(data) {
  const cnt   = count(data, "categoria_novedad");
  const cats  = CATEGORIA_ORDEN.filter(c => cnt[c]);
  Plotly.react("chart-pie", [{
    type: "pie",
    labels: cats.map(c => ETIQUETAS[c]),
    values: cats.map(c => cnt[c]),
    marker: { colors: cats.map(c => COLORES[c]) },
    hole: 0.4, textinfo: "label+percent",
    hovertemplate: "%{label}: %{value}<extra></extra>",
  }], { ...LAYOUT_BASE, height: 300, showlegend: false }, OPTS);

  document.getElementById("chart-pie").on("plotly_click", ev => {
    const lbl = ev.points[0].label;
    const cat = Object.entries(ETIQUETAS).find(([, v]) => v === lbl)?.[0];
    if (!cat) return;
    F.categoria = F.categoria === cat ? "" : cat;
    document.getElementById("f-cat").value = F.categoria;
    aplicar();
  });
}

// ── Gráfica: cobertura por aseguradora (ESTÁTICA — datos de resumen) ─────────
function renderCobertura() {
  const ases  = DATA_RESUMEN.map(r => r["Aseguradora"]);
  const vals  = DATA_RESUMEN.map(r => r["% base cubierta"]);
  const texts = vals.map(v => v + "%");
  Plotly.newPlot("chart-cobertura", [{
    type: "bar", x: ases, y: vals, text: texts,
    textposition: "outside",
    marker: { color: "#28a745" },
    hovertemplate: "%{x}: %{y}%<extra></extra>",
  }], {
    ...LAYOUT_BASE, height: 300,
    margin: { t: 16, b: 100, l: 60, r: 20 },
    yaxis: { range: [0, 120], title: "% del catálogo base" },
    xaxis: { tickangle: -35, automargin: true },
  }, OPTS);
}

// ── Gráfica: registros nuevos por aseguradora (ESTÁTICA — datos de resumen) ──
function renderNuevosPorAse() {
  const colMap = {
    "ANIO_NUEVO":     "Año nuevo",
    "VERSION_NUEVA":  "Version nueva",
    "SUBMARCA_NUEVA": "Submarca nueva",
    "MARCA_NUEVA":    "Marca nueva",
  };
  const ases   = DATA_RESUMEN.map(r => r["Aseguradora"]);
  const traces = CATEGORIA_ORDEN.filter(c => c !== "EXISTENTE").map(cat => {
    const col  = colMap[cat];
    const vals = DATA_RESUMEN.map(r => r[col] ?? 0);
    return {
      type: "bar", name: ETIQUETAS[cat],
      x: ases, y: vals, text: vals,
      textposition: "inside",
      marker: { color: COLORES[cat] },
      hovertemplate: "%{x} — " + ETIQUETAS[cat] + ": %{y}<extra></extra>",
    };
  }).filter(t => t.y.some(v => v > 0));

  Plotly.newPlot("chart-nuevos-ase", traces, {
    ...LAYOUT_BASE, height: 320, barmode: "stack",
    margin: { t: 60, b: 100, l: 50, r: 10 },
    xaxis: { tickangle: -35, automargin: true },
    legend: { orientation: "h", yanchor: "bottom", y: 1.04, xanchor: "right", x: 1 },
  }, OPTS);
}

// ── Gráfica: top marcas ──────────────────────────────────────────────────────
function renderMarcas(data) {
  const s = sorted(count(data, "marca"), 15);
  if (!s.length) { Plotly.purge("chart-marcas"); return; }
  const lMarcas = leftM(s.map(e => e[0]));
  Plotly.react("chart-marcas", [{
    type: "bar", orientation: "h",
    x: s.map(e => e[1]), y: s.map(e => e[0]),
    text: s.map(e => e[1]), textposition: "outside",
    marker: { color: "#1a3a5c" },
    hovertemplate: "%{y}: %{x}<extra></extra>",
  }], { ...LAYOUT_BASE, height: 360,
    margin: { t: 16, b: 40, l: lMarcas, r: 55 },
    xaxis: { title: "Registros", automargin: true },
    yaxis: { automargin: true },
  }, OPTS);

  document.getElementById("chart-marcas").on("plotly_click", ev => {
    const m = ev.points[0].y;
    F.marca = F.marca === m ? "" : m;
    document.getElementById("f-marca").value = F.marca;
    aplicar();
  });
}

// ── Gráfica: distribución por año ────────────────────────────────────────────
function renderAnio(data) {
  const anios = uniq(data.map(r => String(r.anio))).sort();
  if (!anios.length) { Plotly.purge("chart-anio"); return; }
  const traces = CATEGORIA_ORDEN.filter(c => c !== "EXISTENTE").map(cat => ({
    type: "bar", name: ETIQUETAS[cat],
    x: anios,
    y: anios.map(a => data.filter(r => String(r.anio) === a && r.categoria_novedad === cat).length),
    marker: { color: COLORES[cat] },
    hovertemplate: "%{x}: %{y}<extra>" + ETIQUETAS[cat] + "</extra>",
  })).filter(t => t.y.some(v => v > 0));

  Plotly.react("chart-anio", traces, {
    ...LAYOUT_BASE, height: 360, barmode: "stack", showlegend: false,
    margin: { t: 16, b: 70, l: 50, r: 20 },
    xaxis: { title: "Año", type: "category", tickangle: anios.length > 8 ? -45 : 0, automargin: true },
    yaxis: { title: "Registros" },
  }, OPTS);

  document.getElementById("chart-anio").on("plotly_click", ev => {
    const a = String(ev.points[0].x);
    F.anio = F.anio === a ? "" : a;
    document.getElementById("f-anio").value = F.anio;
    aplicar();
  });
}

// ── Gráfica: top submarcas ───────────────────────────────────────────────────
function renderSubmarcas(data) {
  const s = sorted(count(data, "submarca"), 15);
  if (!s.length) { Plotly.purge("chart-sub"); return; }
  const lSub = leftM(s.map(e => e[0]));
  Plotly.react("chart-sub", [{
    type: "bar", orientation: "h",
    x: s.map(e => e[1]), y: s.map(e => e[0]),
    text: s.map(e => e[1]), textposition: "outside",
    marker: { color: "#6c5ce7" },
    hovertemplate: "%{y}: %{x}<extra></extra>",
  }], { ...LAYOUT_BASE, height: 360,
    margin: { t: 16, b: 40, l: lSub, r: 55 },
    xaxis: { title: "Registros", automargin: true },
    yaxis: { automargin: true },
  }, OPTS);

  document.getElementById("chart-sub").on("plotly_click", ev => {
    const sb = ev.points[0].y;
    F.submarca = F.submarca === sb ? "" : sb;
    document.getElementById("f-sub").value = F.submarca;
    aplicar();
  });
}

// ── Drilldown ────────────────────────────────────────────────────────────────
function renderDrilldown(data) {
  const box = document.getElementById("box-drilldown");
  if (!F.marca && !F.submarca) { box.style.display = "none"; return; }
  box.style.display = "block";
  const lbl = F.marca ? (F.marca + (F.submarca ? " / " + F.submarca : "")) : F.submarca;
  document.getElementById("drilldown-title").textContent = "Tipos de novedad — " + lbl;
  const cnt  = count(data, "categoria_novedad");
  const cats = CATEGORIA_ORDEN.filter(c => c !== "EXISTENTE" && cnt[c]);
  Plotly.react("chart-drilldown", [{
    type: "bar",
    x: cats.map(c => ETIQUETAS[c]), y: cats.map(c => cnt[c]),
    text: cats.map(c => cnt[c]), textposition: "outside",
    marker: { colors: cats.map(c => COLORES[c]), color: cats.map(c => COLORES[c]) },
    hovertemplate: "%{x}: %{y}<extra></extra>",
  }], {
    ...LAYOUT_BASE, height: 280,
    margin: { t: 16, b: 90, l: 55, r: 20 },
    xaxis: { tickangle: -30, automargin: true },
    yaxis: { title: "Registros" },
  }, OPTS);
}

// ── Tabla paginada ───────────────────────────────────────────────────────────
function renderTabla(data) {
  const total = data.length;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  if (pagina > pages) pagina = pages;
  const desde = (pagina - 1) * PAGE_SIZE;
  const slice = data.slice(desde, Math.min(desde + PAGE_SIZE, total));

  const tbody = document.getElementById("tbl-body");
  tbody.innerHTML = slice.map(r => `<tr>
    <td>${r.aseguradora || ""}</td>
    <td><span class="badge ${r.categoria_novedad}">${ETIQUETAS[r.categoria_novedad] || r.categoria_novedad}</span></td>
    <td><a href="#" onclick="filtrarMarca(event,'${(r.marca||"").replace(/'/g,"\\'")}')"
       style="color:#1a3a5c;text-decoration:none;">${r.marca || ""}</a></td>
    <td>${r.submarca || ""}</td>
    <td>${r.version  || ""}</td>
    <td>${r.anio     || ""}</td>
  </tr>`).join("");

  document.getElementById("pag-info").textContent =
    `${desde + 1}–${Math.min(desde + PAGE_SIZE, total)} de ${total.toLocaleString()} registros`;
  document.getElementById("btn-prev").disabled = pagina === 1;
  document.getElementById("btn-next").disabled = pagina === pages;
}

function filtrarMarca(ev, marca) {
  ev.preventDefault();
  F.marca = marca;
  document.getElementById("f-marca").value = marca;
  aplicar();
}

function cambiarPag(d) { pagina += d; renderTabla(filtrados); }
</script>
</body>
</html>
"""


_COLS_NORM_RENAME = {
    "marca_norm":    "Marca (normalizada)",
    "submarca_norm": "Submarca (normalizada)",
    "version_norm":  "Version (normalizada)",
}
_COLS_INTERNAS = {"fuente", "clave_match", "clave_match_texto"}


def _preparar_df_excel(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = df.rename(columns=_COLS_NORM_RENAME)
    df = df.drop(columns=[c for c in _COLS_INTERNAS if c in df.columns])
    return df


def _generar_excel_b64(
    df_catalogo: pd.DataFrame,
    df_resumen: pd.DataFrame,
    df_resultados: pd.DataFrame,
) -> str:
    df_cat_excel = _preparar_df_excel(df_catalogo)
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_cat_excel.to_excel(writer, sheet_name="Catalogo homologado", index=False)
        df_resumen.to_excel(writer, sheet_name="Resumen", index=False)
        clave_cols = [c for c in df_cat_excel.columns if c.startswith("Clave ")]
        if clave_cols:
            sin_match = df_cat_excel[
                df_cat_excel["Tipo"].eq("") &
                df_cat_excel[clave_cols].isna().all(axis=1)
            ]
            if not sin_match.empty:
                sin_match.to_excel(writer, sheet_name="Base sin match", index=False)
        for cat in _CATEGORIA_ORDEN:
            if cat == "EXISTENTE":
                continue
            df_cat = df_cat_excel[df_cat_excel["Tipo"] == cat]
            if not df_cat.empty:
                df_cat.to_excel(writer, sheet_name=cat[:31], index=False)
    return base64.b64encode(buf.getvalue()).decode()


def generar_reporte(
    df_catalogo: pd.DataFrame,
    df_resumen: pd.DataFrame,
    df_resultados: pd.DataFrame,
    cfg: dict,
    fecha: str,
) -> None:
    titulo = cfg["reporte"]["titulo"]
    ruta_salida = Path(cfg["reporte"]["ruta"])
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    total_base    = int(df_resumen["Registros base"].iloc[0]) if not df_resumen.empty else 0
    total_ase     = int(df_resumen["Registros aseguradora"].sum()) if not df_resumen.empty else 0
    coincidencias = int(df_resumen["Coincidencias exactas"].sum())
    pct_base      = round(coincidencias / total_base * 100, 1) if total_base else 0
    total_nuevos  = len(df_catalogo[df_catalogo["Tipo"] != ""])

    kpis = {
        "total_base": total_base,
        "total_ase": total_ase,
        "coincidencias": coincidencias,
        "pct_base_cubierta": pct_base,
        "total_nuevos": total_nuevos,
    }

    # JSON: nuevos registros (para análisis dinámico)
    cols_json = ["aseguradora", "marca", "submarca", "version", "anio", "categoria_novedad"]
    df_nuevos = df_resultados[df_resultados["categoria_novedad"] != "EXISTENTE"].copy()
    df_nuevos["anio"] = df_nuevos["anio"].astype(str).str.replace(r"\.0$", "", regex=True)
    cols_pres = [c for c in cols_json if c in df_nuevos.columns]
    data_nuevos_json = df_nuevos[cols_pres].fillna("").to_json(
        orient="records", force_ascii=False
    )

    # JSON: resumen por aseguradora (para gráficas de cobertura/nuevos)
    data_resumen_json = df_resumen.fillna(0).to_json(
        orient="records", force_ascii=False
    )

    print("[reporte] Generando Excel embebido...")
    excel_b64 = _generar_excel_b64(df_catalogo, df_resumen, df_resultados)

    template = Template(_TEMPLATE_HTML)
    html = template.render(
        titulo=titulo,
        fecha=fecha,
        kpis=kpis,
        resumen=df_resumen.to_dict("records"),
        excel_b64=excel_b64,
        data_nuevos_json=data_nuevos_json,
        data_resumen_json=data_resumen_json,
        colores_json=json.dumps(_COLORES_HEX),
        etiquetas_json=json.dumps(_ETIQUETAS),
        categoria_orden_json=json.dumps(_CATEGORIA_ORDEN),
    )

    ruta_salida.write_text(html, encoding="utf-8")
    print(f"[reporte] Guardado en: {ruta_salida}")
