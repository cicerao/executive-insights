"""Write the HTML pages from one shell, so every panel has the same head, header, and footer.

python tools/pages.py

The header itself is drawn by assets/app.js from one list of panels, so adding a panel means one line there and
one entry here.
"""

from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"


def shell(title: str, body: str, script: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Field operations</title>
<link rel="stylesheet" href="assets/app.css">
</head>
<body>
<header class="top" id="top"></header>
<main class="wrap">
{body}
</main>
<footer class="foot"><div class="wrap">Synthetic data, generated for this repository. Every name and value is invented.
Source code: <a href="https://github.com/cicerao/executive-insights">github.com/cicerao/executive-insights</a></div></footer>
<script src="assets/vendor/d3.min.js"></script>
<script src="assets/app.js"></script>
<script src="assets/charts.js"></script>
<script>
{script}
</script>
</body>
</html>
"""


PAGES = {}

PAGES["index"] = ("Summary", """
<section class="block intro">
  <div class="eyebrow" id="week"></div>
  <h1>Weekly summary</h1>
  <p class="lead" id="headline"></p>
  <p class="sub" id="yoy"></p>
  <span class="trust-slot"></span>
  <div id="decisions"></div>
  <aside class="tour" id="tour">
    <b>First time here? Two minutes, five stops.</b>
    <ol>
      <li><a href="brief.html">The brief</a>: the week in one page, with the gap split into causes that add up to the ton.</li>
      <li><a href="drivers.html?river-bend=70&rate=20">Drivers</a>: what River Bend at 70% availability and a 20% contractor rise do to harvest, cost, and the year.</li>
      <li><a href="operations.html?site=River%20Bend&metric=availability&weeks=13">Operations</a>: the same question on a map of stands and a calendar. The link is the view.</li>
      <li><a href="data.html">Data and trust</a>: which sources were late, how each number is made, and the 16 checks of this build.</li>
      <li>Press <kbd>Ctrl</kbd> <kbd>K</kbd> to search, <kbd>P</kbd> to present, or open <b>About</b> on any panel.</li>
    </ol>
    <button class="btn" id="tour-close">Hide</button>
  </aside>
</section>

<section class="block hero">
  <h2>The year against plan</h2>
  <p class="lead-2" id="year-text"></p>
  <div class="chart"><div id="year"></div></div>
  <p class="note">Tons ahead of or behind plan, added up week by week since January. Green is ahead, red is behind. From today, two paths to the end of the year: River Bend back at the pace of the eight weeks before the breakdown, with its likely range shaded, and last week repeated every week.</p>
</section>

<section class="block">
  <div class="kpis" id="kpis"></div>
</section>

<section class="block">
  <div class="two">
    <div>
      <h2>Harvest against plan and last year, 26 weeks</h2>
      <p class="sub">The dashed line is the plan, the light line is the same weeks last year. Numbered marks are events; the list is under the chart.</p>
      <div class="legend"><span><i style="background:var(--accent)"></i>This year</span><span><i style="background:var(--target)"></i>Plan</span><span><i style="background:var(--ly)"></i>Last year</span></div>
      <div class="chart"><div id="trend"></div></div>
    </div>
    <div>
      <h2>Sites last week</h2>
      <p class="sub">Bar is harvest, the black tick is target. Click a site to open it in the operations panel.</p>
      <div class="chart"><div id="sites"></div></div>
    </div>
  </div>
</section>
""", """
EI.page("index", async () => {
  try { if (localStorage.getItem("tour") === "hidden") document.getElementById("tour").remove(); } catch {}
  document.getElementById("tour-close")?.addEventListener("click", () => { try { localStorage.setItem("tour", "hidden"); } catch {} document.getElementById("tour").remove(); });
  const [ex, wk, br] = await Promise.all([EI.load("executive"), EI.load("weekly"), EI.load("brief")]);
  const f = EI.fmt, k = ex.kpis, $ = (id) => document.getElementById(id);
  $("week").textContent = `Week of ${f.week(ex.week)}`;
  $("headline").textContent = wk.headline;
  $("yoy").textContent = ex.yoy;
  EI.decisions($("decisions"));
  const cards = [
    { key: "harvest", name: "Harvest", value: f.tons(k.harvest.value), compare: `Target ${f.tons(k.harvest.target)} · week before ${f.tons(k.harvest.prior)}`, spark: ex.trend.map((d) => d.harvested), href: "weekly.html" },
    { key: "availability", name: "Machine availability", value: f.pct(k.availability.value), compare: `Usual ${f.pct(k.availability.usual)}`, href: "maintenance.html" },
    { key: "cost_per_ton", name: "Cost per ton", value: f.money(k.cost_per_ton.value), compare: `Usual ${f.money(k.cost_per_ton.usual)}`, href: "cost.html" },
    { key: "delivered", name: "Delivered to the mill", value: f.tons(k.delivered.value), compare: `Harvested ${f.tons(k.delivered.harvested)}`, href: "logistics.html" },
  ];
  cards.forEach((c) => {
    const st = k[c.key].status, sp = EI.el("div");
    $("kpis").append(EI.el("article", { class: `kpi ${st}` },
      EI.el("div", { class: "label" }, EI.el("span", {}, c.name, " ", EI.infoButton(c.key)), st === "off" ? EI.el("span", { class: "mark" }, "out of range") : ""),
      EI.el("div", { class: "value" }, c.value), EI.el("div", { class: "compare" }, c.compare), sp,
      EI.el("p", { class: "story" }, k[c.key].text), EI.el("a", { href: c.href, class: "more" }, "Open the panel")));
    if (c.spark) Charts.spark(sp, c.spark, { flagLast: st === "off" });
  });
  const cat = await EI.load("catalog");
  $("year-text").textContent = br.year.text;
  Charts.year($("year"), br.year, { events: cat.events });
  EI.asTable($("year"), [{ key: "week", label: "Week", format: f.shortWeek }, { key: "gap", label: "Ahead or behind plan (t)", format: d3.format("+,.0f") }], br.year.rows);
  Charts.trend($("trend"), ex.trend, { valueKey: "harvested", targetKey: "target", lastYearKey: "last_year", events: cat.events });
  EI.asTable($("trend"), [{ key: "week", label: "Week", format: f.shortWeek }, { key: "harvested", label: "Harvest", format: f.tons }, { key: "target", label: "Plan", format: f.tons }, { key: "last_year", label: "Last year", format: f.tons }], ex.trend);
  Charts.bullets($("sites"), ex.by_site.map((s) => ({ label: s.site, value: s.harvested, target: s.target })),
    { onClick: (d) => (location.href = `operations.html?site=${encodeURIComponent(d.label)}`) });
  EI.asTable($("sites"), [{ key: "site", label: "Site" }, { key: "harvested", label: "Harvest", format: f.tons }, { key: "target", label: "Target", format: f.tons }, { key: "availability", label: "Availability", format: f.pct }, { key: "cpt", label: "Cost per ton", format: f.money }], ex.by_site);
});
""")

PAGES["brief"] = ("Executive brief", """
<section class="block intro">
  <div class="eyebrow" id="week"></div>
  <h1>Executive brief</h1>
  <p class="lead" id="headline"></p>
  <span class="trust-slot"></span>
</section>
<section class="block narrative">
  <h2>Why the number moved</h2>
  <p id="decomposition"></p>
  <p id="chain"></p>
</section>
<section class="block">
  <div class="grid-2">
    <div><h2>Highlights</h2><ul class="list-plain" id="highlights"></ul></div>
    <div><h2>Risks</h2><ul class="flags" id="risks"></ul></div>
  </div>
</section>
<section class="block narrative">
  <h2>Where the year is heading</h2>
  <p id="year-text"></p>
  <div class="chart"><div id="year"></div></div>
  <p class="note">Tons ahead of or behind plan, added up week by week since January. The drivers panel lets you change the assumptions.</p>
</section>
<section class="block narrative">
  <h2>How the numbers connect</h2>
  <p id="drivers"></p>
  <p><a href="drivers.html">Open the drivers panel and try a scenario</a></p>
</section>
<section class="block">
  <h2>Decided and still open</h2>
  <ul class="list-plain" id="actions"></ul>
</section>
""", """
EI.page("brief", async () => {
  const [b, drv] = await Promise.all([EI.load("brief"), EI.load("drivers")]);
  const f = EI.fmt, $ = (id) => document.getElementById(id);
  $("week").textContent = `Week of ${f.week(b.week)}`;
  ["headline", "decomposition", "chain", "drivers"].forEach((k) => ($(k).textContent = b[k]));
  $("highlights").append(...b.highlights.map((t) => EI.el("li", {}, t)));
  $("risks").append(...b.risks.map((t) => EI.el("li", {}, t)));
  $("actions").append(...b.actions.map((d) => EI.el("li", {}, EI.el("b", {}, d.decision), EI.el("small", {}, `${d.why} ${d.owner}, due ${f.shortWeek(d.due)}.`))));
  const cat = await EI.load("catalog");
  $("year-text").textContent = b.year.text;
  Charts.year($("year"), b.year, { events: cat.events });
});
""")

PAGES["weekly"] = ("What changed", """
<section class="block intro">
  <div class="eyebrow" id="week"></div>
  <h1>What changed this week</h1>
  <span class="trust-slot"></span>
</section>
<section class="block narrative">
  <h2>The week in five sentences</h2>
  <div id="story"></div>
</section>
<section class="block">
  <div class="grid-2">
    <div>
      <h2>From last week's harvest to this week's</h2>
      <p class="sub">One step per site. The axis starts above zero so the steps can be seen.</p>
      <div class="chart"><div id="bridge"></div></div>
    </div>
    <div>
      <h2>From target to harvest</h2>
      <p class="sub">The gap split in two parts that add up exactly: hours the machines did not work, and tons per hour on the hours they did.</p>
      <div class="chart"><div id="decomp"></div></div>
    </div>
  </div>
</section>
<section class="block">
  <h2>Out of the usual range</h2>
  <p class="sub">Flagged when a site is more than two and a half standard deviations from its last twelve weeks. Each flag says where to look.</p>
  <ul class="flags" id="flags"></ul>
</section>
<section class="block">
  <h2>Events this week</h2>
  <ul class="list-plain" id="events"></ul>
</section>
""", """
EI.page("weekly", async () => {
  const wk = await EI.load("weekly");
  const f = EI.fmt, $ = (id) => document.getElementById(id);
  $("week").textContent = `Week of ${f.week(wk.week)}, compared with ${f.shortWeek(wk.prior_week)}`;
  $("story").append(...[wk.headline, ...wk.summary].map((t) => EI.el("p", {}, t)));
  Charts.bridge($("bridge"), { label: f.shortWeek(wk.prior_week), value: wk.total.prior }, wk.bridge.map((b) => ({ label: b.site, value: b.change })), { label: f.shortWeek(wk.week), value: wk.total.current });
  EI.asTable($("bridge"), [{ key: "site", label: "Site" }, { key: "prior", label: "Week before", format: f.tons }, { key: "current", label: "This week", format: f.tons }, { key: "change", label: "Change", format: d3.format("+,.0f") }], wk.bridge);
  const d = wk.decomposition.total;
  Charts.bridge($("decomp"), { label: "Target", value: wk.total.current - d.gap }, [{ label: "Availability", value: d.availability_effect }, { label: "Productivity", value: d.productivity_effect }], { label: "Harvest", value: wk.total.current });
  EI.asTable($("decomp"), [{ key: "site", label: "Site" }, { key: "gap", label: "Gap to target", format: d3.format("+,.0f") }, { key: "availability_effect", label: "Availability", format: d3.format("+,.0f") }, { key: "productivity_effect", label: "Productivity", format: d3.format("+,.0f") }], wk.decomposition.sites);
  const page = { availability: "maintenance.html", cost_per_ton: "cost.html", harvest: "operations.html" };
  $("flags").append(...wk.flags.map((a) => EI.el("li", {}, a.text,
    EI.el("small", {}, `${a.z > 0 ? "+" : ""}${a.z} standard deviations · `, EI.el("a", { href: `${page[a.metric]}?site=${encodeURIComponent(a.site)}` }, "open the panel")))));
  $("events").append(...wk.events.map((e) => EI.el("li", {}, EI.el("b", {}, e.label), EI.el("small", {}, e.site))));
});
""")

PAGES["drivers"] = ("Drivers", """
<section class="block intro">
  <div class="eyebrow">How one number moves another</div>
  <h1>Drivers</h1>
  <p class="lead" id="driver"></p>
  <span class="trust-slot"></span>
</section>
<section class="block">
  <div class="grid-2">
    <div>
      <h2>How the metrics are built</h2>
      <p class="sub">This part is arithmetic, not a model. Each metric on the panels is made from the ones above it.</p>
      <div class="tree" id="tree"></div>
    </div>
    <div>
      <h2>What the history teaches</h2>
      <p class="sub">Each point is one site in one week of the last year. The line is the relation the pipeline learned; red points are this week.</p>
      <div class="chart"><div id="scatter"></div></div>
      <p class="note" id="fit"></p>
    </div>
  </div>
</section>
<section class="block narrative">
  <h2>This week, one number through the others</h2>
  <div id="chains"></div>
</section>
<section class="block">
  <h2>Did the relation hold on weeks it had not seen?</h2>
  <p class="sub" id="backtest"></p>
  <div class="chart"><div id="bt"></div></div>
</section>
<section class="block">
  <h2>Cost: what is fixed and what moves with tons</h2>
  <p class="sub">Learned per site from the last 26 weeks: weekly cost = fixed + variable × tons. The fixed part is why cost per ton rises when harvest falls.</p>
  <div id="costmodel"></div>
</section>
<section class="block">
  <h2>What if</h2>
  <p class="sub">Move the sliders. Every number on the right is recalculated from the learned relations, and the sentence is rewritten from them.</p>
  <div class="sim">
    <div id="controls"></div>
    <div class="out" id="out"></div>
  </div>
</section>
""", """
EI.page("drivers", async () => {
  const [drv, cost] = await Promise.all([EI.load("drivers"), EI.load("cost")]);
  const f = EI.fmt, $ = (id) => document.getElementById(id), L = drv.learned, B = drv.baseline;
  $("driver").textContent = drv.texts.driver;
  // The tree.
  drv.tree.forEach((n) => $("tree").append(EI.el("div", { class: "node" }, EI.el("b", {}, n.name), EI.el("code", {}, `${n.name} = ${n.formula}`)),
    n.feeds || n.from ? EI.el("div", { class: "arrow" }, n.feeds ? `↑ feeds ${n.feeds}` : `↓ moves with ${n.from}`) : ""));
  // The learned relation.
  const A = L.attainment;
  Charts.scatter($("scatter"), drv.scatter, { xKey: "availability", yKey: "attain", intercept: A.intercept, slope: A.slope,
    highlight: (p) => p === drv.scatter[drv.scatter.length - 1] || drv.scatter.slice(-4).includes(p), xLabel: "Machine availability", yLabel: "Harvest as a share of target" });
  $("fit").textContent = `Learned on ${A.train_weeks} weeks of four sites. The line explains ${Math.round(A.r2 * 100)} percent of the week to week variation; the rest is weather, ground, and crew.`;
  $("chains").append(...drv.chains.map((c) => EI.el("p", {}, c.text)));
  $("backtest").textContent = drv.texts.backtest;
  Charts.multiLine($("bt"), drv.backtest.map((b) => ({ week: b.week, Actual: b.actual, Predicted: b.predicted })), ["Actual", "Predicted"], { height: 240, width: 1000 });
  EI.asTable($("bt"), [{ key: "week", label: "Week", format: f.shortWeek }, { key: "actual", label: "Actual", format: f.tons }, { key: "predicted", label: "Predicted", format: f.tons }], drv.backtest);
  EI.table($("costmodel"), [{ key: "site", label: "Site" }, { key: "fixed", label: "Fixed per week", format: (v) => `$${d3.format(",.0f")(v)}` },
    { key: "variable", label: "Variable per ton", format: f.money }, { key: "r2", label: "Fit (R²)", format: d3.format(".2f") }],
    Object.entries(L.cost).map(([site, m]) => ({ site, ...m })));

  // The simulator: the same learned relations, run in the browser.
  const sites = Object.keys(B.target_week);
  const contractorUsual = Object.fromEntries(cost.lines.map((l) => [l.site, l.usual.contractor]));
  const inputs = {};
  const row = (label, id, min, max, step, value, show) => {
    const inp = EI.el("input", { type: "range", min, max, step, value, id });
    const out = EI.el("output", {}, show(value));
    inp.addEventListener("input", () => { out.textContent = show(+inp.value); calc(); });
    inputs[id] = inp;
    return EI.el("label", {}, label, inp, out);
  };
  const pct = (v) => `${Math.round(v)}%`;
  $("controls").append(EI.el("h3", {}, "Machine availability by site"),
    ...sites.map((s) => row(s, `a-${s}`, 55, 95, 1, Math.round(B.availability[s] * 100), pct)),
    EI.el("h3", {}, "Contractor rate"), row("Change", "rate", -20, 40, 1, 0, (v) => `${v > 0 ? "+" : ""}${v}%`),
    EI.el("div", { class: "filters" },
      EI.el("button", { class: "btn", onclick: () => preset(B.availability) }, "Usual week"),
      EI.el("button", { class: "btn", onclick: () => preset(B.now_availability) }, "Last week repeats")));
  function preset(av) { sites.forEach((s) => { inputs[`a-${s}`].value = Math.round(av[s] * 100); inputs[`a-${s}`].dispatchEvent(new Event("input")); }); }
  function calc() {
    let tons = 0, costs = 0, target = 0;
    sites.forEach((s) => {
      const a = +inputs[`a-${s}`].value / 100;
      const t = (A.intercept + A.slope * a) * B.target_week[s];
      const m = L.cost[s];
      tons += t; target += B.target_week[s];
      costs += m.fixed + m.variable * t + contractorUsual[s] * (+inputs.rate.value / 100) * t;
    });
    const cpt = costs / tons, close = B.ytd_actual + B.remaining_weeks * tons, gapW = tons / target - 1, gapY = close / B.plan_year - 1;
    const vs = (g, what) => (Math.abs(g) < 0.0005 ? `in line with ${what}` : `${d3.format(".1%")(Math.abs(g))} ${g < 0 ? "below" : "above"} ${what}`);
    const signed = (g) => (Math.abs(g) < 0.0005 ? "on plan" : d3.format("+.1%")(g));
    $("out").replaceChildren(
      EI.el("div", { class: "row" }, "Harvest per week", EI.el("b", {}, f.tons(tons))),
      EI.el("div", { class: "row" }, "Against weekly target", EI.el("b", {}, signed(gapW))),
      EI.el("div", { class: "row" }, "Cost per ton", EI.el("b", {}, f.money(cpt))),
      EI.el("div", { class: "row" }, "Year close", EI.el("b", {}, f.tons(close))),
      EI.el("div", { class: "row" }, "Against the year plan", EI.el("b", {}, signed(gapY))),
      EI.el("p", {}, `With these settings the operation harvests ${f.tons(tons)} a week, ${vs(gapW, "target")}, at ${f.money(cpt)} per ton. Held to the end of the year, 2026 closes at ${f.tons(close)}, ${vs(gapY, "plan")}.`));
    EI.state.set(Object.fromEntries([...sites.map((s) => [s.toLowerCase().replace(/ /g, "-"), inputs[`a-${s}`].value]), ["rate", inputs.rate.value]]));
  }
  // A scenario is a link too.
  // Read the whole scenario from the link before anything writes the link back.
  const fromLink = Object.fromEntries([...sites.map((s) => [`a-${s}`, EI.state.get(s.toLowerCase().replace(/ /g, "-"))]), ["rate", EI.state.get("rate")]]);
  Object.entries(fromLink).forEach(([id, v]) => { if (v) inputs[id].value = v; });
  Object.keys(fromLink).forEach((id) => inputs[id].dispatchEvent(new Event("input")));
});
""")

PAGES["operations"] = ("Operations", """
<section class="block intro">
  <div class="eyebrow">Working panel</div>
  <h1>Operations by site and stand</h1>
  <p class="sub">Every choice below is kept in the address bar. Copy the link and the person you send it to opens this exact view.</p>
  <span class="trust-slot"></span>
</section>
<section class="block">
  <div class="filters">
    <label>Site <select id="f-site"></select></label>
    <label>Stand <select id="f-stand"></select></label>
    <label>Metric <select id="f-metric">
      <option value="harvest">Harvest against target</option><option value="availability">Machine availability</option>
      <option value="cost_per_ton">Cost per ton</option><option value="delivered">Delivered to the mill</option></select></label>
    <label>Weeks <select id="f-weeks"><option value="13">Last 13</option><option value="26">Last 26</option><option value="52">Last 52</option><option value="all">All</option></select></label>
    <button class="btn" id="copy">Copy link to this view</button>
    <button class="btn" id="export">Export CSV</button>
  </div>
  <h2 id="title"></h2>
  <div class="legend" id="legend"></div>
  <div class="chart"><div id="main"></div></div>
</section>
<section class="block">
  <div class="grid-2">
    <div>
      <h2>Map of stands</h2>
      <p class="sub">Each stand colored by the chosen metric over the chosen weeks. Click a stand to open it.</p>
      <div class="chart"><div id="map"></div></div>
    </div>
    <div>
      <h2>Every stand, every week</h2>
      <p class="sub">A dark row is a stand with a habit. A dark column is a week that hit everyone.</p>
      <div class="chart scroll-x"><div id="calendar"></div></div>
    </div>
  </div>
</section>
<section class="block">
  <h2>Every stand on the same scale</h2>
  <p class="sub">Small charts share one vertical scale, so a stand out of line is visible at a glance.</p>
  <div class="multiples" id="multiples"></div>
</section>
<section class="block">
  <h2>Stands in the period</h2>
  <p class="sub">Click a column to sort. The export holds the weekly rows behind this table.</p>
  <div id="table"></div>
</section>
""", """
EI.page("operations", async () => {
  const [ops, cat] = await Promise.all([EI.load("operations"), EI.load("catalog")]);
  const rows = ops.rows.map((r) => Object.fromEntries(ops.columns.map((c, i) => [c, r[i]])));
  const f = EI.fmt, S = EI.state, $ = (id) => document.getElementById(id);
  const sum = (g, k) => d3.sum(g, (r) => r[k]);
  const metrics = {
    harvest: { name: "Harvest", agg: (g) => sum(g, "harvested_tons"), target: (g) => sum(g, "target_tons"), ratio: (g) => sum(g, "harvested_tons") / sum(g, "target_tons"), format: d3.format(",.0f"), ratioFormat: d3.format(".0%") },
    availability: { name: "Machine availability", agg: (g) => sum(g, "worked_hours") / sum(g, "available_hours"), format: d3.format(".0%") },
    cost_per_ton: { name: "Cost per ton", agg: (g) => sum(g, "cost") / sum(g, "harvested_tons"), format: (v) => `$${d3.format(",.2f")(v)}`, reverse: true },
    delivered: { name: "Delivered to the mill", agg: (g) => sum(g, "delivered_tons"), format: d3.format(",.0f") },
  };
  const sites = Object.keys(ops.sites);
  $("f-site").append(EI.el("option", { value: "" }, "All sites"), ...sites.map((s) => EI.el("option", { value: s }, s)));
  const fillStands = () => {
    const site = $("f-site").value, stands = site ? ops.sites[site] : [];
    $("f-stand").replaceChildren(EI.el("option", { value: "" }, site ? "All stands" : "Choose a site first"), ...stands.map((s) => EI.el("option", { value: s }, s)));
    $("f-stand").disabled = !site;
  };
  $("f-site").value = S.get("site"); fillStands(); $("f-stand").value = S.get("stand");
  $("f-metric").value = S.get("metric", "harvest"); $("f-weeks").value = S.get("weeks", "26");

  function draw() {
    const site = $("f-site").value, stand = $("f-stand").value, metric = $("f-metric").value, n = $("f-weeks").value;
    S.set({ site, stand, metric: metric === "harvest" ? "" : metric, weeks: n === "26" ? "" : n });
    const M = metrics[metric];
    const weeks = n === "all" ? ops.weeks : ops.weeks.slice(-Number(n));
    const inWeeks = new Set(weeks);
    const period = rows.filter((r) => inWeeks.has(r.week));
    const sel = period.filter((r) => (!site || r.site === site) && (!stand || r.stand === stand));
    const scope = stand || site || "All sites";
    $("title").textContent = `${M.name}, ${scope}, ${weeks.length} weeks to ${f.week(weeks[weeks.length - 1])}`;
    $("legend").replaceChildren(EI.el("span", {}, EI.el("i", { style: "background:var(--accent)" }), M.name),
      M.target ? EI.el("span", {}, EI.el("i", { style: "background:var(--target)" }), "Target") : "");
    const series = d3.groups(sel, (r) => r.week).map(([week, g]) => ({ week, value: M.agg(g), target: M.target ? M.target(g) : null }));
    Charts.trend($("main"), series, { valueKey: "value", targetKey: M.target ? "target" : null, format: M.format, height: 280, width: 1000,
      events: cat.events.filter((e) => !site || e.site === site || e.site === "All sites") });
    EI.asTable($("main"), [{ key: "week", label: "Week", format: f.shortWeek }, { key: "value", label: M.name, format: M.format }, ...(M.target ? [{ key: "target", label: "Target", format: M.format }] : [])], series);

    // Map and calendar: one value per stand, and one per stand and week. Harvest is shown against target.
    const val = M.ratio || M.agg, vfmt = M.ratioFormat || M.format;
    const byStandAll = d3.rollup(period, val, (r) => r.stand);
    const vals = [...byStandAll.values()];
    Charts.map($("map"), ops.shapes, Object.fromEntries(byStandAll), { format: vfmt, low: d3.quantile(vals, 0.05), high: d3.quantile(vals, 0.95), reverse: M.reverse, selected: stand,
      onClick: (d) => { $("f-site").value = d.site; fillStands(); $("f-stand").value = d.stand; draw(); } });
    const calRows = d3.flatRollup(site ? period.filter((r) => r.site === site) : period, val, (r) => r.stand, (r) => r.site, (r) => r.week);
    const cv = calRows.map((r) => r[3]);
    Charts.calendar($("calendar"), calRows, weeks, { format: vfmt, low: d3.quantile(cv, 0.03), high: d3.quantile(cv, 0.97), reverse: M.reverse,
      onClick: (r) => { $("f-site").value = r[1]; fillStands(); $("f-stand").value = r[0]; draw(); } });

    const byStand = d3.groups(sel, (r) => r.stand).sort((a, b) => d3.ascending(a[0], b[0]));
    const domain = d3.extent(byStand.flatMap(([, g]) => d3.groups(g, (r) => r.week).map(([, w]) => M.agg(w))));
    $("multiples").replaceChildren(...byStand.map(([s, g]) => {
      const v = d3.groups(g, (r) => r.week).map(([, w]) => M.agg(w)), box = EI.el("div");
      const card = EI.el("a", { class: "multiple", href: `?${new URLSearchParams({ site: g[0].site, stand: s, metric })}` }, EI.el("h4", {}, s, EI.el("span", {}, M.format(v[v.length - 1]))), box);
      Charts.spark(box, v, { domain });
      return card;
    }));
    const table = byStand.map(([s, g]) => ({ stand: s, site: g[0].site, harvested: sum(g, "harvested_tons"), target: sum(g, "target_tons"),
      gap: sum(g, "harvested_tons") / sum(g, "target_tons") - 1, availability: metrics.availability.agg(g), cpt: metrics.cost_per_ton.agg(g) }));
    EI.table($("table"), [
      { key: "stand", label: "Stand" }, { key: "site", label: "Site" },
      { key: "harvested", label: "Harvest (t)", format: d3.format(",.0f") }, { key: "target", label: "Target (t)", format: d3.format(",.0f") },
      { key: "gap", label: "Against target", format: d3.format("+.1%"), negative: (v) => v < -0.05 },
      { key: "availability", label: "Availability", format: d3.format(".0%"), negative: (v) => v < 0.75 },
      { key: "cpt", label: "Cost per ton", format: (v) => `$${d3.format(",.2f")(v)}` }], table);
    $("export").onclick = () => EI.csv(`operations-${scope.replace(/\\s+/g, "-").toLowerCase()}.csv`, ops.columns, sel);
  }
  $("f-site").addEventListener("change", () => { fillStands(); draw(); });
  ["f-stand", "f-metric", "f-weeks"].forEach((id) => $(id).addEventListener("change", draw));
  $("copy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(location.href); $("copy").textContent = "Link copied"; } catch { $("copy").textContent = "Copy the address bar"; }
    setTimeout(() => ($("copy").textContent = "Copy link to this view"), 2000);
  });
  draw();
});
""")

PAGES["cost"] = ("Cost", """
<section class="block intro">
  <div class="eyebrow" id="week"></div>
  <h1>Cost per ton</h1>
  <span class="trust-slot"></span>
  <div id="decisions"></div>
</section>
<section class="block narrative"><div id="story"></div></section>
<section class="block">
  <h2>Which cost line moved</h2>
  <p class="sub">Each site's cost per ton split by line: the usual level of the last eight weeks against this week.</p>
  <div class="chart"><div id="lines"></div></div>
</section>
<section class="block">
  <h2>Cost per ton by site, 26 weeks</h2>
  <p class="sub">The numbered marks are the cost events: the fuel price change and the new contractor rate.</p>
  <div class="chart"><div id="trend"></div></div>
</section>
""", """
EI.page("cost", async () => {
  const [c, cat] = await Promise.all([EI.load("cost"), EI.load("catalog")]);
  const f = EI.fmt, $ = (id) => document.getElementById(id);
  $("week").textContent = `Week of ${f.week(c.week)}`;
  $("story").append(...c.texts.map((t) => EI.el("p", {}, t)));
  EI.decisions($("decisions"), { metric: "cost_per_ton" });
  Charts.costLines($("lines"), c.lines, c.parts, { width: 1000 });
  EI.asTable($("lines"), [{ key: "site", label: "Site" }, ...c.parts.flatMap((p) => [{ key: `u_${p}`, label: `${p}, usual`, format: f.money }, { key: `n_${p}`, label: `${p}, this week`, format: f.money }])],
    c.lines.map((l) => ({ site: l.site, ...Object.fromEntries(c.parts.flatMap((p) => [[`u_${p}`, l.usual[p]], [`n_${p}`, l.now[p]]])) })));
  Charts.multiLine($("trend"), c.trend, c.sites, { format: (v) => `$${d3.format(".2f")(v)}`, events: cat.events.filter((e) => e.kind === "cost"), width: 1000 });
  EI.asTable($("trend"), [{ key: "week", label: "Week", format: f.shortWeek }, ...c.sites.map((s) => ({ key: s, label: s, format: f.money }))], c.trend);
});
""")

PAGES["maintenance"] = ("Maintenance", """
<section class="block intro">
  <div class="eyebrow" id="week"></div>
  <h1>Maintenance and machine availability</h1>
  <span class="trust-slot"></span>
  <div id="decisions"></div>
</section>
<section class="block narrative"><div id="story"></div></section>
<section class="block">
  <div class="grid-2">
    <div><h2>Why machines stopped last week</h2><p class="sub">Stopped hours by cause, largest first, with the running share.</p><div class="chart"><div id="pareto"></div></div></div>
    <div><h2>And over the last 13 weeks</h2><p class="sub">If the first bar is different here, last week was not the usual problem.</p><div class="chart"><div id="pareto13"></div></div></div>
  </div>
</section>
<section class="block">
  <h2>Stopped hours by site and cause, last week</h2>
  <div class="chart"><div id="stacked"></div></div>
</section>
<section class="block">
  <div class="grid-2">
    <div><h2>Availability by site, 26 weeks</h2><div class="chart"><div id="trend"></div></div></div>
    <div><h2>Every stand, every week</h2><p class="sub">Machine availability. Red is low.</p><div class="chart scroll-x"><div id="calendar"></div></div></div>
  </div>
</section>
""", """
EI.page("maintenance", async () => {
  const m = await EI.load("maintenance");
  const f = EI.fmt, $ = (id) => document.getElementById(id);
  $("week").textContent = `Week of ${f.week(m.week)}`;
  $("story").append(...m.texts.map((t) => EI.el("p", {}, t)));
  EI.decisions($("decisions"), { metric: "availability" });
  Charts.pareto($("pareto"), m.pareto_last);
  EI.asTable($("pareto"), [{ key: "cause", label: "Cause" }, { key: "hours", label: "Hours", format: d3.format(",.0f") }], m.pareto_last);
  Charts.pareto($("pareto13"), m.pareto_13);
  EI.asTable($("pareto13"), [{ key: "cause", label: "Cause" }, { key: "hours", label: "Hours", format: d3.format(",.0f") }], m.pareto_13);
  Charts.stacked($("stacked"), m.by_site, m.causes, { width: 1000 });
  EI.asTable($("stacked"), [{ key: "site", label: "Site" }, ...m.causes.map((c) => ({ key: c, label: c, format: d3.format(",.0f") })), { key: "down", label: "Total", format: d3.format(",.0f") }], m.by_site);
  const sites = Object.keys(m.trend[0]).filter((k) => k !== "week");
  Charts.multiLine($("trend"), m.trend, sites, { format: d3.format(".0%"), events: m.events });
  EI.asTable($("trend"), [{ key: "week", label: "Week", format: f.shortWeek }, ...sites.map((s) => ({ key: s, label: s, format: f.pct }))], m.trend);
  Charts.calendar($("calendar"), m.calendar.rows, m.calendar.weeks, { onClick: (r) => (location.href = `operations.html?site=${encodeURIComponent(r[1])}&stand=${r[0]}&metric=availability`) });
});
""")

PAGES["logistics"] = ("Logistics", """
<section class="block intro">
  <div class="eyebrow" id="week"></div>
  <h1>Deliveries and roadside stock</h1>
  <span class="trust-slot"></span>
</section>
<section class="block narrative"><div id="story"></div></section>
<section class="block">
  <h2>Harvested and delivered, 26 weeks</h2>
  <p class="sub">Deliveries follow harvest with a lag. A drop in harvest shows in deliveries a week later.</p>
  <div class="chart"><div id="trend"></div></div>
</section>
<section class="block">
  <div class="grid-2">
    <div><h2>Roadside stock by site</h2><div id="stock"></div></div>
    <div><h2>Stock over 26 weeks</h2><div class="chart"><div id="stocktrend"></div></div></div>
  </div>
</section>
""", """
EI.page("logistics", async () => {
  const l = await EI.load("logistics");
  const f = EI.fmt, $ = (id) => document.getElementById(id);
  $("week").textContent = `Week of ${f.week(l.week)}`;
  $("story").append(...l.texts.map((t) => EI.el("p", {}, t)));
  const rows = l.trend.map((r) => ({ week: r.week, Harvested: r.harvested, Delivered: r.delivered }));
  Charts.multiLine($("trend"), rows, ["Harvested", "Delivered"], { width: 1000 });
  EI.asTable($("trend"), [{ key: "week", label: "Week", format: f.shortWeek }, { key: "harvested", label: "Harvested", format: f.tons }, { key: "delivered", label: "Delivered", format: f.tons }], l.trend);
  EI.table($("stock"), [{ key: "site", label: "Site" }, { key: "stock", label: "Roadside stock", format: f.tons }, { key: "days", label: "Days of deliveries", format: d3.format(".1f") }], l.stock);
  const sites = l.stock.map((s) => s.site);
  Charts.multiLine($("stocktrend"), l.stock_trend, sites, { height: 240 });
});
""")

PAGES["decisions"] = ("Decisions", """
<section class="block intro">
  <div class="eyebrow">Decision log</div>
  <h1>What the meeting decided</h1>
  <p class="sub">Each decision links to the number that prompted it. Open ones appear next to their numbers on the other panels and in the brief.</p>
</section>
<section class="block">
  <ul class="list-plain" id="list"></ul>
</section>
""", """
EI.page("decisions", async () => {
  const cat = await EI.load("catalog");
  $("year-text").textContent = br.year.text;
  Charts.year($("year"), br.year, { events: cat.events });
  EI.asTable($("year"), [{ key: "week", label: "Week", format: f.shortWeek }, { key: "gap", label: "Ahead or behind plan (t)", format: d3.format("+,.0f") }], br.year.rows);
  const f = EI.fmt, page = { availability: "maintenance.html", cost_per_ton: "cost.html", harvest: "operations.html" };
  document.getElementById("list").append(...cat.decisions.map((d, i) => EI.el("li", { id: `d${i}` },
    EI.el("span", { class: `status ${d.status}` }, d.status), " ", EI.el("b", {}, d.decision),
    EI.el("small", {}, `Why: ${d.why}`),
    EI.el("small", {}, `Decided ${f.week(d.date)} · ${d.owner} · due ${f.week(d.due)} · `,
      EI.el("a", { href: `${page[d.metric]}${d.site === "All sites" ? "" : `?site=${encodeURIComponent(d.site)}`}` }, `${cat.metrics[d.metric].name}, ${d.site}`)))));
});
""")

PAGES["data"] = ("Data and trust", """
<section class="block intro">
  <div class="eyebrow">Data and trust</div>
  <h1>Where the numbers come from</h1>
  <p class="sub">When each source arrived against its promise, how each number is made, and every check this build ran.</p>
  <span class="trust-slot"></span>
</section>
<section class="block">
  <h2>Sources in this build</h2>
  <div id="sources"></div>
</section>
<section class="block">
  <h2>How each number is made</h2>
  <div id="metrics"></div>
</section>
<section class="block">
  <h2>Shared numbers, compared across panels</h2>
  <p class="sub">If any of these disagreed, this build would not have been published.</p>
  <div id="checks"></div>
</section>
""", """
EI.page("data", async () => {
  const [cat, st] = await Promise.all([EI.load("catalog"), EI.load("status")]);
  const $ = (id) => document.getElementById(id);
  EI.table($("sources"), [{ key: "name", label: "Source" }, { key: "promise", label: "Promise" }, { key: "arrived", label: "Arrived" },
    { key: "status", label: "Status" }, { key: "note", label: "Note" }],
    cat.sources.sources.map((s) => ({ ...s, note: s.partial || (s.status === "late" ? `${s.minutes_late} minutes late` : "") })));
  $("sources").querySelectorAll("td:nth-child(4)").forEach((td) => { const v = td.textContent; td.replaceChildren(EI.el("span", { class: `status ${v === "on time" ? "ok" : v}` }, v)); });
  $("metrics").append(...Object.entries(cat.metrics).map(([k, m]) => EI.el("div", { class: "list-plain" }, EI.el("li", { id: `metric-${k}` },
    EI.el("b", {}, m.name), EI.el("p", {}, m.rule), EI.el("ol", { class: "lineage" }, m.lineage.map((s) => EI.el("li", {}, s))),
    EI.el("small", {}, `Owner: ${m.owner} · Source: ${m.source}`)))));
  const panels = [...new Set(st.details.flatMap((d) => Object.keys(d.values)))];
  EI.table($("checks"), [{ key: "name", label: "Number" }, ...panels.map((p) => ({ key: p, label: p })), { key: "result", label: "Result" }],
    st.details.map((d) => ({ name: d.name, ...d.values, result: d.ok ? "match" : "MISMATCH" })));
});
""")

PAGES["report"] = ("Weekly report", """
<section class="block intro report-head">
  <div class="eyebrow" id="week"></div>
  <h1>Field operations, weekly report</h1>
  <p class="lead" id="headline"></p>
  <span class="trust-slot"></span>
  <p class="no-print"><button class="btn" id="print">Print or save as PDF</button></p>
</section>
<section class="block"><table class="data" id="kpis"></table></section>
<section class="block narrative"><h2>Why the number moved</h2><p id="decomposition"></p><p id="chain"></p></section>
<section class="block"><h2>From last week to this week</h2><div class="chart"><div id="bridge"></div></div></section>
<section class="block"><div class="grid-2"><div><h2>Highlights</h2><ul id="highlights"></ul></div><div><h2>Risks</h2><ul id="risks"></ul></div></div></section>
<section class="block narrative"><h2>Where the year is heading</h2><p id="forecast"></p></section>
<section class="block"><h2>Open decisions</h2><ul id="actions"></ul></section>
""", """
EI.page("report", async () => {
  const [b, ex, wk] = await Promise.all([EI.load("brief"), EI.load("executive"), EI.load("weekly")]);
  const f = EI.fmt, $ = (id) => document.getElementById(id), k = ex.kpis;
  $("week").textContent = `Week of ${f.week(b.week)}`;
  ["headline", "decomposition", "chain", "forecast"].forEach((x) => ($(x).textContent = b[x]));
  $("kpis").append(EI.el("tr", {}, ["Metric", "This week", "Reference", "What it says"].map((h) => EI.el("th", {}, h))),
    ...[["Harvest", f.tons(k.harvest.value), `target ${f.tons(k.harvest.target)}`, k.harvest.text],
        ["Machine availability", f.pct(k.availability.value), `usual ${f.pct(k.availability.usual)}`, k.availability.text],
        ["Cost per ton", f.money(k.cost_per_ton.value), `usual ${f.money(k.cost_per_ton.usual)}`, k.cost_per_ton.text],
        ["Delivered", f.tons(k.delivered.value), `harvested ${f.tons(k.delivered.harvested)}`, k.delivered.text]]
      .map((r) => EI.el("tr", {}, r.map((c, i) => EI.el("td", { style: i === 3 ? "text-align:left" : null }, c)))));
  Charts.bridge($("bridge"), { label: f.shortWeek(wk.prior_week), value: wk.total.prior }, wk.bridge.map((x) => ({ label: x.site, value: x.change })), { label: f.shortWeek(wk.week), value: wk.total.current });
  $("highlights").append(...b.highlights.map((t) => EI.el("li", {}, t)));
  $("risks").append(...b.risks.map((t) => EI.el("li", {}, t)));
  $("actions").append(...b.actions.map((d) => EI.el("li", {}, `${d.decision} ${d.owner}, due ${f.shortWeek(d.due)}.`)));
  $("print").addEventListener("click", () => window.print());
});
""")

if __name__ == "__main__":
    for key, (title, body, script) in PAGES.items():
        (SITE / f"{key}.html").write_text(shell(title, body.strip(), script.strip()))
    print(f"wrote {len(PAGES)} pages")
