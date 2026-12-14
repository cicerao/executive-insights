# Executive insights

Panels that explain themselves. Every number arrives with the sentence that says what moved it, the rule behind it, and who owns it. The checks run before anyone opens the page.

**Live panels:** [cicerao.github.io/executive-insights](https://cicerao.github.io/executive-insights/)

[![Weekly summary](docs/img/summary.png)](https://cicerao.github.io/executive-insights/)

The data is synthetic: a forestry company with four sites, twenty three stands, and two years of weekly harvest, machine hours, cost, and deliveries. Every name and value is invented. The pattern comes from dashboards I build for an operations leadership team. Everything in this repository, data and code, was written for it.

## The problem it answers

A leadership meeting opens a dashboard and the first ten minutes go to two questions. Why did this number move? And is this the same number as the one on the other screen?

A chart answers neither. Someone has to explain the number out loud, and someone else has to reconcile it with last week's slide. When that person is not in the room, the meeting runs on opinion.

These panels answer both questions on the page. The sentence next to the number says what moved it and where to look. A strip at the top of every page says the shared numbers were compared across panels before the page was published.

## What makes it different

1. **The narrative is calculated, then written.** The pipeline computes the facts, and the sentence is built from those facts only. A number check reads every sentence and fails the build if the text says a number the data did not produce. The text cannot drift from the chart.
2. **The panel carries its own notebook.** "About this panel" holds how to read it, the definition of every metric with its owner and source, the open items, and the ideas for what comes next. Click the ⓘ next to any metric for its rule. People trust a number they can see the rule for, and they come back to a panel that shows their request on the ideas list.
3. **Charts chosen by the question.** A bridge for "what moved the total", a bullet against target for "who is behind plan", small multiples on one shared scale for "which stand is out of line". These are written for the decision, so the panel never bends a question to fit the chart gallery of a tool.
4. **It reads like a web page.** Scroll, headings, sentences, links. Nobody needs training to open it, and it works on a phone at the roadside.
5. **Light.** Static files and a few hundred kilobytes of data. It opens fast on a weak connection, needs no BI server, and has no cost per viewer.
6. **The link is the view.** Every filter lives in the address bar. Send a link and the other person opens the same site, stand, metric, and period.
7. **Presentation mode.** Press P and each section becomes a slide. The meeting runs on the live panel, so nobody copies charts into a deck that is out of date by Thursday.
8. **Checks before anyone sees it.** Numbers that appear on more than one panel are compared on every build. If two panels disagree, nothing is published.
9. **Panels as code.** Layout, definitions, and narrative rules are text in Git. A change to a definition is reviewed like a change to the SQL, and the history says who changed what and why.
10. **Ready for a language model, without its risk.** If a model rewrites the narrative for tone, it receives the computed facts and its text must pass the same number check. It may explain. It may not calculate.

[Why not a BI tool](docs/why-not-a-bi-tool.md) goes through these one by one, with what Power BI, Tableau, Qlik, and Databricks dashboards offer for each and where the difference is.

## What it costs, and when I would use a BI tool instead

This approach takes an engineer to build and to change. Nobody drags a new chart onto it on a Friday afternoon. Access control lives in the server that hosts the files, so per person data has to be filtered in the pipeline or behind the app that serves it, never left in a public JSON file.

So I use both. A BI tool for exploration, for many authors, and for self service at scale. Panels like these for the few screens a leadership team runs the business on every week, where the explanation matters as much as the number.

## The three panels

| Panel | For whom | What it answers |
|---|---|---|
| [Summary](https://cicerao.github.io/executive-insights/) | Leadership, in the weekly meeting | Four numbers, each with its sentence, its trend, and its status |
| [What changed](https://cicerao.github.io/executive-insights/weekly.html) | Whoever prepares the meeting | What moved the total, site by site, and what is out of the usual range |
| [Operations](https://cicerao.github.io/executive-insights/operations.html?site=River%20Bend&metric=availability&weeks=13) | Planning and site supervisors | Any site, stand, metric, and period, shared as a link and exported to CSV |

![What changed this week](docs/img/what-changed.png)

![About this panel](docs/img/about-this-panel.png)

## How it works

```
pipeline/generate.py     synthetic weekly data, seeded, with two problems planted in the last week
pipeline/build.py        aggregates, flags, and narratives; one JSON file per panel
pipeline/narrative.py    sentences built from computed facts
pipeline/guard.py        the number check on every sentence
pipeline/consistency.py  reads the finished files back and compares every shared number
content/panels.yaml      definitions, owners, how to read, open items, ideas
site/                    three HTML pages, plain JavaScript with D3, one stylesheet
tests/                   the checks, including a panel that disagrees and a sentence with an invented number
```

The pipeline runs on every push. If a check fails, the panels are not published.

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
