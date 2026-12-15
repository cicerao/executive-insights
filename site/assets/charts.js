// Charts written for the decision each panel supports. A BI tool gives a gallery of chart types; these are the
// shapes these questions needed: a bullet against target, a bridge that explains a change, a trend with its target,
// last year, and the events that bend it, small multiples on one scale, a Pareto of causes, a calendar of every
// stand and week, a map of stands, a learned relation with its fit, and a projection with its range.

const Charts = (() => {
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const parse = (iso) => new Date(iso + "T00:00:00");
  const PALETTE = ["--s1", "--s2", "--s3", "--s4"];

  function svg(target, width, height) {
    target.replaceChildren();
    return d3.select(target).append("svg").attr("viewBox", `0 0 ${width} ${height}`).attr("role", "img");
  }

  function weekTicks(rows, key = "week", max = 7) {
    const step = Math.ceil(rows.length / max);
    return rows.filter((_, i) => (rows.length - 1 - i) % step === 0).map((r) => parse(r[key]));
  }

  // Vertical marks for the events that explain a bend in the line.
  function annotate(s, x, events, top, bottom) {
    if (!events?.length) return [];
    const [d0, d1] = x.domain();
    const shown = events.filter((e) => parse(e.week) >= d0 && parse(e.week) <= d1);
    const g = s.append("g").attr("class", "events");
    shown.forEach((e, i) => {
      const xe = x(parse(e.week));
      g.append("line").attr("x1", xe).attr("x2", xe).attr("y1", top).attr("y2", bottom).attr("stroke", css("--muted")).attr("stroke-dasharray", "2 3");
      g.append("circle").attr("cx", xe).attr("cy", top).attr("r", 8).attr("fill", css("--card")).attr("stroke", css("--muted"));
      g.append("text").attr("x", xe).attr("y", top + 4).attr("text-anchor", "middle").style("font-size", "11px").style("fill", css("--ink")).text(i + 1);
      g.append("title").text(`${e.label} (${e.site})`);
    });
    return shown;
  }

  function eventLegend(target, shown) {
    if (!shown?.length) return;
    const ol = document.createElement("ol");
    ol.className = "event-list";
    shown.forEach((e) => { const li = document.createElement("li"); li.textContent = `${e.label}, ${e.site}, week of ${EI.fmt.shortWeek(e.week)}`; ol.append(li); });
    target.append(ol);
  }

  // Actual against target, one bar per row. Built for "which site is behind plan, and by how much".
  function bullets(target, rows, { onClick } = {}) {
    const w = 460, rowH = 50, m = { l: 104, r: 54, t: 8, b: 16 };
    const s = svg(target, w, m.t + m.b + rows.length * rowH);
    const x = d3.scaleLinear([0, d3.max(rows, (r) => Math.max(r.value, r.target)) * 1.08], [m.l, w - m.r]);
    const g = s.selectAll("g.row").data(rows).join("g").attr("transform", (_, i) => `translate(0,${m.t + i * rowH})`)
      .style("cursor", onClick ? "pointer" : null).on("click", (_, d) => onClick && onClick(d));
    g.append("text").attr("x", m.l - 10).attr("y", rowH / 2).attr("text-anchor", "end").attr("dominant-baseline", "middle")
      .style("fill", css("--ink")).style("font-size", "14px").text((d) => d.label);
    g.append("rect").attr("x", m.l).attr("y", rowH / 2 - 11).attr("height", 22).attr("width", (d) => x(d.target) - m.l).attr("fill", css("--line"));
    g.append("rect").attr("x", m.l).attr("y", rowH / 2 - 5).attr("height", 10).attr("width", (d) => x(d.value) - m.l)
      .attr("fill", (d) => (d.value < 0.95 * d.target ? css("--warn") : css("--accent")));
    g.append("line").attr("x1", (d) => x(d.target)).attr("x2", (d) => x(d.target)).attr("y1", rowH / 2 - 14).attr("y2", rowH / 2 + 14)
      .attr("stroke", css("--ink")).attr("stroke-width", 2);
    g.append("text").attr("x", w - m.r + 8).attr("y", rowH / 2).attr("dominant-baseline", "middle").style("font-size", "14px")
      .text((d) => d3.format("+.0%")(d.value / d.target - 1));
    g.append("title").text((d) => `${d.label}: ${d3.format(",.0f")(d.value)} against a target of ${d3.format(",.0f")(d.target)}`);
  }

  // A bridge from one total to another, one step per part. Built for "what moved the number".
  function bridge(target, start, steps, end, { format = d3.format(",.0f"), signed = d3.format("+,.0f"), width = 640 } = {}) {
    const w = width, h = 300, m = { l: 56, r: 16, t: 20, b: 40 };
    const s = svg(target, w, h);
    const bars = [{ label: start.label, y0: 0, y1: start.value, kind: "total" }];
    let run = start.value;
    steps.forEach((st) => { bars.push({ label: st.label, y0: run, y1: run + st.value, kind: st.value < 0 ? "down" : "up", value: st.value }); run += st.value; });
    bars.push({ label: end.label, y0: 0, y1: end.value, kind: "total" });
    // The axis starts near the lowest level reached, so a small step is visible. A note under the chart says so.
    const levels = bars.flatMap((b) => (b.kind === "total" ? [b.y1] : [b.y0, b.y1]));
    const lo = d3.min(levels), hi = d3.max(levels);
    const y = d3.scaleLinear([Math.max(0, lo - (hi - lo) * 1.2), hi + (hi - lo) * 0.35], [h - m.b, m.t]).nice();
    const x = d3.scaleBand(bars.map((b) => b.label), [m.l, w - m.r]).padding(0.28);
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(format));
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickSize(0)).selectAll("text").attr("dy", "1.2em");
    const colour = { total: css("--target"), up: css("--accent"), down: css("--warn") };
    s.selectAll("rect.bar").data(bars).join("rect").attr("x", (b) => x(b.label)).attr("width", x.bandwidth()).attr("fill", (b) => colour[b.kind])
      .attr("y", (b) => (b.kind === "total" ? y(b.y1) : y(Math.max(b.y0, b.y1))))
      .attr("height", (b) => (b.kind === "total" ? y(y.domain()[0]) - y(b.y1) : Math.max(1, Math.abs(y(b.y0) - y(b.y1)))));
    s.selectAll("text.val").data(bars).join("text").attr("x", (b) => x(b.label) + x.bandwidth() / 2).attr("text-anchor", "middle")
      .attr("y", (b) => y(Math.max(b.y0, b.y1)) - 6).style("fill", css("--ink"))
      .text((b) => (b.kind === "total" ? format(b.y1) : signed(b.value)));
  }

  // Weekly lines with an optional target and last year, and the events that bend them.
  function trend(target, rows, { valueKey, targetKey, lastYearKey, format = d3.format(",.0f"), height = 270, events, width = 640 } = {}) {
    const w = width, h = height, m = { l: 56, r: 30, t: 24, b: 28 };
    const s = svg(target, w, h);
    const x = d3.scaleTime(d3.extent(rows, (d) => parse(d.week)), [m.l, w - m.r]);
    const vals = rows.flatMap((r) => [r[valueKey], targetKey ? r[targetKey] : null, lastYearKey ? r[lastYearKey] : null]).filter((v) => v != null);
    const y = d3.scaleLinear([d3.min(vals) * 0.94, d3.max(vals) * 1.04], [h - m.b, m.t]).nice();
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickValues(weekTicks(rows)).tickFormat(d3.timeFormat("%b %-d")));
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(format));
    const line = (key) => d3.line().defined((d) => d[key] != null).x((d) => x(parse(d.week))).y((d) => y(d[key]));
    if (lastYearKey) s.append("path").datum(rows).attr("fill", "none").attr("stroke", css("--ly")).attr("stroke-width", 1.5).attr("d", line(lastYearKey));
    if (targetKey) s.append("path").datum(rows).attr("fill", "none").attr("stroke", css("--target")).attr("stroke-dasharray", "4 4").attr("stroke-width", 1.5).attr("d", line(targetKey));
    s.append("path").datum(rows).attr("fill", "none").attr("stroke", css("--accent")).attr("stroke-width", 2.2).attr("d", line(valueKey));
    const last = rows[rows.length - 1];
    s.append("circle").attr("cx", x(parse(last.week))).attr("cy", y(last[valueKey])).attr("r", 4).attr("fill", css("--accent"));
    s.append("text").attr("x", x(parse(last.week)) - 6).attr("y", y(last[valueKey]) - 10).attr("text-anchor", "end").style("fill", css("--ink")).text(format(last[valueKey]));
    eventLegend(target, annotate(s, x, events, m.t - 8, h - m.b));
  }

  // One line per site, same scale. Built for "is it one site or all of them".
  function multiLine(target, rows, keys, { format = d3.format(",.0f"), height = 270, events, width = 640 } = {}) {
    const w = width, h = height, m = { l: 56, r: 130, t: 24, b: 28 };
    const s = svg(target, w, h);
    const x = d3.scaleTime(d3.extent(rows, (d) => parse(d.week)), [m.l, w - m.r]);
    const y = d3.scaleLinear(d3.extent(rows.flatMap((r) => keys.map((k) => r[k]))), [h - m.b, m.t]).nice();
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickValues(weekTicks(rows)).tickFormat(d3.timeFormat("%b %-d")));
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(format));
    const last = rows[rows.length - 1];
    const labels = keys.map((k, i) => ({ k, i, y: y(last[k]) })).sort((a, b) => a.y - b.y);
    labels.forEach((l, j) => { if (j && l.y - labels[j - 1].y < 14) l.y = labels[j - 1].y + 14; });
    keys.forEach((k, i) => {
      const col = css(PALETTE[i % PALETTE.length]);
      s.append("path").datum(rows).attr("fill", "none").attr("stroke", col).attr("stroke-width", 2).attr("d", d3.line().x((d) => x(parse(d.week))).y((d) => y(d[k])));
    });
    labels.forEach((l) => s.append("text").attr("x", w - m.r + 6).attr("y", l.y).attr("dominant-baseline", "middle")
      .style("fill", css(PALETTE[l.i % PALETTE.length])).style("font-size", "12px").text(`${l.k} ${format(last[l.k])}`));
    eventLegend(target, annotate(s, x, events, m.t - 8, h - m.b));
  }

  // A tiny line for a card or a small multiple. All multiples share one y scale so they compare honestly.
  function spark(target, values, { domain, width = 220, height = 46, flagLast = false } = {}) {
    const s = svg(target, width, height);
    const x = d3.scaleLinear([0, values.length - 1], [2, width - 6]);
    const y = d3.scaleLinear(domain || d3.extent(values), [height - 4, 4]);
    s.append("path").datum(values).attr("fill", "none").attr("stroke", css("--accent")).attr("stroke-width", 1.6).attr("d", d3.line().x((_, i) => x(i)).y((v) => y(v)));
    s.append("circle").attr("cx", x(values.length - 1)).attr("cy", y(values[values.length - 1])).attr("r", 3).attr("fill", flagLast ? css("--warn") : css("--accent"));
  }

  // Causes ranked, with the running share. Built for "what to fix first".
  function pareto(target, items, { label = (d) => d.cause, value = (d) => d.hours, unit = "h" } = {}) {
    const w = 640, h = 280, m = { l: 64, r: 44, t: 16, b: 40 };
    const s = svg(target, w, h);
    const total = d3.sum(items, value);
    let run = 0;
    const data = items.map((d) => ({ d, v: value(d), cum: (run += value(d)) / total }));
    const x = d3.scaleBand(data.map((r) => label(r.d)), [m.l, w - m.r]).padding(0.25);
    const y = d3.scaleLinear([0, d3.max(data, (r) => r.v) * 1.1], [h - m.b, m.t]).nice();
    const y2 = d3.scaleLinear([0, 1], [h - m.b, m.t]);
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickSize(0)).selectAll("text").attr("dy", "1.2em");
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((v) => `${d3.format(",")(v)} ${unit}`));
    s.append("g").attr("class", "axis").attr("transform", `translate(${w - m.r},0)`).call(d3.axisRight(y2).ticks(4).tickFormat(d3.format(".0%")));
    s.selectAll("rect").data(data).join("rect").attr("x", (r) => x(label(r.d))).attr("width", x.bandwidth())
      .attr("y", (r) => y(r.v)).attr("height", (r) => y(0) - y(r.v)).attr("fill", (_, i) => (i === 0 ? css("--warn") : css("--target")));
    s.append("path").datum(data).attr("fill", "none").attr("stroke", css("--ink")).attr("stroke-width", 1.5)
      .attr("d", d3.line().x((r) => x(label(r.d)) + x.bandwidth() / 2).y((r) => y2(r.cum)));
    s.selectAll("circle").data(data).join("circle").attr("cx", (r) => x(label(r.d)) + x.bandwidth() / 2).attr("cy", (r) => y2(r.cum)).attr("r", 3).attr("fill", css("--ink"));
  }

  // Every stand and every week at once. Built for "is it one stand with a habit, or one week that hit everyone".
  function calendar(target, rows, weeks, { value = (r) => r[3], format = d3.format(".0%"), low = 0.62, high = 0.95, reverse = false, onClick } = {}) {
    const stands = [...new Set(rows.map((r) => r[0]))].sort();
    const cell = 18, m = { l: 64, r: 10, t: 40, b: 10 };
    const w = m.l + m.r + weeks.length * cell, h = m.t + m.b + stands.length * cell;
    const s = svg(target, w, h);
    const ramp = d3.interpolateRgb(css("--warn"), css("--accent"));
    const color = (v) => { const t = Math.max(0, Math.min(1, (v - low) / (high - low))); return ramp(reverse ? 1 - t : t); };
    const x = d3.scaleBand(weeks, [m.l, w - m.r]).padding(0.08);
    const y = d3.scaleBand(stands, [m.t, h - m.b]).padding(0.08);
    s.selectAll("rect").data(rows).join("rect").attr("x", (r) => x(r[2])).attr("y", (r) => y(r[0])).attr("width", x.bandwidth()).attr("height", y.bandwidth())
      .attr("rx", 2).attr("fill", (r) => color(value(r))).style("cursor", onClick ? "pointer" : null).on("click", (_, r) => onClick && onClick(r))
      .append("title").text((r) => `${r[0]}, week of ${EI.fmt.shortWeek(r[2])}: ${format(value(r))}`);
    s.selectAll("text.st").data(stands).join("text").attr("x", m.l - 6).attr("y", (d) => y(d) + y.bandwidth() / 2).attr("text-anchor", "end")
      .attr("dominant-baseline", "middle").style("font-size", "11px").text((d) => d);
    s.selectAll("text.wk").data(weeks.filter((_, i) => i % 4 === 0)).join("text").attr("x", (d) => x(d) + x.bandwidth() / 2).attr("y", m.t - 10)
      .attr("text-anchor", "middle").style("font-size", "11px").text((d) => EI.fmt.shortWeek(d));
  }

  // Stands colored by a metric. Built for "where on the ground is the problem".
  function map(target, shapes, values, { format, low, high, reverse = false, onClick, selected } = {}) {
    const w = 640, h = 420, pad = 20;
    const s = svg(target, w, h);
    const xs = shapes.flatMap((sh) => sh.points.map((p) => p[0])), ys = shapes.flatMap((sh) => sh.points.map((p) => p[1]));
    const x = d3.scaleLinear(d3.extent(xs), [pad, w - pad]), y = d3.scaleLinear(d3.extent(ys), [pad + 16, h - pad]);
    const ramp = d3.interpolateRgb(css("--warn"), css("--accent"));
    const color = (v) => { const t = Math.max(0, Math.min(1, (v - low) / (high - low))); return ramp(reverse ? 1 - t : t); };
    const g = s.selectAll("g.stand").data(shapes).join("g").style("cursor", onClick ? "pointer" : null).on("click", (_, d) => onClick && onClick(d));
    g.append("path").attr("d", (d) => d3.line()(d.points.map((p) => [x(p[0]), y(p[1])])) + "Z")
      .attr("fill", (d) => (values[d.stand] == null ? css("--line") : color(values[d.stand])))
      .attr("stroke", (d) => (selected && d.stand === selected ? css("--ink") : css("--bg"))).attr("stroke-width", (d) => (selected && d.stand === selected ? 3 : 2));
    g.append("text").attr("x", (d) => x(d3.mean(d.points, (p) => p[0]))).attr("y", (d) => y(d3.mean(d.points, (p) => p[1]))).attr("text-anchor", "middle")
      .style("font-size", "11px").style("fill", "#fff").style("font-weight", 600)
      .selectAll("tspan").data((d) => [d.stand, values[d.stand] == null ? "" : format(values[d.stand])]).join("tspan")
      .attr("x", function () { return this.parentNode.getAttribute("x"); }).attr("dy", (_, i) => (i ? "1.2em" : "-0.2em")).text((t) => t);
    g.append("title").text((d) => `${d.stand}, ${d.site}`);
    const sites = d3.groups(shapes, (d) => d.site);
    s.selectAll("text.site").data(sites).join("text").attr("x", ([, g]) => x(d3.min(g.flatMap((d) => d.points.map((p) => p[0])))))
      .attr("y", ([, g]) => y(d3.min(g.flatMap((d) => d.points.map((p) => p[1])))) - 6).style("font-size", "13px").style("fill", css("--ink")).text(([site]) => site);
  }

  // A learned relation: the points it learned from, the line it found, and the points to look at.
  function scatter(target, points, { xKey, yKey, intercept, slope, xFormat = d3.format(".0%"), yFormat = d3.format(".0%"), highlight, xLabel, yLabel } = {}) {
    const w = 640, h = 300, m = { l: 64, r: 20, t: 16, b: 44 };
    const s = svg(target, w, h);
    const x = d3.scaleLinear(d3.extent(points, (p) => p[xKey]), [m.l, w - m.r]).nice();
    const y = d3.scaleLinear(d3.extent(points, (p) => p[yKey]), [h - m.b, m.t]).nice();
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(6).tickFormat(xFormat));
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(yFormat));
    s.selectAll("circle").data(points).join("circle").attr("cx", (p) => x(p[xKey])).attr("cy", (p) => y(p[yKey]))
      .attr("r", (p) => (highlight && highlight(p) ? 6 : 3)).attr("fill", (p) => (highlight && highlight(p) ? css("--warn") : css("--target")))
      .attr("opacity", (p) => (highlight && highlight(p) ? 1 : 0.5));
    const [x0, x1] = x.domain();
    s.append("line").attr("x1", x(x0)).attr("x2", x(x1)).attr("y1", y(intercept + slope * x0)).attr("y2", y(intercept + slope * x1)).attr("stroke", css("--accent")).attr("stroke-width", 2.5);
    s.append("text").attr("x", (m.l + w - m.r) / 2).attr("y", h - 6).attr("text-anchor", "middle").text(xLabel);
    s.append("text").attr("transform", `translate(14,${(m.t + h - m.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").text(yLabel);
  }

  // Cumulative actual against plan, with the projection and its range to year end.
  function projection(target, allRows, { projected, low, high, planYear, endWeek, format = d3.format(",.0f"), width = 640, weeks = 16 }) {
    // Zoomed on the last weeks of the year, so the gap between the projection and the plan is visible.
    const rows = allRows.slice(-weeks);
    const w = width, h = 300, m = { l: 70, r: 140, t: 16, b: 28 };
    const s = svg(target, w, h);
    const end = parse(endWeek);
    const x = d3.scaleTime([parse(rows[0].week), end], [m.l, w - m.r]);
    const y = d3.scaleLinear([d3.min(rows, (r) => Math.min(r.actual, r.plan)), Math.max(high, planYear) * 1.004], [h - m.b, m.t]).nice();
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(6).tickFormat(d3.timeFormat("%b %-d")));
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(format));
    const last = rows[rows.length - 1];
    s.append("path").datum([...rows.map((r) => [parse(r.week), r.plan]), [end, planYear]]).attr("fill", "none").attr("stroke", css("--target"))
      .attr("stroke-dasharray", "4 4").attr("stroke-width", 1.5).attr("d", d3.line().x((d) => x(d[0])).y((d) => y(d[1])));
    s.append("path").attr("fill", css("--accent-soft")).attr("d", `M${x(parse(last.week))},${y(last.actual)}L${x(end)},${y(low)}L${x(end)},${y(high)}Z`);
    s.append("path").datum(rows).attr("fill", "none").attr("stroke", css("--accent")).attr("stroke-width", 2.2).attr("d", d3.line().x((r) => x(parse(r.week))).y((r) => y(r.actual)));
    s.append("line").attr("x1", x(parse(last.week))).attr("x2", x(end)).attr("y1", y(last.actual)).attr("y2", y(projected)).attr("stroke", css("--accent")).attr("stroke-dasharray", "5 3").attr("stroke-width", 2);
    s.append("text").attr("x", x(end) + 6).attr("y", y(projected) + 10).attr("dominant-baseline", "middle").style("fill", css("--ink")).text(`projected ${format(projected)}`);
    s.append("text").attr("x", x(end) + 6).attr("y", y(planYear) - 10).attr("dominant-baseline", "middle").text(`plan ${format(planYear)}`);
  }

  // Cost per ton by line, usual against this week, a pair of stacked bars per site. Built for "which line moved".
  function costLines(target, lines, parts, { width = 640 } = {}) {
    const w = width, h = 300, m = { l: 56, r: 16, t: 16, b: 52 };
    const s = svg(target, w, h);
    const x0 = d3.scaleBand(lines.map((l) => l.site), [m.l, w - m.r]).padding(0.2);
    const x1 = d3.scaleBand(["usual", "this week"], [0, x0.bandwidth()]).padding(0.12);
    const y = d3.scaleLinear([0, d3.max(lines, (l) => Math.max(d3.sum(parts, (p) => l.now[p]), d3.sum(parts, (p) => l.usual[p]))) * 1.1], [h - m.b, m.t]).nice();
    const color = d3.scaleOrdinal(parts, PALETTE.map(css));
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((v) => `$${v}`));
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x0).tickSize(0)).selectAll("text").attr("dy", "2.4em");
    lines.forEach((l) => [["usual", l.usual], ["this week", l.now]].forEach(([k, vals]) => {
      let base = 0;
      parts.forEach((p) => {
        s.append("rect").attr("x", x0(l.site) + x1(k)).attr("width", x1.bandwidth()).attr("y", y(base + vals[p])).attr("height", y(base) - y(base + vals[p]))
          .attr("fill", color(p)).attr("opacity", k === "usual" ? 0.45 : 1).append("title").text(`${l.site}, ${p}, ${k}: $${vals[p].toFixed(2)} per ton`);
        base += vals[p];
      });
      s.append("text").attr("x", x0(l.site) + x1(k) + x1.bandwidth() / 2).attr("y", h - m.b + 14).attr("text-anchor", "middle").style("font-size", "11px").text(k);
    }));
    const lg = d3.select(target).append("div").attr("class", "legend");
    parts.forEach((p) => lg.append("span").html(`<i style="background:${color(p)}"></i>${p}`));
  }

  // Stacked hours lost by cause for each site.
  function stacked(target, rows, keys, { label = (r) => r.site, width = 640 } = {}) {
    const w = width, h = 50 + rows.length * 44, m = { l: 104, r: 50, t: 8, b: 30 };
    const s = svg(target, w, h);
    const y = d3.scaleBand(rows.map(label), [m.t, h - m.b]).padding(0.25);
    const x = d3.scaleLinear([0, d3.max(rows, (r) => d3.sum(keys, (k) => r[k]))], [m.l, w - m.r]).nice();
    const color = d3.scaleOrdinal(keys, ["--warn", "--s2", "--s3", "--s1", "--s4", "--target"].map(css));
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(5).tickFormat((v) => `${v} h`));
    rows.forEach((r) => {
      let base = 0;
      keys.forEach((k) => {
        s.append("rect").attr("y", y(label(r))).attr("height", y.bandwidth()).attr("x", x(base)).attr("width", x(base + r[k]) - x(base)).attr("fill", color(k))
          .append("title").text(`${label(r)}, ${k}: ${r[k]} h`);
        base += r[k];
      });
      s.append("text").attr("x", m.l - 8).attr("y", y(label(r)) + y.bandwidth() / 2).attr("text-anchor", "end").attr("dominant-baseline", "middle")
        .style("fill", css("--ink")).style("font-size", "14px").text(label(r));
    });
    const lg = d3.select(target).append("div").attr("class", "legend");
    keys.forEach((k) => lg.append("span").html(`<i style="background:${color(k)}"></i>${k}`));
  }


  // The year against plan: the cumulative gap, green above zero and red below, the moments that shaped it,
  // and the two futures the open decision chooses between.
  function year(target, y, { events = [], width = 1000, height = 420, format = d3.format(",.0f") } = {}) {
    const m = { l: 70, r: 250, t: 74, b: 34 };
    const s = svg(target, width, height);
    const rows = y.rows.map((r) => ({ date: parse(r.week), gap: r.gap }));
    const last = rows[rows.length - 1], end = parse(y.end_week);
    const x = d3.scaleTime([rows[0].date, end], [m.l, width - m.r]);
    const lo = Math.min(d3.min(rows, (r) => r.gap), y.worst_end, y.low_end), hi = Math.max(d3.max(rows, (r) => r.gap), y.high_end);
    const yS = d3.scaleLinear([lo * 1.08, hi * 1.25], [height - m.b, m.t]).nice();
    const signed = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + format(Math.abs(v)) + " t";
    const id = "yr" + Math.random().toString(36).slice(2, 7);
    const defs = s.append("defs");
    defs.append("clipPath").attr("id", id + "a").append("rect").attr("x", 0).attr("y", 0).attr("width", width).attr("height", yS(0));
    defs.append("clipPath").attr("id", id + "b").append("rect").attr("x", 0).attr("y", yS(0)).attr("width", width).attr("height", height);
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${height - m.b})`).call(d3.axisBottom(x).ticks(d3.timeMonth.every(1)).tickFormat(d3.timeFormat("%b")));
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(yS).ticks(6).tickFormat((v) => signed(v)));
    const area = d3.area().x((r) => x(r.date)).y0(yS(0)).y1((r) => yS(r.gap)).curve(d3.curveMonotoneX);
    s.append("path").datum(rows).attr("d", area).attr("fill", css("--accent")).attr("opacity", 0.28).attr("clip-path", `url(#${id}a)`);
    s.append("path").datum(rows).attr("d", area).attr("fill", css("--warn")).attr("opacity", 0.28).attr("clip-path", `url(#${id}b)`);
    s.append("line").attr("x1", m.l).attr("x2", width - m.r).attr("y1", yS(0)).attr("y2", yS(0)).attr("stroke", css("--ink")).attr("stroke-width", 1);
    s.append("text").attr("x", m.l + 6).attr("y", yS(0) + 18).style("font-size", "12px").style("fill", css("--muted")).text("On plan");
    s.append("path").datum(rows).attr("d", d3.line().x((r) => x(r.date)).y((r) => yS(r.gap)).curve(d3.curveMonotoneX))
      .attr("fill", "none").attr("stroke", css("--ink")).attr("stroke-width", 2.2);

    // Two futures from today to the end of the year, and the likely range of the first.
    const x0 = x(last.date), y0 = yS(last.gap), xe = x(end);
    s.append("path").attr("d", `M${x0},${y0} L${xe},${yS(y.high_end)} L${xe},${yS(y.low_end)} Z`).attr("fill", css("--accent")).attr("opacity", 0.14);
    const fut = [
      { v: y.base_end, color: css("--accent"), label: `If ${y.site} recovers` },
      { v: y.worst_end, color: css("--warn"), label: "If last week repeats" },
    ];
    fut.forEach((f) => {
      s.append("line").attr("x1", x0).attr("y1", y0).attr("x2", xe).attr("y2", yS(f.v)).attr("stroke", f.color).attr("stroke-width", 2.2).attr("stroke-dasharray", "6 4");
      s.append("circle").attr("cx", xe).attr("cy", yS(f.v)).attr("r", 4.5).attr("fill", f.color);
      const t = s.append("text").attr("x", xe + 12).attr("y", yS(f.v) + 4).style("font-size", "13px");
      t.append("tspan").style("font-weight", 700).style("fill", f.color).text(signed(f.v));
      t.append("tspan").attr("x", xe + 12).attr("dy", 17).style("fill", css("--ink")).text(f.label);
    });
    // The value of the decision, as a bracket between the two futures.
    const bx = width - 46;
    s.append("path").attr("d", `M${bx - 6},${yS(y.base_end)} H${bx} V${yS(y.worst_end)} H${bx - 6}`).attr("fill", "none").attr("stroke", css("--ink"));
    s.append("text").attr("transform", `translate(${bx + 16},${(yS(y.base_end) + yS(y.worst_end)) / 2}) rotate(90)`).attr("text-anchor", "middle")
      .style("font-size", "12px").style("fill", css("--ink")).text(`Decision worth ${format(Math.abs(y.base_end - y.worst_end))} t`);

    // The moments that shaped the year, labeled on the line.
    const note = (r, text, dy) => {
      const px = x(parse(r.week)), py = yS(r.gap);
      s.append("circle").attr("cx", px).attr("cy", py).attr("r", 4.5).attr("fill", css("--card")).attr("stroke", css("--ink")).attr("stroke-width", 1.6);
      s.append("line").attr("x1", px).attr("x2", px).attr("y1", py + Math.sign(dy) * 6).attr("y2", py + dy).attr("stroke", css("--muted"));
      const t = s.append("text").attr("x", px).attr("y", py + dy + (dy < 0 ? -18 : 14)).attr("text-anchor", "middle").style("font-size", "12.5px");
      t.append("tspan").style("font-weight", 700).text(signed(r.gap));
      t.append("tspan").attr("x", px).attr("dy", 15).style("fill", css("--muted")).text(text);
    };
    note(y.low, "lowest point", 34);
    note(y.peak, "best point of the year", -30);
    const drop = s.append("text").attr("x", x0 - 8).attr("y", y0 + 30).attr("text-anchor", "end").style("font-size", "12.5px");
    drop.append("tspan").style("font-weight", 700).style("fill", css("--warn")).text(signed(last.gap));
    drop.append("tspan").attr("x", x0 - 8).attr("dy", 15).style("fill", css("--muted")).text(`after one week at ${y.site}`);
    s.append("circle").attr("cx", x0).attr("cy", y0).attr("r", 5).attr("fill", css("--warn"));
    const shown = annotate(s, x, events.filter((e) => e.kind !== "cost" && e.week >= y.rows[0].week), 22, height - m.b);
    eventLegend(target, shown);
  }

  return { year, bullets, bridge, trend, multiLine, spark, pareto, calendar, map, scatter, projection, costLines, stacked };
})();
