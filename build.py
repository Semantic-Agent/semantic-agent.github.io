"""Builds the project page of Semantic-Agent into docs/.

    uv run build.py

Needs Tailwind CSS beside it: run "npm ci" once before the first build.
"""
import json
import math
import re
from pathlib import Path

import frontmatter
import yaml
from oxie import Site, SiteConfig, SitemapEntry

import strands

# The pages besides the home page, in the order of the menu. Each is a text,
# source/NAME.md, and a template, src/NAME.html, and is served at /NAME/.
PAGES = ("changes", "matching", "agents", "models", "results")

# The site has a blog as soon as there is a post in source/post/.
HAS_POSTS = any(Path("source/post").rglob("*.md"))

# Figures that are not published yet are in the folder additional/, which git
# ignores. Where it is, the site has a page for them; without it, as on GitHub,
# there is neither the page nor a link to it.
HAS_ADDITIONAL = Path("additional/figures.yaml").exists()

config = SiteConfig(
    # source/, src/ and docs/ are oxie's defaults. Files in source/static land
    # at the root of the site, those in source/image in its folder image/.
    collect_dirs={"source/image": "docs/image", "source/static": "docs",
                  **({"additional/figures": "docs/figures/additional"} if HAS_ADDITIONAL else {})},
    # Templates in src/ that are a page by themselves.
    simple_pages={**{f"{name}.html": f"{name}/index.html" for name in (*PAGES, "figures")},
                  **({"additional.html": "figures/additional/index.html"} if HAS_ADDITIONAL else {})},
    feed=HAS_POSTS,
    # The colours of code in posts.
    pygments_style="github-dark" if HAS_POSTS else None,
)


def unbroken(code: str) -> str:
    """Code in which no option or id is broken at a hyphen."""
    return re.sub(r"(?<![^\s>])[\w-]*-(?:&gt;|[\w-]+)", r'<span class="nb">\g<0></span>', code)


def typed(html: str, start: float, each: float = 0.025, words: bool = False) -> str:
    """A text that comes letter by letter, or word by word, "each" seconds after the other from "start" on.

    What one hears instead of seeing it is the whole text, once. styles.css shows each part at its time, "--at".
    """
    number, parts = 0, []
    for part in re.split(r"(<[^>]+>)", html):
        if part.startswith("<"):
            parts.append(part)
            continue
        for one in re.findall(r"\s*\S+\s*" if words else r"&\w+;|.", part):
            parts.append(f'<span style="--at:{start + number * each:.2f}">{one}</span>')
            number += 1
    return (f'<span class="aside">{re.sub(r"<[^>]+>", "", html)}</span>'
            f'<span class="{"told" if words else "typed"}" style="--each:{each}" aria-hidden="true">{"".join(parts)}</span>')


def dress_code(html: str) -> str:
    """Makes code easier to read: what one types ("$ ...") stands out, and no option or id is broken at a hyphen."""

    def dress(found: re.Match) -> str:
        code = re.sub(r"(?m)^\$ (.*)$", r"<i>$</i> <b>\1</b>", found[1])
        return f"<code>{unbroken(code)}</code>"

    return re.sub(r"(?s)<code>(.*?)</code>", dress, html)


def at(value: float, low: float, high: float, log: bool = False) -> float:
    """Where a value is in a diagram, from 0 at "low" to 1 at "high"."""
    if log:
        value, low, high = map(math.log, (value, low, high))
    return round((value - low) / (high - low), 4)


def same_f1(f1: float, recall: tuple, precision: tuple) -> str:
    """The curve through all points with one F1, for a drawing of 100 by 100 that has recall to the right and precision up."""
    points = []
    for step in range(101):
        up = precision[0] + (precision[1] - precision[0]) * step / 100
        across = f1 * up / (2 * up - f1)
        if recall[0] <= across <= recall[1]:
            points.append(f"{100 * at(across, *recall):.2f} {100 - step}")
    return "M" + "L".join(points)


class ProjectSite(Site):
    """oxie's site, with more pages, the home page at "/" and no empty blog."""

    def __init__(self, config: SiteConfig) -> None:
        super().__init__(config)
        self.env.filters.update(unbroken=unbroken, typed=typed)
        self.env.globals.update(
            has_posts=HAS_POSTS,
            figures=self.read_figures("source/figures.yaml", "source/static/figures", "/figures/", "S"),
            additional=self.read_figures("additional/figures.yaml", "additional/figures", "/figures/additional/", "A")
            if HAS_ADDITIONAL else [],
            topics={name: self.read_page(name) for name in PAGES},
            fans=self.draw_fans(),
            runs={"places": self.read_places(), "anatomy": self.read_anatomy()},
            # What read_results.py makes, for the page Results.
            results=self.read_results(), at=at, same_f1=same_f1,
        )

    def draw_fans(self) -> dict:
        """The trees that open towards the right, by the page they are on."""
        return {
            "pages": strands.fan(
                "site\n" + "\n".join(f"  {name}" for name in PAGES), bends=[(300, 880)], trunk=0.5, gap=1.5),
            "agents": strands.fan(
                "agent\n  explorer\n  editor\n  placer\n  matcher\n  large-matcher", bends=[(560, 880)],
                rows=5.6, aim=1.6, trunk=0.9, gap=7, proposed=("editor", "placer", "matcher", "large-matcher")),
            "tasks": strands.fan(
                "work\n  none\n    look\n    change\n    ask\n  part\n    match\n    subsumption\n"
                "  model\n    chat\n    task\n    place\n    code",
                bends=[(520, 760), (800, 940)], rows=2.8, aim=0.9, trunk=0.92, gap=6,
                special={name: (5, 3.1) for name in ("look", "match", "chat")}),
            "results": strands.fan("results\n  humanities\n  anatomy\n  tasks", bends=[(560, 880)], rows=7.4, aim=1.9, trunk=0.9, gap=7),
        }

    # The two runs that the page Matching replays. Each has its drawings, "large" and "small", and its
    # "moments", which source/static/runs.js shows one after another: "at", the seconds since the start,
    # "wait", how many milliseconds a visitor gets for it, a "title", a line "sub" under it, and what
    # happened in words, "says".

    def read_places(self) -> dict:
        """The small run: source/run-places.json, which read_run.py makes. A moment is a step of the agent."""
        run = json.loads(Path("source/run-places.json").read_text(encoding="utf-8"))
        chapters = {1: "Reads both ontologies", 13: "Opens and searches", 39: "Asks for second opinions",
                    50: "Goes through the rest", 61: "Keeps its pairs"}
        opened, moments, doubts = {"left": set(), "right": set()}, [], set()
        kept = {(pair["left"], pair["right"]) for pair in run["pairs"] if pair["kept"]}
        for number, step in enumerate(run["steps"], 1):
            for side, keys in opened.items():
                keys.update(step[side])
            doubts.update(map(tuple, step["asks"]))
            saved = kept if step["saves"] or (moments and moments[-1]["pairs"][0]) else set()
            title = chapters.get(number) or moments[-1]["title"]
            wait = 2200 if step["asks"] else 1200 if step["all"] != step["says"] or number in chapters else 600
            moments.append({"at": step["at"], "wait": wait if number < 61 else 3000, "title": title,
                            "sub": f"Step {number} of {len(run['steps'])}", "tools": ", ".join(step["tools"]), "says": step["says"],
                            "all": " ".join([step["all"], *(f"The question: {question}" for question in step["questions"])]),
                            "counts": [len(keys) for keys in opened.values()], "pairs": [len(saved), len(doubts - saved)]})
        # For the home page: the pairs that were kept, each with the step in which the agent had come to both of
        # the two, in that order. It comes to one by opening it, or by asking about the pair. If it did neither,
        # it had found that one by a search, and the step of the other counts.
        bridge = []
        for pair in (pair for pair in run["pairs"] if pair["kept"]):
            keys = [pair["left"], pair["right"]]
            asked = next((number for number, step in enumerate(run["steps"], 1) if keys in step["asks"]), 0)
            came = [next((number for number, step in enumerate(run["steps"], 1) if key in step[side]), asked)
                    for side, key in zip(("left", "right"), keys)]
            bridge.append({"left": run["left"]["concepts"][keys[0]][0], "right": run["right"]["concepts"][keys[1]], "step": max(came)})
        bridge.sort(key=lambda pair: pair["step"])
        return {
            **run, "chapters": chapters, "moments": moments, "bridge": bridge, "sheaf": strands.sheaf(len(bridge)),
            "large": strands.replay(run, width=800, reach=150, row=23, thin=3.6, size=15, gap=1.5),
            "small": strands.replay(run, width=350, reach=16, row=31, thin=1.4, size=14, gap=0.15, every=7, flat=True),
        }

    def read_anatomy(self) -> dict:
        """The large run: source/run-anatomy.json, which read_large_run.py makes. A part has up to three moments.

        "data" is what runs.js needs to draw and to list every class. It is a
        file of its own, which is loaded when a visitor looks at this run.
        """
        run = json.loads(Path("source/run-anatomy.json").read_text(encoding="utf-8"))
        lie = strands.arrange(run)
        parts, moments = run["left"]["parts"], []
        titles = {"cut": "The plan", "swap": "A second look", "gaps": "The gaps", "add": "Pairs from the agent", "check": "The result"}
        # The first parts give time to read. After them it is enough to see how it goes on.
        waits = {"names": (2800, 1400, 800, 500), "ask": (5000, 2800, 1700, 650), "answer": (6500, 4500, 3000, 1200),
                 "cut": (2800,), "swap": (2400,), "gaps": (2400,), "add": (2800,), "check": (0,)}
        order = lie["order"][0]
        for moment in run["moments"]:
            place = order.index(moment["part"]) if "part" in moment else 0
            title = {"title": titles.get(moment["kind"]), "sub": ""}
            if "part" in moment:
                name, more, size = parts[moment["part"] - 1]
                title = {"title": name, "sub": f"Part {place + 1} of {len(parts)}, {size} classes: {more}"}
            wait = waits[moment["kind"]]
            moments.append({**moment, **title, "wait": wait[min(place, len(wait) - 1)]})
        large = strands.weave(run, lie, width=800, height=565, size=13.5, rooms=(212, 212), fan=32, least=16, every=14, gap=1.5, letters=25)
        small = strands.weave(run, lie, width=340, height=440, size=12, rooms=(104, 112), fan=10, least=12.5, every=30, gap=1.6,
                              letters=17, numbers=False)
        # The names that were written alike matter only where the model had to choose.
        things = [{key: value for key, value in thing.items() if key != "alike" or thing["end"] != "names"} for thing in run["things"]]
        return {
            **run, "moments": moments, "large": large.pop("svg"), "small": small.pop("svg"), "pairs": len(lie["pairs"]),
            "wrong": sum("wrong" in thing for thing in run["things"]),
            "data": {**run, "things": things, "moments": moments, "order": order, "places": lie["places"],
                     "drawings": {"large": large, "small": small}},
        }

    def read_results(self) -> dict:
        """The page Results: source/results.json, and its test cases from the easiest to the hardest, "by_mean"."""
        results = json.loads(Path("source/results.json").read_text(encoding="utf-8"))
        matching = results["humanities"]
        for index, case in enumerate(matching["cases"]):
            scores = [model["off"]["cases"][index][2] for model in matching["models"]]
            case.update(index=index, mean=sum(scores) / len(scores))
        matching["by_mean"] = sorted(matching["cases"], key=lambda case: -case["mean"])
        return results

    def read_page(self, name: str) -> dict:
        """A page of PAGES: what stands above its text, and the text itself."""
        page = frontmatter.load(f"source/{name}.md")
        return {**{key.lower(): value for key, value in page.metadata.items()},
                "href": f"/{name}/", "content": dress_code(self.markdown().convert(page.content))}

    def read_figures(self, texts: str, drawings: str, address: str, letter: str) -> list:
        """The sections of a figures.yaml, with what the page needs besides.

        Each section gets an "id"; each figure its "number", its "address" without .svg or .pdf, the
        "width" and "height" of its drawing, so that nothing moves while the drawings load, their "ratio",
        and in "points" how wide it is in print, which says how large its letters are.
        """
        sections = yaml.safe_load(Path(texts).read_text(encoding="utf-8"))
        number = 0
        for section in sections:
            section["id"] = re.sub(r"\W+", "-", section["section"].lower())
            for figure in section["figures"]:
                number += 1
                drawing = Path(drawings, f"{figure['file']}.svg").read_text(encoding="utf-8")
                width, height = map(int, re.search(r'width="(\d+)" height="(\d+)"', drawing).groups())
                points = float(re.search(r'viewBox="0 0 ([\d.]+) ', drawing)[1])
                figure.update(number=f"{letter}{number}", address=f"{address}{figure['file']}", width=width, height=height,
                              ratio=round(width / height, 3), points=round(points),
                              caption=self.markdown().convert(figure["caption"]))
        return sections

    def render_simple_pages(self) -> None:
        for page in self.config.simple_pages.values():
            (self.config.output_dir / page).parent.mkdir(parents=True, exist_ok=True)
        super().render_simple_pages()
        data = json.dumps(self.env.globals["runs"]["anatomy"]["data"], ensure_ascii=False, separators=(",", ":"))
        (self.config.output_dir / "matching/anatomy.json").write_text(data, encoding="utf-8")

    def generate_html(self) -> None:
        super().generate_html()
        if not HAS_POSTS:
            for name in ("blog_index.html", "posts_metadata.jsonld"):
                (self.config.output_dir / name).unlink()

    def sitemap_entries(self) -> list:
        home, blog, *rest = super().sitemap_entries()
        entries = [SitemapEntry(self.url_for(""), home.lastmod)]
        rest = [SitemapEntry(page.loc.removesuffix("index.html"), page.lastmod) for page in rest]
        return entries + [blog, *rest] if HAS_POSTS else entries + rest


if __name__ == "__main__":
    config.output_dir.mkdir(exist_ok=True)
    ProjectSite(config).build()
