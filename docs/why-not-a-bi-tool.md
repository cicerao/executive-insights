# Why not a BI tool

I have built dashboards in Qlik for twelve years, and in Power BI, Tableau, and Databricks AI/BI. They are good tools, and most of what an analytics team needs should live in one of them. This page is about the few screens where I build my own, and why.

The question is never "can the tool do it". Each of them can do a version of almost everything below. The question is whether the version the tool gives is the one the decision needs.

| What the meeting needed | What a BI tool usually gives | What these panels do |
|---|---|---|
| A sentence that says why the number moved and where to look | Generated narratives that describe the chart on screen: up, down, highest, lowest | A sentence built from the business rule: which site, how much of the gap, which cause to check. The rule is code in Git |
| Confidence that the text is right | The narrative is trusted because the tool wrote it | Every number in every sentence is checked against the computed facts before publishing |
| The definition of a number, at the number | A description field, often empty, often on another screen | ⓘ next to each metric: the rule, the owner, the source |
| The panel's own backlog: what is pending, what comes next | A separate ticket system that users never open | Open items and ideas inside the panel, read by the people who asked for them |
| The gap to target split into causes that add up exactly | A decomposition tree or key influencers visual that ranks factors | Availability effect plus productivity effect equals the gap, to the ton, in a sentence |
| How one metric moves another, and how far to trust it | Forecast lines on a chart, with the model hidden | The relation, its fit, a backtest on weeks it did not see, and a what if that rewrites the sentence |
| Decisions next to the number that caused them | Comments on a report, if the tool has them | A decision log with owner and due date; open ones sit on the panel of their metric |
| Know whether the data is complete before presenting | A refresh time somewhere in the service | Each source has a promised time; late or partial sources show on every page and in the brief |
| A bridge from last week's total to this week's | Waterfall visuals exist, with limits on how steps and labels behave | A bridge drawn for this question, with the axis note that keeps it honest |
| Every stand on one scale | Small multiples, often with independent axes by default | One shared scale on purpose, so the odd one out is visible |
| Send exactly what I am looking at | Bookmarks, URL filters, or a shared view, each with its own rules | Every choice is in the address bar. The link is the view |
| Present in the meeting | Export to slides, or present the report canvas | Press P. Each section becomes a slide of the live panel; the report page prints as a PDF |
| Find anything fast | Navigation between reports and pages | Ctrl K searches panels, metrics, sites, stands, and decisions |
| Open at the roadside on a phone | A mobile layout to design separately, a sign in, a heavy client | A web page of a few hundred kilobytes |
| No surprise when two screens disagree | Each report computes its own measure, and they drift | Shared numbers compared across panels on every build. A mismatch stops the release |
| Know who changed a definition and why | Version history inside the tool, if enabled | Git history and review on every change |
| Cost per viewer | A license per viewer or a capacity to size | Static files |

## What I give up

- **Self service authoring.** A manager cannot drag a new chart onto these panels. When people need to explore, they belong in the BI tool.
- **Engineering time.** Each panel is code. A change goes through review and the checks, which is slower than editing a report.
- **Access control in the tool.** Row level security in a BI tool comes built in. Here it has to be done by the pipeline, which writes only what each audience may see, or by the server in front of the files.
- **Accessibility work.** A BI tool ships keyboard navigation and screen reader support. Custom charts need that work done by hand. Every chart here has a table view, which is a start.
- **A modeling workbench.** The learned relations are small on purpose. Anything bigger belongs in a proper ML pipeline with its own monitoring, feeding these panels its facts.

## Where the line is

If a screen is explored by many people, I build it in the BI tool. If a screen is where leadership makes the same decisions every week, and the explanation matters as much as the number, I build it like this.
