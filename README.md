# Executive insights

Panels that explain themselves. Every number arrives with the sentence that says what moved it, the rule behind it, who owns it, and what the meeting decided about it. The checks run before anyone opens the page.

**Live panels:** [cicerao.github.io/executive-insights](https://cicerao.github.io/executive-insights/)

[![Weekly summary](docs/img/summary.png)](https://cicerao.github.io/executive-insights/)

The data is synthetic: a forestry operation with four sites, twenty three stands, and two years of weekly harvest, machine hours, stopped hours by cause, cost by line, and deliveries to the mill. Every name and value is invented. This is a personal project. I built it to practice a way of presenting information that I use at work with operations leadership, and to see how far Claude Code could speed up the build. Everything in this repository, data and code, was written for it.

## The problem it answers

A leadership meeting opens a dashboard and the first ten minutes go to three questions. Why did this number move? Is it the same number as the one on the other screen? And what happens to the year if this keeps up?

A chart answers none of them. Someone explains the number out loud, someone else reconciles it with last week's slide, and the projection lives in a spreadsheet on one person's laptop. When those people are not in the room, the meeting runs on opinion.

These panels answer the three questions on the page, in sentences, with the checks that make the sentences safe to read aloud.

## What makes it different

1. The narrative is calculated, then written. The pipeline computes the facts and builds each sentence from those facts only. A guard reads every sentence and fails the build if the text holds a number the data did not produce. This build checks 22 sentences.
2. The gap is explained, not only shown. Harvest against target splits into two parts that add up exactly: hours the machines did not work, and tons per hour on the hours they did. The brief says "of the 937 t short of target, machine availability accounts for 865 t".
3. One number moves another, and the page says how. The drivers panel shows how each metric is built, the relations the pipeline learned from history, whether they held on weeks the model had not seen, and a what if simulator that rewrites the sentence as you move the sliders.
4. The panel carries its own notebook. "About this panel" holds how to read it, the definition of every metric with its owner, source, and lineage, the open items, the ideas, and the decisions linked to it. The ⓘ next to any metric opens its rule where the number is.
5. Decisions live next to the numbers that caused them. The meeting's decisions are logged with owner and due date, and an open one appears on the panel of its metric until it is done.
6. Every page says how fresh it is. Each source has a promised arrival time. A late or partial source shows on every panel and becomes a risk in the brief, so nobody presents a number that is still moving.
7. Charts chosen by the question. A bridge for what moved the total, bullets against target for who is behind plan, a Pareto for why machines stopped, a stand map, a calendar of every stand and week, small multiples on one shared scale, a projection with its range. Each one is drawn for the decision, and every chart flips to a table.
8. It reads like a web page, and it is light. Scroll, headings, sentences, links. Static files, no BI server, no cost per viewer, and it opens on a phone at the roadside.
9. The link is the view. Every filter and every what if scenario lives in the address bar. Send the link and the other person opens the same site, stand, metric, period, or scenario.
10. One place for the meeting. Press P and each section becomes a slide of the live panel. Press Ctrl K to search across panels, metrics, sites, stands, and decisions. The report page prints as a clean PDF for the record.
11. Checks before anyone sees it. Sixteen numbers that appear on more than one panel are compared on every build. If two panels disagree, nothing is published, and the data panel lists every comparison.
12. Ready for a language model, without its risk. If a model rewrites a sentence for tone, it receives the computed facts and its text must pass the same guard. It may explain. It may not calculate.

[Why not a BI tool](docs/why-not-a-bi-tool.md) goes through these one by one, with what Power BI, Tableau, Qlik, and Databricks dashboards offer for each and where the difference is.

## The ten panels

| Panel | For whom | What it answers |
|---|---|---|
| [Summary](https://cicerao.github.io/executive-insights/) | Leadership, in the weekly meeting | Four numbers with their sentence, status, last year, events, and open decisions |
| [Brief](https://cicerao.github.io/executive-insights/brief.html) | The director, before the meeting | One page: why the number moved, highlights, risks, where the year is heading, what is open |
| [What changed](https://cicerao.github.io/executive-insights/weekly.html) | Whoever prepares the meeting | What moved the total site by site, the gap split in two, what is out of range |
| [Drivers](https://cicerao.github.io/executive-insights/drivers.html) | Leadership and planning | How each metric moves the others, what history teaches, what if |
| [Operations](https://cicerao.github.io/executive-insights/operations.html?site=River%20Bend&metric=availability&weeks=13) | Planning and site supervisors | Any site, stand, metric, and period, on a map and a calendar, shared as a link and exported to CSV |
| [Cost](https://cicerao.github.io/executive-insights/cost.html) | Controller | Which cost line moved, and which rise is fixed cost spread over fewer tons |
| [Maintenance](https://cicerao.github.io/executive-insights/maintenance.html) | Maintenance lead | Why machines stopped last week and over the last 13 weeks |
| [Logistics](https://cicerao.github.io/executive-insights/logistics.html) | Transport | Deliveries against harvest and days of roadside stock |
| [Decisions](https://cicerao.github.io/executive-insights/decisions.html) | Everyone | What the meeting decided, who owns it, and the number behind it |
| [Data](https://cicerao.github.io/executive-insights/data.html) | Whoever is asked "is this right?" | Source freshness, metric lineage, every consistency check of this build |

### Drivers: one number through the others

The tree on the left is arithmetic: harvest is available hours times availability times tons per worked hour, and cost per ton is fixed plus variable cost over tons. The right side is learned. The pipeline fits harvest against target as a function of machine availability on 92 weeks of four sites, then tests it on the last 8 weeks it never saw. It also fits each site's weekly cost as a fixed part plus a part per ton.

![What the history teaches](docs/img/drivers-learned.png)

From those relations the page writes the chain for this week: "River Bend: availability fell 20 points from its usual level. The learned relation says that is worth 765 t of harvest; the week lost 805 t. Through the fixed cost, it moves cost per ton by $1.07." The simulator runs the same relations in the browser.

![What if](docs/img/drivers-what-if.png)

The relations are simple on purpose. Leadership can follow a straight line and a fixed cost, and the backtest says how far to trust them. The page says what the line does not explain: weather, ground, and crew.

### More screens

![Executive brief](docs/img/brief.png)

![What changed this week](docs/img/what-changed.png)

![Stand map, River Bend, availability, 13 weeks](docs/img/operations-map.png)

![Why machines stopped](docs/img/maintenance.png)

![About this panel](docs/img/about-this-panel.png)

<p>
<img src="docs/img/search.png" alt="Search across panels" width="58%">
<img src="docs/img/phone.png" alt="Summary on a phone" width="30%">
</p>

## What it costs, and when I would use a BI tool instead

This approach takes an engineer to build and to change. Nobody drags a new chart onto it on a Friday afternoon. Access control lives in the server that hosts the files, so data per person has to be filtered in the pipeline or behind the app that serves it, never left in a public JSON file. Custom charts need accessibility work by hand; here every chart has a table view, and that is a start, not the end.

So I use both. A BI tool for exploration, for many authors, and for self service at scale. Panels like these for the few screens a leadership team runs the business on every week, where the explanation matters as much as the number.

## How it works

```
pipeline/generate.py     synthetic weekly data, seeded, with problems planted in the last week
pipeline/build.py        aggregates, decomposition, learned relations, backtest, forecast; one JSON file per panel
pipeline/narrative.py    sentences built from computed facts
pipeline/guard.py        the number check on every sentence
pipeline/consistency.py  reads the finished files back and compares every shared number
content/                 definitions and lineage, panel notes, events, decisions, source promises (YAML)
site/                    static pages, plain JavaScript with D3, one stylesheet
tools/pages.py           writes every page from one shell
tests/                   the checks, including a panel that disagrees and a sentence with an invented number
```

The pipeline and tests run on every push. If a check fails, the panels are not published.

```bash
pip install -r requirements.txt
python -m pipeline.build      # writes site/data and prints the result of both checks
pytest -q
python -m http.server -d site 8000
```

## About me

Cicero Meschke, Orlando, FL. I build data platforms and the screens leadership runs the business on, and I put AI on top only after the number has an owner. [linkedin.com/in/cicerovm](https://www.linkedin.com/in/cicerovm)

The platform these habits come from is described in [platform-case-study](https://github.com/cicerao/platform-case-study). The definition first approach to AI is in [snowflake-ai-field-guide](https://github.com/cicerao/snowflake-ai-field-guide).

## License

MIT
