const state = { band: "All", outcome: "All", cross: null, search: "", sortKey: "company_id", sortDir: 1 };
let rows = [];
let insights = {};
function pct(value) { return (value * 100).toFixed(1) + "%"; }
function theme() {
  const saved = localStorage.getItem("taiwan-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  const button = document.getElementById("theme");
  if (button) button.textContent = saved === "dark" ? "Light mode" : "Dark mode";
}
function fillSelect(id, values) {
  const el = document.getElementById(id);
  if (el) el.innerHTML = ["All", ...values].map((value) => `<option>${value}</option>`).join("");
}
function filtered() {
  return rows.filter((row) => {
    if (state.band !== "All" && row.debt_band !== state.band) return false;
    if (state.outcome === "Bankrupt" && row.bankrupt !== 1) return false;
    if (state.outcome === "Operating" && row.bankrupt !== 0) return false;
    if (state.cross && String(row[state.cross.field]) !== String(state.cross.value)) return false;
    if (state.search && !`${row.company_id} ${row.debt_band}`.toLowerCase().includes(state.search)) return false;
    return true;
  });
}
function rate(list) { return list.length ? list.filter((row) => row.bankrupt === 1).length / list.length : 0; }
function median(list, key) {
  const values = list.map((row) => row[key]).filter((value) => value !== null).sort((a, b) => a - b);
  if (!values.length) return 0;
  const mid = Math.floor(values.length / 2);
  return values.length % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2;
}
function renderKpis(list) {
  const host = document.getElementById("kpis");
  if (!host) return;
  const gap = insights.high_rate - insights.low_rate;
  const items = [
    ["Companies", list.length.toLocaleString(), "Filtered companies"],
    ["Bankruptcy rate", pct(rate(list)), `Above vs below median debt ${gap >= 0 ? "+" : ""}${(gap * 100).toFixed(1)} pts`],
    ["Bankrupt companies", list.filter((row) => row.bankrupt === 1).length.toLocaleString(), "Labelled bankrupt"],
    ["Median debt ratio", median(list, "debt_ratio").toFixed(3), "Published debt ratio"],
  ];
  host.innerHTML = items.map(([label, value, delta]) => `<article class="card kpi"><div class="label">${label}</div><div class="value">${value}</div><div class="delta">${delta}</div></article>`).join("");
}
function plot(id, data, layout) {
  const node = document.getElementById(id);
  if (!node || !window.Plotly) return;
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  Plotly.react(node, data, { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: dark ? "#f6efe8" : "#241910", family: "Segoe UI" }, margin: { t: 36, r: 16, b: 80, l: 64 }, ...layout }, { displayModeBar: false, responsive: true });
  if (!node.dataset.bound) {
    node.dataset.bound = "1";
    node.on("plotly_click", (event) => {
      const point = event.points && event.points[0];
      if (!point || !node.dataset.field) return;
      const value = node.dataset.axis === "x" ? point.x : point.y;
      state.cross = state.cross && state.cross.field === node.dataset.field && String(state.cross.value) === String(value) ? null : { field: node.dataset.field, value };
      render();
    });
  }
}
function renderCharts(list) {
  const bands = ["at or below median debt", "above median debt"];
  const bandNode = document.getElementById("bandChart");
  if (bandNode) {
    bandNode.dataset.field = "debt_band";
    bandNode.dataset.axis = "x";
    plot("bandChart", [{ type: "bar", x: bands, y: bands.map((key) => rate(list.filter((row) => row.debt_band === key))), marker: { color: "#3F2A1D" }, hovertemplate: "%{x}<br>%{y:.1%}<extra></extra>" }], { title: "Bankruptcy rate by debt band", yaxis: { tickformat: ".0%" } });
  }
  const roaNode = document.getElementById("roaChart");
  if (roaNode) {
    plot("roaChart", [{ type: "bar", x: ["Operating", "Bankrupt"], y: [median(list.filter((row) => row.bankrupt === 0), "roa"), median(list.filter((row) => row.bankrupt === 1), "roa")], marker: { color: "#B45309" }, hovertemplate: "%{x}<br>%{y:.3f}<extra></extra>" }], { title: "Median published ROA" });
  }
  const debtNode = document.getElementById("debtChart");
  if (debtNode) {
    plot("debtChart", [{ type: "bar", x: ["Operating", "Bankrupt"], y: [median(list.filter((row) => row.bankrupt === 0), "debt_ratio"), median(list.filter((row) => row.bankrupt === 1), "debt_ratio")], marker: { color: "#0F6E56" }, hovertemplate: "%{x}<br>%{y:.3f}<extra></extra>" }], { title: "Median published debt ratio" });
  }
  const incomeNode = document.getElementById("incomeChart");
  if (incomeNode) {
    incomeNode.dataset.field = "debt_band";
    incomeNode.dataset.axis = "x";
    plot("incomeChart", [{ type: "bar", x: bands, y: bands.map((key) => median(list.filter((row) => row.debt_band === key), "net_income_assets")), marker: { color: "#1D4E89" }, hovertemplate: "%{x}<br>%{y:.3f}<extra></extra>" }], { title: "Median net income to assets by debt band" });
  }
}
function renderInsights() {
  const host = document.getElementById("insights");
  if (!host) return;
  host.innerHTML = `<h2>Key insights</h2>
    <p>${insights.rows.toLocaleString()} companies. ${insights.bankrupt.toLocaleString()} are labelled bankrupt. The rate is ${pct(insights.rate)}.</p>
    <p>Companies above the median debt ratio go bankrupt at ${pct(insights.high_rate)}. Companies at or below the median go bankrupt at ${pct(insights.low_rate)}.</p>
    <p>Bankrupt companies have a median published debt ratio of ${insights.debt_bankrupt.toFixed(3)}. Operating companies have a median of ${insights.debt_ok.toFixed(3)}.</p>
    <p>Median published ROA is ${insights.roa_bankrupt.toFixed(3)} for bankrupt companies and ${insights.roa_ok.toFixed(3)} for operating companies. A logistic model reached a holdout ROC-AUC of ${insights.model_auc.toFixed(2)}.</p>`;
}
function renderTable(list) {
  const body = document.getElementById("rows");
  if (!body) return;
  const sorted = [...list].sort((a, b) => (a[state.sortKey] < b[state.sortKey] ? -1 : 1) * state.sortDir);
  body.innerHTML = sorted.slice(0, 250).map((row) => `<tr><td>${row.company_id}</td><td>${row.debt_band}</td><td>${row.debt_ratio.toFixed(3)}</td><td>${row.roa.toFixed(3)}</td><td>${row.net_income_assets.toFixed(3)}</td><td>${row.bankrupt}</td></tr>`).join("");
  const count = document.getElementById("count");
  if (count) count.textContent = `${list.length.toLocaleString()} companies. Showing the first ${Math.min(250, list.length)}.`;
}
function exportCsv() {
  const list = filtered();
  const header = ["company_id", "debt_band", "debt_ratio", "roa", "net_income_assets", "bankrupt"];
  const blob = new Blob([[header.join(",")].concat(list.map((row) => header.map((key) => row[key]).join(","))).join("\n")], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "filtered-companies.csv";
  link.click();
}
function render() {
  const list = filtered();
  const chip = document.getElementById("chip");
  if (chip) {
    if (state.cross) { chip.hidden = false; chip.textContent = `Filtered by ${state.cross.value}. Click it again to clear.`; chip.onclick = () => { state.cross = null; render(); }; }
    else chip.hidden = true;
  }
  renderKpis(list); renderCharts(list); renderInsights(); renderTable(list);
}
function bind() {
  [["band", "band"], ["outcome", "outcome"]].forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", () => { state[key] = el.value; render(); });
  });
  const search = document.getElementById("search");
  if (search) search.addEventListener("input", () => { state.search = search.value.trim().toLowerCase(); render(); });
  const exportButton = document.getElementById("export");
  if (exportButton) exportButton.addEventListener("click", exportCsv);
  document.querySelectorAll("th[data-key]").forEach((th) => th.addEventListener("click", () => {
    if (state.sortKey === th.dataset.key) state.sortDir *= -1; else { state.sortKey = th.dataset.key; state.sortDir = 1; }
    render();
  }));
  const themeButton = document.getElementById("theme");
  if (themeButton) themeButton.addEventListener("click", () => {
    localStorage.setItem("taiwan-theme", document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
    theme(); render();
  });
}
async function boot() {
  theme();
  const payload = await (await fetch("data/companies.json")).json();
  rows = payload.rows; insights = payload.insights;
  fillSelect("band", ["above median debt", "at or below median debt"]);
  bind();
  document.getElementById("loading").hidden = true;
  document.getElementById("app").hidden = false;
  render();
}
boot();
