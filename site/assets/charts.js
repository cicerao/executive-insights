// Charts written for the decision each panel supports. A BI tool gives a gallery of chart types; these are
// the few shapes these questions needed: a bullet against target, a bridge that explains a change, a trend
// with its target, and small multiples on one scale so the odd one out is visible.

const Charts = (() => {
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  function svg(target, width, height) {
    target.replaceChildren();
    return d3.select(target).append("svg").attr("viewBox", `0 0 ${width} ${height}`).attr("role", "img");
  }

  // Actual against target, one bar per row. Built for "which site is behind plan, and by how much".
  function bullets(target, rows, { onClick } = {}) {
    const w = 460, rowH = 50, m = { l: 104, r: 54, t: 8, b: 16 };
    const h = m.t + m.b + rows.length * rowH;
    const s = svg(target, w, h);
    const max = d3.max(rows, (r) => Math.max(r.value, r.target)) * 1.08;
    const x = d3.scaleLinear([0, max], [m.l, w - m.r]);
    const g = s.selectAll("g.row").data(rows).join("g").attr("class", "row")
      .attr("transform", (_, i) => `translate(0,${m.t + i * rowH})`)
      .style("cursor", onClick ? "pointer" : null)
      .on("click", (_, d) => onClick && onClick(d));
    g.append("text").attr("x", m.l - 10).attr("y", rowH / 2).attr("text-anchor", "end").attr("dominant-baseline", "middle")
      .style("fill", css("--ink")).style("font-size", "14px").text((d) => d.label);
    g.append("rect").attr("x", m.l).attr("y", rowH / 2 - 11).attr("height", 22).attr("width", (d) => x(d.target) - m.l)
      .attr("fill", css("--line"));
    g.append("rect").attr("x", m.l).attr("y", rowH / 2 - 5).attr("height", 10).attr("width", (d) => x(d.value) - m.l)
      .attr("fill", (d) => (d.value < 0.95 * d.target ? css("--warn") : css("--accent")));
    g.append("line").attr("x1", (d) => x(d.target)).attr("x2", (d) => x(d.target)).attr("y1", rowH / 2 - 14).attr("y2", rowH / 2 + 14)
      .attr("stroke", css("--ink")).attr("stroke-width", 2);
    g.append("text").attr("x", w - m.r + 8).attr("y", rowH / 2).attr("dominant-baseline", "middle").style("font-size", "14px")
      .text((d) => `${d3.format("+.0%")(d.value / d.target - 1)}`);
    g.append("title").text((d) => `${d.label}: ${d3.format(",.0f")(d.value)} t against a target of ${d3.format(",.0f")(d.target)} t`);
  }

  // A bridge: from last week's total to this week's, one step per site. Built for "what moved the number".
  function bridge(target, start, steps, end) {
    const w = 640, h = 300, m = { l: 56, r: 16, t: 16, b: 40 };
    const s = svg(target, w, h);
    const bars = [];
    let run = start.value;
    bars.push({ label: start.label, y0: 0, y1: run, kind: "total" });
    steps.forEach((st) => { bars.push({ label: st.label, y0: run, y1: run + st.value, kind: st.value < 0 ? "down" : "up", value: st.value }); run += st.value; });
    bars.push({ label: end.label, y0: 0, y1: end.value, kind: "total" });
    // The axis starts near the lowest level reached, so a step of a few percent is visible. The note under
    // the chart says so: a bridge is read by its steps, not by the height of the totals.
    const levels = bars.flatMap((b) => (b.kind === "total" ? [b.y1] : [b.y0, b.y1]));
    const lo = d3.min(levels), hi = d3.max(levels);
    const y = d3.scaleLinear([Math.max(0, lo - (hi - lo) * 1.2), hi + (hi - lo) * 0.35], [h - m.b, m.t]).nice();
    const x = d3.scaleBand(bars.map((b) => b.label), [m.l, w - m.r]).padding(0.28);
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(d3.format(",.0f")));
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickSize(0)).selectAll("text").attr("dy", "1.2em");
    const colour = { total: css("--target"), up: css("--accent"), down: css("--warn") };
    s.selectAll("rect.bar").data(bars).join("rect").attr("class", "bar")
      .attr("x", (b) => x(b.label)).attr("width", x.bandwidth())
      .attr("fill", (b) => colour[b.kind])
      .attr("y", (b) => b.kind === "total" ? y(b.y1) : y(Math.max(b.y0, b.y1)))
      .attr("height", (b) => b.kind === "total" ? y(y.domain()[0]) - y(b.y1) : Math.max(1, Math.abs(y(b.y0) - y(b.y1))));
    s.selectAll("text.val").data(bars).join("text").attr("class", "val")
      .attr("x", (b) => x(b.label) + x.bandwidth() / 2).attr("text-anchor", "middle")
      .attr("y", (b) => y(Math.max(b.y0, b.y1)) - 6)
      .text((b) => b.kind === "total" ? d3.format(",.0f")(b.y1) : d3.format("+,.0f")(b.value));
  }

  // A weekly line against its target. Built for "is this a bad week or a trend".
  function trend(target, rows, { valueKey, targetKey, format = d3.format(",.0f"), height = 260 } = {}) {
    const w = 640, h = height, m = { l: 56, r: 30, t: 12, b: 28 };
    const s = svg(target, w, h);
    const parse = (d) => new Date(d.week + "T00:00:00");
    const x = d3.scaleTime(d3.extent(rows, parse), [m.l, w - m.r]);
    const vals = rows.flatMap((r) => [r[valueKey], targetKey ? r[targetKey] : r[valueKey]]);
    const y = d3.scaleLinear([d3.min(vals) * 0.92, d3.max(vals) * 1.05], [h - m.b, m.t]).nice();
    // Ticks on the weeks in the data, never more than seven, so the labels never collide.
    const step = Math.ceil(rows.length / 7);
    const ticks = rows.filter((_, i) => (rows.length - 1 - i) % step === 0).map(parse);
    s.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.b})`)
      .call(d3.axisBottom(x).tickValues(ticks).tickFormat(d3.timeFormat("%b %-d")));
    s.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(format));
    if (targetKey) {
      s.append("path").datum(rows).attr("fill", "none").attr("stroke", css("--target")).attr("stroke-dasharray", "4 4").attr("stroke-width", 1.5)
        .attr("d", d3.line().x((d) => x(parse(d))).y((d) => y(d[targetKey])));
    }
    s.append("path").datum(rows).attr("fill", "none").attr("stroke", css("--accent")).attr("stroke-width", 2.2)
      .attr("d", d3.line().x((d) => x(parse(d))).y((d) => y(d[valueKey])));
    const last = rows[rows.length - 1];
    s.append("circle").attr("cx", x(parse(last))).attr("cy", y(last[valueKey])).attr("r", 4).attr("fill", css("--accent"));
    s.append("text").attr("x", x(parse(last)) - 6).attr("y", y(last[valueKey]) - 10).attr("text-anchor", "end").style("fill", css("--ink")).text(format(last[valueKey]));
  }

  // A tiny line for a card or a small multiple. All multiples share one y scale so they compare honestly.
  function spark(target, values, { domain, width = 220, height = 46, flagLast = false } = {}) {
    const s = svg(target, width, height);
    const x = d3.scaleLinear([0, values.length - 1], [2, width - 6]);
    const y = d3.scaleLinear(domain || d3.extent(values), [height - 4, 4]);
    s.append("path").datum(values).attr("fill", "none").attr("stroke", css("--accent")).attr("stroke-width", 1.6)
      .attr("d", d3.line().x((_, i) => x(i)).y((v) => y(v)));
    s.append("circle").attr("cx", x(values.length - 1)).attr("cy", y(values[values.length - 1])).attr("r", 3)
      .attr("fill", flagLast ? css("--warn") : css("--accent"));
  }

  return { bullets, bridge, trend, spark };
})();
