# Executive insights

Dashboards that explain themselves. Every number arrives with the sentence that says what moved it, the rule behind it, who owns it, and what the meeting decided about it. The checks run before anyone opens the page.

**[Open the live dashboards](https://cicerao.github.io/executive-insights/)** · [Two minute tour](#two-minute-tour) · [How it is built](#how-it-is-built) · [Why not a BI tool](docs/why-not-a-bi-tool.md)

![The year against plan: ahead by September, one week at River Bend takes it behind, and what the open decision is worth](docs/img/year-against-plan.png)

The chart that opens the summary. Every label on it, and the sentence above it, comes from the pipeline: 724 t ahead in late September, one bad week at River Bend, and two ways to close the year. The gap between them, 3,688 t, is what the open decision is worth. That is the question leadership has to answer this week.

## In sixty seconds

This is how I build leadership dashboards in my daily work. Today 13+ of them are used by a director and managers in their meetings: a Python pipeline computes the facts, each sentence on the page is built from those facts, and 30+ numbers shared across panels are checked against each other before anything is published. Those dashboards hold confidential data, so this repository rebuilds the pattern from scratch with an invented forestry operation, and adds what I want to bring back to work next. Every name and value here is invented: four sites, twenty three stands, two years of weekly harvest, machine hours, stopped hours by cause, cost by line, and deliveries.

| If you hire for | Look at | What it shows |
|---|---|---|
| Executive reporting and insights | [Brief](https://cicerao.github.io/executive-insights/brief.html), [Summary](https://cicerao.github.io/executive-insights/) | A one page narrative a director can read aloud: why the number moved, risks, where the year is heading, what is still open |
| Analytics engineering and data quality | [Data and trust](https://cicerao.github.io/executive-insights/data.html), [`consistency.py`](pipeline/consistency.py), [`guard.py`](pipeline/guard.py) | Source freshness against a promise, lineage per metric, cross panel checks and a number guard that stop the release |
| Applied analytics and forecasting | [Drivers](https://cicerao.github.io/executive-insights/drivers.html?river-bend=70&rate=20) | Variance split into causes that add up exactly, relations learned from history and backtested, a year close with its range, a what if |
| AI on governed numbers | [`narrative.py`](pipeline/narrative.py) | Sentences built from computed facts; a model may rewrite the tone, and its text must pass the same guard |
| Data products people adopt | [Decisions](https://cicerao.github.io/executive-insights/decisions.html), About on any panel | Definitions, owners, open items, ideas, and decisions live inside the panel, where the people who asked for them read them |

## Two minute tour

1. [The brief](https://cicerao.github.io/executive-insights/brief.html). The week in one page. "Of the 937 t short of target, machine availability accounts for 865 t lost."
2. [Drivers, with a scenario in the link](https://cicerao.github.io/executive-insights/drivers.html?river-bend=70&rate=20). River Bend at 70% availability and a 20% contractor rise: harvest, cost per ton, and the year close, recalculated and rewritten.
3. [Operations](https://cicerao.github.io/executive-insights/operations.html?site=River%20Bend&metric=availability&weeks=13). The same question on a map of stands and a calendar of every stand and week.
4. [Data and trust](https://cicerao.github.io/executive-insights/data.html). Which sources were late, how each number is made, and the 16 checks of this build.
5. On any page, press Ctrl K to search, P to present, or open About.

[![Weekly summary](docs/img/summary.png)](https://cicerao.github.io/executive-insights/)

## The problem it answers

A leadership meeting opens a dashboard and the first ten minutes go to three questions. Why did this number move? Is it the same number as the one on the other screen? And what happens to the year if this keeps up?

A chart answers none of them. Someone explains the number out loud, someone else reconciles it with last week's slide, and the projection lives in a spreadsheet on one person's laptop. When those people are not in the room, the meeting runs on opinion.

These panels answer the three questions on the page, in sentences, with the checks that make the sentences safe to read aloud.

## What makes it different

1. The narrative is calculated, then written. The pipeline computes the facts and builds each sentence from those facts only. A guard reads every sentence and fails the build if the text holds a number the data did not produce. This build checks 23 sentences.
2. The gap is explained, and so is what is at stake. Harvest against target splits into two parts that add up exactly: hours the machines did not work, and tons per hour on the hours they did. The brief says "of the 937 t short of target, machine availability accounts for 865 t".
3. One number moves another, and the page says how. The drivers panel shows how each metric is built, the relations the pipeline learned from history, whether they held on weeks the model had not seen, and a what if simulator that rewrites the sentence as you move the sliders.
4. The panel carries its own notebook. "About this panel" holds how to read it, the definition of every metric with its owner, source, and lineage, the open items, the ideas, and the decisions linked to it. The ⓘ next to any metric opens its rule where the number is.
5. Decisions live next to the numbers that caused them. The meeting's decisions are logged with owner and due date, and an open one appears on the panel of its metric until it is done.
6. Every page says how fresh it is. Each source has a promised arrival time. A late or partial source shows on every panel and becomes a risk in the brief, so nobody presents a number that is still moving.
7. Charts chosen by the question. A bridge for what moved the total, bullets against target for who is behind plan, a Pareto for why machines stopped, a stand map, a calendar of every stand and week, small multiples on one shared scale, a projection with its range. Each one is drawn for the decision, and every chart flips to a table.
8. It reads like a web page, and it is light. Scroll, headings, sentences, links. Static files, no BI server, no cost per viewer, and it opens on a phone at the roadside.
9. The link is the view. Every filter and every what if scenario lives in the address bar. Send the link and the other person opens the same site, stand, metric, period, or scenario.
10. One place for the meeting. Press P and each section becomes a slide of the live panel. Press Ctrl K to search across panels, metrics, sites, stands, and decisions. The report page prints as a clean PDF for the record.
11. Checks before anyone sees it. Sixteen numbers that appear on more than one panel are compared on every build. If two panels disagree, nothing is published, and the data panel lists every comparison.
12. Ready for a language model, without its risk. If a model rewrites a sentence for tone, it receives the computed facts and its text must pass the same guard. It may explain. It may not calculate. The guard checks numbers, not meaning: a sentence that says "up" where the data went down would still pass it, so model text also needs an evaluation set and a person who reads it before it reaches leadership.

![Moving availability and contractor rate in the what if](docs/img/what-if.gif)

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

## How it is built

```mermaid
flowchart LR
  G[generate.py<br>synthetic weekly data] --> B[build.py<br>aggregates, decomposition,<br>learned relations, forecast]
  C[content/*.yaml<br>definitions, lineage, events,<br>decisions, source promises] --> B
  B --> N[narrative.py<br>sentences from facts]
  N --> GU{guard.py<br>every number in the text<br>was computed?}
  GU -- no --> X[build fails]
  GU -- yes --> J[site/data<br>one JSON per panel]
  J --> CO{consistency.py<br>shared numbers agree<br>across panels?}
  CO -- no --> X
  CO -- yes --> P[GitHub Pages<br>static HTML, JavaScript, D3]
```

```
pipeline/generate.py     synthetic weekly data, seeded, with problems planted in the last week
pipeline/build.py        aggregates, decomposition, learned relations, backtest, forecast; one JSON file per panel
pipeline/narrative.py    sentences built from computed facts
pipeline/guard.py        the number check on every sentence
pipeline/consistency.py  reads the finished files back and compares every shared number
content/                 definitions and lineage, panel notes, events, decisions, source promises (YAML)
site/                    static pages, plain JavaScript with D3, one stylesheet
tools/pages.py           writes every page from one shell
tests/                   13 tests, including a panel that disagrees and a sentence with an invented number
```

The pipeline and tests run on every push. If a check fails, the panels are not published.

```bash
pip install -r requirements.txt
python -m pipeline.build      # writes site/data and prints the result of both checks
pytest -q
python -m http.server -d site 8000
```

### Decisions I made, and why

- Static files over a BI server. The panels open fast on a weak connection, cost nothing per viewer, and every change goes through review. The price is that access control moves to the pipeline and the host.
- Plain JavaScript and D3 over a framework. Ten pages share one header, one set of components, and about 680 KB including the data. Nothing to upgrade, nothing to break between meetings.
- Simple models on purpose. A straight line between availability and harvest, and a fixed plus variable cost per site. Leadership can follow them, the backtest says how far to trust them, and the page says what they leave out.
- Sentences from facts, never facts from sentences. The narrative layer receives numbers and may only phrase them. That is the line I hold for any language model put on top.
- The check stops the release. A mismatch between panels is a failed build, not a warning in a log nobody reads.

## About me

Cicero Meschke, Orlando, FL. I build data platforms and the screens leadership runs the business on, and I put AI on top only after the number has an owner. [linkedin.com/in/cicerovm](https://www.linkedin.com/in/cicerovm)

The platform these habits come from is described in [platform-case-study](https://github.com/cicerao/platform-case-study). The definition first approach to AI is in [snowflake-ai-field-guide](https://github.com/cicerao/snowflake-ai-field-guide).

## License

MIT
