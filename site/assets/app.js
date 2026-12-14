// Shared components for every panel: data loading, the address bar as state, number formats, the trust strip,
// the "About this panel" drawer, definitions on click, sortable tables, CSV export, and presentation mode.
// No framework. Each page loads this file, d3, and charts.js, then calls EI.page(...).

const EI = (() => {
  const fmt = {
    tons: (v) => `${d3.format(",.0f")(v)} t`,
    pct: (v) => `${d3.format(".0f")(v * 100)}%`,
    money: (v) => `$${d3.format(",.2f")(v)}`,
    num: (v) => d3.format(",.1f")(v),
    week: (iso) => d3.timeFormat("%b %-d, %Y")(new Date(iso + "T00:00:00")),
    shortWeek: (iso) => d3.timeFormat("%b %-d")(new Date(iso + "T00:00:00")),
  };

  const cache = {};
  async function load(name) {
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
      history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
    },
  };

  function el(tag, attrs = {}, ...children) {
    const n = document.createElement(tag);
    Object.entries(attrs).forEach(([k, v]) => {
      if (k === "class") n.className = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v);
    });
    children.flat().forEach((c) => n.append(c instanceof Node ? c : document.createTextNode(c)));
    return n;
  }

  // The result of the build checks, shown on every page.
  async function trust(target) {
    const s = await load("status");
    const ok = s.shared_numbers_failed === 0 && s.narratives_failed === 0;
    target.className = `trust${ok ? "" : " bad"}`;
    target.replaceChildren(
      el("span", { class: "dot" }),
      ok
        ? `${s.shared_numbers_checked} shared numbers match across panels · every number in the text checked · built ${s.built_at}`
        : `${s.shared_numbers_failed} shared numbers disagree · do not use this build`
    );
    target.title = s.details.map((d) => `${d.ok ? "✓" : "✗"} ${d.name}: ${Object.entries(d.values).map(([k, v]) => `${k} ${v}`).join(", ")}`).join("\n");
  }

  // Click a metric name to see its rule, owner, and source.
  let pop;
  async function definition(button, key) {
    const cat = await load("catalog");
    const m = cat.metrics[key];
    pop?.remove();
    const r = button.getBoundingClientRect();
    pop = el("div", { class: "pop", role: "dialog" },
      el("b", {}, m.name), m.rule, el("small", {}, `Owner: ${m.owner} · Source: ${m.source}`));
    pop.style.left = `${Math.min(r.left + scrollX, innerWidth - 340)}px`;
    pop.style.top = `${r.bottom + scrollY + 6}px`;
    document.body.append(pop);
    setTimeout(() => document.addEventListener("click", () => pop?.remove(), { once: true }));
  }
  function infoButton(key) {
    const b = el("button", { class: "info", "aria-label": "How this number is calculated", title: "How this number is calculated" }, "ⓘ");
    b.addEventListener("click", (e) => { e.stopPropagation(); definition(b, key); });
    return b;
  }

  // The panel carries its own notebook: how to read it, the definitions, what is pending, and what comes next.
  async function about(panelKey) {
    const cat = await load("catalog");
    const p = cat.panels[panelKey];
    const tabs = {
      "How to read": () => el("div", {}, el("p", {}, p.purpose), el("ul", {}, p.how_to_read.map((t) => el("li", {}, t)))),
      Definitions: () => el("dl", {}, Object.values(cat.metrics).flatMap((m) => [
        el("dt", {}, m.name), el("dd", {}, m.rule), el("dd", {}, `Owner: ${m.owner} · Source: ${m.source}`)])),
      "Open items": () => el("ul", {}, p.open_items.map((t) => el("li", {}, t))),
      Ideas: () => el("ul", {}, p.ideas.map((t) => el("li", {}, t))),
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
    const dlg = el("dialog", { class: "about" },
      el("header", {}, el("h2", {}, `About: ${p.title}`), close), tabBar, body);
    close.addEventListener("click", () => dlg.close());
    dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    document.body.append(dlg);
    return dlg;
  }

  // A table that sorts by any column and exports what is on screen.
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
        const td = el("td", {}, c.format ? c.format(r[c.key]) : r[c.key]);
        if (c.negative && c.negative(r[c.key])) td.className = "neg";
        return td;
      })));
      t.replaceChildren(el("thead", {}, head), el("tbody", {}, body));
    };
    draw();
    target.replaceChildren(t);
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
      if (e.target.matches("input, select, textarea")) return;
      const on = document.body.classList.contains("present");
      if (e.key === "p" || e.key === "P") return on ? stop() : start();
      if (!on) return;
      if (e.key === "Escape") stop();
      if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(e.key)) { i = Math.min(i + 1, blocks().length - 1); show(); e.preventDefault(); }
      if (["ArrowLeft", "ArrowUp", "PageUp"].includes(e.key)) { i = Math.max(i - 1, 0); show(); e.preventDefault(); }
    });
    document.body.append(el("div", { class: "present-hint" }, "← → to move · Esc to leave"));
    return { start, stop, active: () => state.get("present") === "1" };
  }

  // Common frame for every page.
  async function page(panelKey, render) {
    document.querySelector(`nav.main a[data-panel="${panelKey}"]`)?.setAttribute("aria-current", "page");
    const pres = presentation();
    document.getElementById("present")?.addEventListener("click", pres.start);
    const dlg = await about(panelKey);
    document.getElementById("about")?.addEventListener("click", () => dlg.showModal());
    const t = document.getElementById("trust");
    if (t) trust(t);
    await render();
    if (pres.active()) pres.start();
  }

  return { fmt, load, state, el, infoButton, table, csv, page };
})();
