// Shared components for every panel: the header and search, data loading, the address bar as state, number
// formats, the trust strip, the "About this panel" drawer, definitions with their lineage, open decisions,
// sortable tables, chart as table, CSV export, and presentation mode. No framework.

const EI = (() => {
  const PAGES = [
    { key: "index", href: "index.html", label: "Summary" },
    { key: "brief", href: "brief.html", label: "Brief" },
    { key: "weekly", href: "weekly.html", label: "What changed" },
    { key: "drivers", href: "drivers.html", label: "Drivers" },
    { key: "operations", href: "operations.html", label: "Operations" },
    { key: "cost", href: "cost.html", label: "Cost" },
    { key: "maintenance", href: "maintenance.html", label: "Maintenance" },
    { key: "logistics", href: "logistics.html", label: "Logistics" },
    { key: "decisions", href: "decisions.html", label: "Decisions" },
    { key: "data", href: "data.html", label: "Data" },
  ];

  const fmt = {
    tons: (v) => `${d3.format(",.0f")(v)} t`,
    pct: (v) => `${d3.format(".0f")(v * 100)}%`,
    money: (v) => `$${d3.format(",.2f")(v)}`,
    week: (iso) => d3.timeFormat("%b %-d, %Y")(new Date(iso + "T00:00:00")),
    shortWeek: (iso) => d3.timeFormat("%b %-d")(new Date(iso + "T00:00:00")),
  };

  const cache = {};
  function load(name) {
    if (!cache[name]) cache[name] = fetch(`data/${name}.json`).then((r) => r.json());
    return cache[name];
  }

  // The address bar holds the state of the screen, so a link opens on the same view.
  const state = {
    get(key, fallback = "") {
      const v = new URLSearchParams(location.search).get(key);
      return v === null ? fallback : v;
    },
    set(values) {
      const p = new URLSearchParams(location.search);
      Object.entries(values).forEach(([k, v]) => (v === "" || v == null ? p.delete(k) : p.set(k, v)));
      const qs = p.toString();
      history.replaceState(null, "", (qs ? `?${qs}` : location.pathname) + location.hash);
    },
  };

  function el(tag, attrs = {}, ...children) {
    const n = document.createElement(tag);
    Object.entries(attrs).forEach(([k, v]) => {
      if (v == null || v === false) return;
      if (k === "class") n.className = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v);
    });
    children.flat().forEach((c) => c != null && c !== "" && n.append(c instanceof Node ? c : document.createTextNode(c)));
    return n;
  }

  function header(panelKey) {
    const top = document.getElementById("top");
    const nav = el("nav", { class: "main", "aria-label": "Panels" },
      PAGES.map((p) => el("a", { href: p.href, "aria-current": p.key === panelKey ? "page" : null }, p.label)));
    top.replaceChildren(el("div", { class: "wrap bar" },
      el("a", { class: "brand", href: "index.html" }, "Field operations"),
      nav,
      el("div", { class: "tools" },
        el("button", { class: "btn", id: "search", title: "Search (Ctrl K)" }, "Search"),
        el("button", { class: "btn", id: "about" }, "About"),
        el("button", { class: "btn hide-sm", id: "present", title: "Presentation mode (P)" }, "Present"),
        el("a", { class: "btn hide-sm", href: "report.html" }, "Print"))));
    nav.querySelector('[aria-current="page"]')?.scrollIntoView({ inline: "center", block: "nearest" });
  }

  // The result of the build checks, shown on every page.
  async function trust(target) {
    const s = await load("status");
    const ok = s.shared_numbers_failed === 0 && s.narratives_failed === 0;
    target.className = `trust${ok ? "" : " bad"}`;
    target.replaceChildren(el("span", { class: "dot" }),
      ok ? `${s.shared_numbers_checked} shared numbers match across panels · ${s.narratives_checked} sentences checked against the data · ` : `${s.shared_numbers_failed} shared numbers disagree · do not use this build · `,
      el("a", { href: "data.html" }, s.sources_not_on_time ? `${s.sources_not_on_time} sources not on time` : "all sources on time"));
  }

  // Click ⓘ to see how a number is made: rule, owner, source, and the path from source to panel.
  let pop;
  async function definition(button, key) {
    const cat = await load("catalog");
    const m = cat.metrics[key];
    pop?.remove();
    const r = button.getBoundingClientRect();
    pop = el("div", { class: "pop", role: "dialog" },
      el("b", {}, m.name), m.rule,
      el("ol", { class: "lineage" }, m.lineage.map((s) => el("li", {}, s))),
      el("small", {}, `Owner: ${m.owner} · Source: ${m.source} · `, el("a", { href: `data.html#metric-${key}` }, "how it is made")));
    pop.style.left = `${Math.max(8, Math.min(r.left + scrollX, innerWidth - 340))}px`;
    pop.style.top = `${r.bottom + scrollY + 6}px`;
    document.body.append(pop);
    setTimeout(() => document.addEventListener("click", (e) => { if (!pop?.contains(e.target)) pop?.remove(); }, { once: true }));
  }
  function infoButton(key) {
    const b = el("button", { class: "info", "aria-label": "How this number is made", title: "How this number is made" }, "ⓘ");
    b.addEventListener("click", (e) => { e.stopPropagation(); definition(b, key); });
    return b;
  }

  // The panel carries its own notebook: how to read it, the definitions, what is pending, and what comes next.
  async function about(panelKey) {
    const cat = await load("catalog");
    const p = cat.panels[panelKey];
    const tabs = {
      "How to read": () => el("div", {}, el("p", {}, p.purpose), el("ul", {}, p.how_to_read.map((t) => el("li", {}, t)))),
      Definitions: () => el("dl", {}, Object.entries(cat.metrics).flatMap(([k, m]) => [
        el("dt", {}, m.name), el("dd", {}, m.rule), el("dd", {}, `Owner: ${m.owner} · Source: ${m.source}`)])),
      "Open items": () => p.open_items.length ? el("ul", {}, p.open_items.map((t) => el("li", {}, t))) : el("p", {}, "Nothing open."),
      Ideas: () => el("ul", {}, p.ideas.map((t) => el("li", {}, t))),
      Decisions: () => {
        const open = cat.decisions.filter((d) => d.status === "open");
        return el("div", {}, open.map((d) => el("p", {}, el("b", {}, d.decision), el("br"), `${d.owner} · due ${fmt.shortWeek(d.due)}`)),
          el("a", { href: "decisions.html" }, "All decisions"));
      },
    };
    const body = el("div", { class: "body" });
    const tabBar = el("div", { class: "tabs", role: "tablist" });
    Object.keys(tabs).forEach((name, i) => {
      const b = el("button", { role: "tab", "aria-selected": i === 0 ? "true" : "false" }, name);
      b.addEventListener("click", () => {
        tabBar.querySelectorAll("button").forEach((x) => x.setAttribute("aria-selected", "false"));
        b.setAttribute("aria-selected", "true");
        body.replaceChildren(tabs[name]());
      });
      tabBar.append(b);
    });
    body.append(tabs["How to read"]());
    const close = el("button", { class: "btn" }, "Close");
    const dlg = el("dialog", { class: "about" }, el("header", {}, el("h2", {}, `About: ${p.title}`), close), tabBar, body);
    close.addEventListener("click", () => dlg.close());
    dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    document.body.append(dlg);
    return dlg;
  }

  // Search across panels, metrics, sites, stands, and decisions. Ctrl K or / to open.
  async function search() {
    const cat = await load("catalog");
    const items = [
      ...PAGES.map((p) => ({ kind: "Panel", label: cat.panels[p.key]?.title || p.label, href: p.href })),
      ...Object.entries(cat.metrics).map(([k, m]) => ({ kind: "Metric", label: m.name, href: `data.html#metric-${k}`, extra: m.rule })),
      ...Object.keys(cat.sites).map((s) => ({ kind: "Site", label: s, href: `operations.html?site=${encodeURIComponent(s)}` })),
      ...Object.entries(cat.sites).flatMap(([s, stands]) => stands.map((st) => ({ kind: "Stand", label: `${st}, ${s}`, href: `operations.html?site=${encodeURIComponent(s)}&stand=${st}` }))),
      ...cat.decisions.map((d, i) => ({ kind: "Decision", label: d.decision, href: `decisions.html#d${i}` })),
    ];
    const input = el("input", { type: "search", placeholder: "Search panels, metrics, sites, stands, decisions", "aria-label": "Search" });
    const list = el("ul", { class: "results" });
    const dlg = el("dialog", { class: "palette" }, input, list);
    let sel = 0, shown = [];
    const draw = () => {
      const q = input.value.trim().toLowerCase();
      const score = (i) => { const l = i.label.toLowerCase(); return l.startsWith(q) ? 0 : l.includes(` ${q}`) ? 1 : 2; };
      shown = (q ? items.filter((i) => `${i.label} ${i.kind} ${i.extra || ""}`.toLowerCase().includes(q)).sort((x, y) => score(x) - score(y)) : items.slice(0, 10)).slice(0, 12);
      sel = Math.min(sel, Math.max(0, shown.length - 1));
      list.replaceChildren(...shown.map((i, j) => el("li", { "aria-selected": j === sel ? "true" : "false" },
        el("a", { href: i.href }, el("span", { class: "kind" }, i.kind), i.label))));
    };
    input.addEventListener("input", () => { sel = 0; draw(); });
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { sel = Math.min(sel + 1, shown.length - 1); draw(); e.preventDefault(); }
      if (e.key === "ArrowUp") { sel = Math.max(sel - 1, 0); draw(); e.preventDefault(); }
      if (e.key === "Enter" && shown[sel]) location.href = shown[sel].href;
    });
    dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    document.body.append(dlg);
    const open = () => { input.value = ""; sel = 0; draw(); dlg.showModal(); input.focus(); };
    document.addEventListener("keydown", (e) => {
      if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !e.target.matches("input, select, textarea"))) { e.preventDefault(); open(); }
    });
    return open;
  }

  // Open decisions for a metric or a site, shown next to the number that prompted them.
  async function decisions(target, { metric, site } = {}) {
    const cat = await load("catalog");
    const open = cat.decisions.map((d, i) => ({ ...d, i })).filter((d) => d.status === "open" && (!metric || d.metric === metric) && (!site || d.site === site));
    target.replaceChildren(...open.map((d) => el("div", { class: "decision" },
      el("span", { class: "tag" }, "Decision"), el("a", { href: `decisions.html#d${d.i}` }, d.decision),
      el("small", {}, `${d.owner} · due ${fmt.shortWeek(d.due)}`))));
    if (!open.length) target.remove();
  }

  // A table that sorts by any column.
  function table(target, columns, rows) {
    let sortKey = null, dir = -1;
    const t = el("table", { class: "data" });
    const draw = () => {
      const data = sortKey ? [...rows].sort((a, b) => d3.ascending(a[sortKey], b[sortKey]) * dir) : rows;
      const head = el("tr", {}, columns.map((c) => {
        const th = el("th", { scope: "col" }, c.label);
        if (c.key === sortKey) th.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");
        th.addEventListener("click", () => { dir = sortKey === c.key ? -dir : -1; sortKey = c.key; draw(); });
        return th;
      }));
      const body = data.map((r) => el("tr", {}, columns.map((c) => {
        const v = r[c.key];
        const td = el("td", {}, v == null ? "" : c.format ? c.format(v) : v);
        if (c.negative && v != null && c.negative(v)) td.className = "neg";
        return td;
      })));
      t.replaceChildren(el("thead", {}, head), el("tbody", {}, body));
    };
    draw();
    target.replaceChildren(el("div", { class: "scroll-x" }, t));
  }

  // Every chart can be read as a table: for screen readers, for copying, and for people who prefer numbers.
  function asTable(chartEl, columns, rows) {
    const holder = chartEl.parentElement.querySelector(":scope > .as-table") || el("div", { class: "as-table", hidden: true });
    chartEl.after(holder);
    let btn = chartEl.parentElement.querySelector(":scope > .toggle");
    if (!btn) {
      btn = el("button", { class: "toggle", "aria-pressed": "false" }, "View as table");
      chartEl.before(btn);
    }
    btn.onclick = () => {
      const on = btn.getAttribute("aria-pressed") !== "true";
      btn.setAttribute("aria-pressed", String(on));
      btn.textContent = on ? "View as chart" : "View as table";
      holder.hidden = !on; chartEl.hidden = on;
      if (on) table(holder, columns, rows);
    };
  }

  function csv(filename, columns, rows) {
    const esc = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : v);
    const text = [columns.join(","), ...rows.map((r) => columns.map((c) => esc(r[c])).join(","))].join("\n");
    const a = el("a", { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: filename });
    document.body.append(a); a.click(); a.remove();
  }

  // Presentation mode: every section becomes a slide. P to start, arrows to move, Esc to leave.
  function presentation() {
    const blocks = () => [...document.querySelectorAll("section.block")];
    let i = 0;
    const show = () => blocks().forEach((b, j) => b.classList.toggle("current", j === i));
    const start = () => { i = 0; document.body.classList.add("present"); show(); state.set({ present: "1" }); };
    const stop = () => { document.body.classList.remove("present"); state.set({ present: "" }); };
    document.addEventListener("keydown", (e) => {
      if (e.target.matches("input, select, textarea") || document.querySelector("dialog[open]")) return;
      const on = document.body.classList.contains("present");
      if (e.key === "p" || e.key === "P") return on ? stop() : start();
      if (!on) return;
      if (e.key === "Escape") stop();
      if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(e.key)) { i = Math.min(i + 1, blocks().length - 1); show(); e.preventDefault(); }
      if (["ArrowLeft", "ArrowUp", "PageUp"].includes(e.key)) { i = Math.max(i - 1, 0); show(); e.preventDefault(); }
    });
    document.body.append(el("div", { class: "present-hint" }, "← → to move · Esc to leave"));
    return { start, active: () => state.get("present") === "1" };
  }

  // Common frame for every page.
  async function page(panelKey, render) {
    header(panelKey);
    const pres = presentation();
    document.getElementById("present")?.addEventListener("click", pres.start);
    const [dlg, openSearch] = await Promise.all([about(panelKey), search()]);
    document.getElementById("about")?.addEventListener("click", () => dlg.showModal());
    document.getElementById("search")?.addEventListener("click", openSearch);
    document.querySelectorAll(".trust-slot").forEach((t) => trust(t));
    await render();
    if (pres.active()) pres.start();
    if (location.hash) document.querySelector(location.hash)?.scrollIntoView();
  }

  return { fmt, load, state, el, infoButton, table, asTable, csv, decisions, page };
})();
