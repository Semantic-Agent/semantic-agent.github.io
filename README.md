# The project page of Semantic-Agent

The source of <https://semantic-agent.github.io/>, built with
[oxie](https://puyuwang.org/oxie/).

*Get started* and *Manual* in its menu lead to the documentation at
<https://semantic-agent.github.io/Semantic-Agent/>. That is built from the README and the manual in
[Semantic-Agent](https://github.com/Semantic-Agent/Semantic-Agent), so change those texts there.

## Build it

You need [uv](https://docs.astral.sh/uv/) and Node.js.

```bash
npm ci                 # Tailwind CSS, once
uv run build.py        # writes docs/; uv makes .venv/ by itself
uv run python -m http.server --directory docs
```

Then open <http://localhost:8000>. Links to the documentation work only on the published site.

## Change it

| To change | Edit |
|---|---|
| the texts of the pages Changes, Matching, Agents, Setup and Results | `source/changes.md`, `source/matching.md`, `source/agents.md`, `source/models.md`, `source/results.md` |
| the opening of the home page, with the headline, the chat and the timeline below it, and the install commands | `src/index.html` |
| the last part of the home page, about the paper | `source/index.md` |
| the supplementary figures: captions, order, sections | `source/figures.yaml` |
| the picture at the top of a page | `src/changes.html`, `src/matching.html`, `src/agents.html`, `src/models.html`, `src/results.html` |
| the tables and marks on the page Results | the numbers, `source/results.json`, made by `read_results.py`; how they are shown, `src/results.html`; the line below the large table, `source/static/results.js` |
| the diagrams on the page Results | `src/plots.html`; what they say when one points at them, `source/static/results.js` |
| what these five pages have in common | `src/topic.html` |
| the page with the figures | `src/figures.html`; the figures on it and on the page of the additional ones, `src/plates.html`; what happens when a figure is enlarged, `source/static/site.js` |
| the proposal, and what its buttons do | `src/proposal.html`, `source/static/site.js` |
| the trees | `draw_fans` in `build.py`, drawn by `strands.py` |
| the two matching runs that play | `source/run-places.json`, made by `read_run.py` and drawn by `replay` in `strands.py`; `source/run-anatomy.json`, made by `read_large_run.py` and drawn by `weave`; how long each moment stays: `read_places` and `read_anatomy` in `build.py`; the buttons, the list and what lights up: `source/static/runs.js` |
| the menu and the footer | `PAGES` in `build.py` for the pages, `src/meta_data.json` for the other links |
| colours, type and layout | `src/styles.css` |
| the logo | `source/static/favicon.svg`, and the same mark without its tile in `src/base.html` |
| the picture that shows when a page is shared as a link | `source/static/preview.png`, made by `make_preview.py` from the opening of the home page; make it again when the headline or the timeline changes |

The lines at the top of a page's text, between the two `---`, say what stands around it: `Menu` is its
name in the menu, `Link` and `Teaser` are what the home page says about it, and `Title` and `Summary`
open the page. To add a page, write `source/NAME.md` and `src/NAME.html` and put `NAME` into `PAGES` in
`build.py`.

The design has one idea: an ontology is a tree, and each class in it is a strand that runs back to
the root. Each colour has one meaning. Blue is what an ontology states, apricot is what is only
proposed, and light blue is what one types and what the tool printed. Please use apricot for nothing
else. The terminal on the home page, the install commands and all other code are in a darker blue. The
terminal is a flat window, made to look like that of no system in particular. The colours are two short lists at the top of `src/styles.css`, and the logo in
`source/static/favicon.svg`.

What the pages show is real. The chat on the home page took place, with the model Claude Sonnet 5.6 on
28 December 2026 (run r-203cadc981), about [CIDOC CRM](https://cidoc-crm.org/) 7.1.3. The terminal shows
its lines as `semantic-agent chat` prints them, with all 29 calls, but without the first lines and a greeting,
and cut where it says "...". The timeline below it has the three events of the file that the agent wrote.
The other two examples in that window are the commands of the page Changes and the small run of the page
Matching, as it was printed when the benchmark started it, with all its calls. Its command and its last lines
are shortened.
How fast the three play is `--pace` in `src/styles.css`.

The proposal on the page Changes is what `semantic-agent propose replace` makes of a
mistake in the [Pizza ontology](http://www.co-ode.org/ontologies/pizza/2.0.0) 2.0.0 (CC BY 3.0): the pizza
FourSeasons has the Portuguese label of another one. The answers in the code blocks are those of version 0.1.0b2, cut
where it says "...".

The two runs that play on the page Matching are from the `semantic-agent-benchmark` repository. A script
for each takes only the steps, their times, the numbers and the names from it, and no paths. To show
other runs:

```bash
B=path/to/semantic-agent-benchmark
uv run read_run.py $B/snapshots/2026-12-17_13h42_run_dec_15 $B/DH $B/reference \
    inkling-2-mini-1m arch4_pactols-parthenos judge-on 1
uv run read_large_run.py $B/api/anatomy/run_dec_16/runs/claude-opus-5.5-medium/rep1 \
    $B/anatomy/reference/reference.rdf
```

The first script reads small runs of the agent `matcher`, the second one runs of the `large-matcher`.
In the second one, `SHOWN` says which class of each part is opened while the run plays, and `BRANCHES`
how the larger ontology is divided for the drawing. Every class with its choices and reasons goes into
`docs/matching/anatomy.json`, which a browser loads only when that run is shown. The texts about the runs in
`source/matching.md`, and the steps and times above them in `src/matching.html`, are written by hand,
so change those too.

The numbers on the page Results are from the
[published results](https://github.com/Semantic-Agent/semantic-agent-benchmark-result). When these change:

```bash
uv run read_results.py path/to/semantic-agent-benchmark-result
```

This replaces `source/results.json`, and with it the tables, the marks, the diagrams and the three
numbers at the top. The texts in `source/results.md` and above the diagrams in `src/plots.html` name some of the
numbers too, such as 132 of 139, so change those by hand.

The typefaces, [Commissioner](https://github.com/kosbarts/Commissioner) and
[Reddit Mono](https://github.com/reddit/redditsans), are in `source/static/fonts/` with their licence,
so a visitor's browser asks no other server for them.

### The figures

The supplementary figures, S1 and on, are at <https://semantic-agent.github.io/figures/>, and each has an
address of its own, such as `/figures/#agents`. To replace some, or to add one, give their PDFs to the
script:

```bash
uv run add_figures.py path/to/figures/pdf/agents.pdf
```

It puts an SVG for the page and the PDF into `source/static/figures/`, and needs `pdftocairo` (from
poppler-utils). A new figure also needs its entry in `source/figures.yaml`. The figures are numbered in
the order of that file, so one that is added in the middle moves the numbers after it. The figures that
are printed in the paper itself are not repeated here.

Figures that are not published yet can be in a folder `additional/`, which git ignores: their entries in
`additional/figures.yaml`, and their files in `additional/figures/`. Where that folder is, the site gets a
second page, `/figures/additional/`, and links to it; the site on GitHub is built without them. To publish
them, remove `/additional/` from `.gitignore`.

### A blog

A Markdown file in `source/post/` becomes a blog post. With the first one the site also gets a blog
index, an RSS feed and *Blog* in the menu.
[How to write a post](https://puyuwang.org/oxie/guide/content/)

`uv lock --upgrade-package oxie` takes a newer oxie, up to the limit in `pyproject.toml`.

## Publish it

A push to `main` builds and publishes the site, as `.github/workflows/publish.yml` says. This needs
one setting in the repository: *Settings*, *Pages*, *Source*: *GitHub Actions*.
