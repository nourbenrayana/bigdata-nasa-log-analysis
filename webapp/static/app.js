const $ = s => document.querySelector(s), $$ = s => document.querySelectorAll(s);
const fmt = n => Number(n).toLocaleString("fr-FR");
const dec = (n, d = 1) => Number(n).toLocaleString("fr-FR", {minimumFractionDigits: d, maximumFractionDigits: d});
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const api = async u => { const r = await fetch(u); if (!r.ok) throw new Error((await r.json()).error); return r.json(); };
const MEAN = {200: "OK", 302: "Redirection temporaire", 304: "Non modifié (cache)", 403: "Accès refusé", 404: "Introuvable", 500: "Erreur serveur", 501: "Non implémenté"};
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const S = {period: "jul95", pct: false, sel: null, metric: "time", d: null, bench: null, cmp: null, charts: {}, lists: {}};

function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem("theme", t); } catch {}
  $("#theme").textContent = t === "dark" ? "Mode clair" : "Mode sombre";
  if (S.d) render();
  if (S.bench) renderBench();
  if (S.cmp) renderCmp();
}
function mkChart(key, id, cfg) {
  S.charts[key]?.destroy();
  Chart.defaults.color = css("--mute");
  Chart.defaults.font.family = '"IBM Plex Sans", system-ui, sans-serif';
  cfg.options = {maintainAspectRatio: false, animation: !calm, ...cfg.options};
  S.charts[key] = new Chart($(id), cfg);
}
const grid = () => ({grid: {color: css("--rule")}});

function bars(el, rows, label, val, o = {}) {
  const max = Math.max(...rows.map(r => r[val]), 1);
  $(el).innerHTML = rows.map(r => {
    const shown = o.total ? dec(100 * r[val] / o.total, 2) + " %" : fmt(r[val]);
    return `<li class="${o.cls ? o.cls(r) : ""}"><span class="lbl" title="${esc(r[label])}">${esc(r[label])}${r.hint ? `<small>${esc(r.hint)}</small>` : ""}</span><b>${shown}</b><i style="width:${100 * r[val] / max}%"></i></li>`;
  }).join("") || '<li class="empty">Aucun résultat</li>';
}
const statusCls = r => r.status >= 500 ? "e5" : r.status >= 400 ? "e4" : r.status >= 300 ? "r3" : "";
function drawStatus() {
  const rows = S.d.status.map(r => ({...r, code: String(r.status), hint: MEAN[r.status] || ""}));
  bars("#status", rows, "code", "nb_requetes", {cls: statusCls, total: S.pct ? rows.reduce((a, r) => a + r.nb_requetes, 0) : 0});
}
function drawList(k, term = "") {
  const l = S.lists[k];
  bars("#" + k, l.rows.filter(r => r[l.label].toLowerCase().includes(term.toLowerCase())), l.label, l.val);
}

function insights({s, hours, e404, pages, hosts}) {
  const lo = hours.reduce((a, b) => b.nb_requetes < a.nb_requetes ? b : a);
  const day = hours.filter(h => h.heure >= 8 && h.heure < 18).reduce((a, h) => a + h.nb_requetes, 0);
  const img = pages.filter(p => /\.(gif|jpe?g|png|xbm)$/i.test(p.endpoint)).length;
  const dom = {};
  hosts.forEach(h => { const k = h.host.split(".").slice(-2).join("."); if (/[a-z]/i.test(k)) dom[k] = (dom[k] || 0) + 1; });
  const [d, n] = Object.entries(dom).sort((a, b) => b[1] - a[1])[0] || ["", 0];
  return [
    `Le trafic culmine à ${s.peak_hour} h (${fmt(s.peak_requests)} requêtes) et tombe à ${fmt(lo.nb_requetes)} à ${lo.heure} h, soit ${dec(s.peak_requests / lo.nb_requetes)} fois moins.`,
    `${dec(100 * day / s.total, 0)} % des requêtes arrivent entre 8 h et 18 h.`,
    `${img} des ${pages.length} URL les plus demandées sont des images.`,
    n >= 3 && `${n} des ${hosts.length} machines les plus actives viennent du domaine ${d}.`,
    e404[0] && `L'erreur 404 la plus fréquente concerne ${e404[0].endpoint} (${fmt(e404[0].nb_erreurs)} fois).`
  ].filter(Boolean);
}

function readout(i) {
  const {hours, s} = S.d, h = hours[i], avg = s.total / hours.length;
  $("#readout").innerHTML = `<b>${h.heure} h</b> : ${fmt(h.nb_requetes)} requêtes, ${dec(100 * h.nb_requetes / s.total)} % du total, ${dec(h.nb_requetes / avg, 2)} fois la moyenne horaire.`;
}

function render() {
  const {s, hours, status, e404, pages, hosts} = S.d;
  const when = new Date(s.updated).toLocaleString("fr-FR", {dateStyle: "long", timeStyle: "short"});
  $("#headline").textContent = `${fmt(s.total)} requêtes sur le serveur de la NASA en ${s.label}, avec un pic à ${s.peak_hour} h.`;
  $("#subline").textContent = `${dec(s.success_rate)} % des requêtes ont abouti ; ${dec(s.error_rate, 2)} % ont échoué. Résultats générés le ${when}.`;
  $("#kpis").innerHTML = [
    [fmt(s.total), "requêtes analysées"], [dec(s.success_rate) + " %", "requêtes abouties (2xx et 3xx)"],
    [fmt(s.n404), "erreurs 404"], [fmt(s.peak_requests), `requêtes à ${s.peak_hour} h, l'heure la plus chargée`]
  ].map(([v, l]) => `<div><b>${v}</b><span>${l}</span></div>`).join("");
  $("#insights").innerHTML = insights(S.d).map(t => `<li>${esc(t)}</li>`).join("");
  const color = h => h.heure === S.sel ? css("--ink") : h.heure === s.peak_hour ? css("--blue") : css("--pale");
  mkChart("hours", "#hours", {type: "bar", data: {labels: hours.map(h => h.heure + " h"),
    datasets: [{data: hours.map(h => h.nb_requetes), backgroundColor: hours.map(color), borderRadius: 3}]},
    options: {plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => fmt(c.parsed.y) + " requêtes"}}},
      scales: {y: {...grid(), ticks: {callback: v => fmt(v)}}, x: {grid: {display: false}}},
      onHover: (e, els) => { if (els.length) readout(els[0].index); },
      onClick: (e, els) => { if (els.length) { S.sel = S.sel === hours[els[0].index].heure ? null : hours[els[0].index].heure; render(); readout(els[0].index); } }}});
  drawStatus();
  bars("#e404", e404, "endpoint", "nb_erreurs");
  S.lists = {pages: {rows: pages, label: "endpoint", val: "nb_visites"}, hosts: {rows: hosts, label: "host", val: "nb_requetes"}};
  $$("input[data-list]").forEach(i => drawList(i.dataset.list, i.value));
  $$("[data-export]").forEach(a => a.href = `/api/export/${a.dataset.export}.csv?period=${S.period}`);
}

function renderBench() {
  const b = S.bench, time = S.metric === "time";
  mkChart("bench", "#bench", {type: "bar", data: {labels: b.map(r => r.dataset), datasets: time ? [
    {label: "Lecture", data: b.map(r => r.temps_lecture_s), backgroundColor: css("--pale")},
    {label: "Parsing", data: b.map(r => r.temps_parsing_s), backgroundColor: css("--blue")},
    {label: "Agrégations", data: b.map(r => r.temps_agregations_s), backgroundColor: css("--ink")}
  ] : [{label: "Débit", data: b.map(r => r.debit_lignes_seconde), backgroundColor: css("--blue")}]},
    options: {indexAxis: "y", plugins: {legend: {display: time}, tooltip: {callbacks: {label: c => `${c.dataset.label} : ${time ? dec(c.parsed.x, 2) + " s" : fmt(Math.round(c.parsed.x)) + " lignes/s"}`}}},
      scales: {x: {...grid(), stacked: time, title: {display: true, text: time ? "secondes" : "lignes par seconde"}}, y: {stacked: time, grid: {display: false}}}}});
  const first = b[0], last = b[b.length - 1];
  $("#benchNote").textContent = `Le débit est multiplié par ${dec(last.debit_lignes_seconde / first.debit_lignes_seconde)} entre « ${first.dataset} » et « ${last.dataset} ».`;
  $("#benchTable").innerHTML = "<tr><th>Jeu de données</th><th>Lignes valides</th><th>Temps total (s)</th><th>Débit (lignes/s)</th></tr>" +
    b.map(r => `<tr><td>${esc(r.dataset)}</td><td>${fmt(r.lignes_valides)}</td><td>${dec(r.temps_total_s, 1)}</td><td>${fmt(Math.round(r.debit_lignes_seconde))}</td></tr>`).join("");
}

function renderCmp() {
  const colors = [css("--blue"), css("--ink"), css("--teal")];
  mkChart("cmp", "#cmp", {type: "line", data: {labels: Array.from({length: 24}, (_, h) => h + " h"),
    datasets: S.cmp.map((p, i) => ({label: p.label, data: p.hours, borderColor: colors[i], backgroundColor: colors[i], tension: .3, pointRadius: 2}))},
    options: {interaction: {mode: "index", intersect: false},
      plugins: {tooltip: {callbacks: {label: c => `${c.dataset.label} : ${dec(c.parsed.y, 2)} %`}}},
      scales: {y: {...grid(), ticks: {callback: v => dec(v, 1) + " %"}}, x: {grid: {display: false}}}}});
  $("#cmpTable").innerHTML = "<tr><th>Période</th><th>Requêtes</th><th>Taux de succès</th><th>Erreurs 404</th><th>Heure de pic</th></tr>" +
    S.cmp.map(p => `<tr><td>${esc(p.label)}</td><td>${fmt(p.total)}</td><td>${dec(p.success_rate, 2)} %</td><td>${fmt(p.n404)}</td><td>${p.peak_hour} h</td></tr>`).join("");
}
async function loadCompare() {
  try { S.cmp = await api("/api/compare"); } catch { S.cmp = []; }
  const show = S.cmp.length > 1;
  $("#comparaison").hidden = !show; $("#cmpLink").hidden = !show;
  if (show) renderCmp();
}

async function load() {
  loadCompare();
  const q = "?period=" + S.period;
  try {
    const [s, hours, status, e404, pages, hosts] = await Promise.all(
      ["summary", "by_hour", "status", "errors_404", "top_pages", "top_hosts"].map(n => api(`/api/${n}${q}`)));
    S.d = {s, hours, status, e404, pages, hosts}; S.sel = null; render();
  } catch (e) {
    $("#headline").textContent = "Impossible de charger les résultats";
    $("#subline").innerHTML = `${esc(e.message)}. Vérifiez que les CSV du pipeline sont dans le dossier resultats. <button class="link" id="retry">Réessayer</button>`;
    $("#retry").onclick = load;
  }
  try { S.bench = await api("/api/benchmark"); renderBench(); }
  catch (e) { $("#benchNote").textContent = e.message; $("#benchTable").innerHTML = ""; }
}

async function init() {
  let saved = null; try { saved = localStorage.getItem("theme"); } catch {}
  setTheme(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  $("#theme").onclick = () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  $("#refresh").onclick = load;
  $("#toggle").onclick = e => { S.pct = !S.pct; e.target.textContent = S.pct ? "Voir en nombre" : "Voir en pourcentage"; drawStatus(); };
  $$("input[data-list]").forEach(i => i.oninput = () => drawList(i.dataset.list, i.value));
  $$("[data-metric]").forEach(b => b.onclick = () => {
    S.metric = b.dataset.metric; $$("[data-metric]").forEach(x => x.setAttribute("aria-pressed", x === b)); if (S.bench) renderBench();
  });
  const periods = await api("/api/periods");
  S.period = (periods.find(p => p.available) || periods[0]).id;
  $("#periods").innerHTML = periods.map(p => `<button class="pill" data-p="${p.id}" aria-pressed="${p.id === S.period}" ${p.available ? "" : 'disabled title="Résultats pas encore calculés pour cette période"'}>${esc(p.label)}</button>`).join("");
  $("#periods").onclick = e => {
    const b = e.target.closest("button[data-p]"); if (!b) return;
    S.period = b.dataset.p; $$("#periods button").forEach(x => x.setAttribute("aria-pressed", x === b)); load();
  };
  load();
}
init().catch(e => $("#headline").textContent = "Impossible de charger les résultats : " + e.message);
