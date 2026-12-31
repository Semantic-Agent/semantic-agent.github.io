"""Makes source/results.json, the numbers of the page Results, from the published results.

    uv run read_results.py path/to/semantic-agent-benchmark-result

It takes the scores, which runs met their criterion, and what the runs took. The
names that the page shows for the models, the vocabularies and the tasks are
here; the text around the numbers is source/results.md.
"""
import csv
import json
import re
import sys
from pathlib import Path
from statistics import median

MODELS = {
    "claude-fable-5.2-medium": "Claude Fable 5.2",
    "claude-opus-5.5-medium": "Claude Opus 5.5",
    "claude-haiku-5.5-medium": "Claude Haiku 5.5",
    "gpt-5.5-medium": "GPT-5.5",
    "gpt-6-luna-medium": "GPT-6 Luna",
    "inkling-2-mini-1m": "Inkling-2-mini",
    "qwen4-35b-a3b-1m": "Qwen4-35b-a3b",
    "qwen3.5-27b-full": "Qwen3.5-27b",
    "bienenelfe-1.1-1m": "Bienenelfe-1.1",
    "gigachat4-37b-a4b-bf16-1m": "Gigachat4-37b-a4b",
    "spark-x2.6-4b-1m": "Spark-x2.6-4b",
}
CASES = {
    "arch1_defc-pactols": ("DEFC", "PACTOLS", "Archaeology"),
    "arch2_idai-pactols": ("iDAI.world", "PACTOLS", "Archaeology"),
    "arch3_ironagedanube-pactols": ("Iron-Age-Danube", "PACTOLS", "Archaeology"),
    "arch4_pactols-parthenos": ("PACTOLS", "PARTHENOS", "Archaeology"),
    "cult1_idai-parthenos": ("iDAI.world", "PARTHENOS", "Cultural history"),
    "cult2_oeai-parthenos": ("OeAI", "PARTHENOS", "Cultural history"),
    "dhcs1": ("DHA Taxonomy", "UNESCO", "Digital humanities"),
    "dhcs2": ("TaDiRAH", "UNESCO", "Digital humanities"),
}
# The groups and names of the tasks are those of the figure validation-overview.
TASKS = {
    "Functions and agents": {
        "placement": "Concept placement", "thesaurus": "Placement in a SKOS thesaurus", "completion": "Subsumption completion",
        "matching": "Ontology matching", "relations": "Subsumption matching", "handover": "Handover to the large-matcher",
        "export": "Alignment export", "editing": "Requested edits", "review": "Detection of stale proposals",
        "control": "Human control of decisions", "records": "Queries on long-term memory"},
    "Use cases": {
        "quality": "Quality control", "nightly": "Scheduled rule checks", "labels": "Multilingual labels",
        "definitions": "Textual definitions", "retiring": "Term deprecation", "release": "Release migration",
        "languages": "Cross-lingual matching", "upkeep": "Alignment maintenance", "requirements": "Requirements coverage",
        "reuse": "Ontology selection", "memory": "Reuse of verified memory"},
    "Use of an ontology": {
        "questions": "Question answering", "sparql": "Query generation", "claims": "Claim verification",
        "search": "Entity search", "columns": "Table annotation", "guide": "Guide to an ontology"},
}


def table(file: Path) -> list[dict]:
    with file.open(encoding="utf-8", newline="") as lines:
        return list(csv.DictReader(lines, delimiter="\t"))


def numbers(row: dict, *names: str) -> list[float]:
    return [float(row[name]) for name in names]


def humanities(folder: Path) -> dict:
    """Each model with both settings: precision, recall and F1, over all test cases and for each."""
    cases, models = {}, {}
    for kind in ("off_the_shelf_models", "open_weights_models"):
        for row in table(folder / kind / "models.tsv"):
            model = models.setdefault(row["model"], {"name": MODELS[row["model"]], "open": kind.startswith("open")})
            model[row["setting"].removeprefix("judge-")] = {"mean": numbers(row, "precision", "recall", "f1"), "cases": {}}
        for row in table(folder / kind / "cases.tsv"):
            key = next(key for key in CASES if row["case"].startswith(key))
            # How many pairs the reference has: those that were found and those that were missed.
            cases[key] = round(float(row["tp"]) + float(row["fn"]))
            models[row["model"]][row["setting"].removeprefix("judge-")]["cases"][key] = numbers(
                row, "precision", "recall", "f1", "f1_min", "f1_max")
    for key, model in models.items():
        runs = table(folder.parent / "RawResults" / key / "summary.tsv")
        for setting in ("off", "on"):
            steps = [int(run["steps"]) for run in runs if run["setting"] == f"judge-{setting}"]
            assert len(steps) == 3 * len(CASES), f"{model['name']}, {setting}: {len(steps)} runs, not three of each test case"
            model[setting]["steps"] = median(steps)
            scores = model[setting]
            scores["cases"] = [scores["cases"][key] for key in CASES]
            mean = sum(case[2] for case in scores["cases"]) / len(CASES)
            assert abs(mean - scores["mean"][2]) < 0.001, f"{model['name']}, {setting}: the mean F1 is not that of its test cases"
    groups = {}
    for *_, group in CASES.values():
        groups[group] = groups.get(group, 0) + 1
    return {
        "groups": groups,
        "cases": [{"left": left, "right": right, "pairs": cases[key]} for key, (left, right, _) in CASES.items()],
        "models": sorted(models.values(), key=lambda model: -model["off"]["mean"][2]),
    }


def anatomy(file: Path) -> list[dict]:
    """Each model: its scores, and how many pairs were right, how many of the reference it missed, and how many were wrong."""
    rows = [{"name": MODELS[row["model"]],
             **dict(zip(("precision", "recall", "f1", "recall_plus"), numbers(row, "precision", "recall", "f1", "recall_plus"))),
             **{name: int(row[name]) for name in ("right", "missed", "wrong")}} for row in table(file)]
    for row in rows:
        right, missed, wrong = row["right"], row["missed"], row["wrong"]
        again = {"precision": right / (right + wrong), "recall": right / (right + missed), "f1": 2 * right / (2 * right + wrong + missed)}
        assert all(abs(score - row[name]) < 0.001 for name, score in again.items()), f"{row['name']}: the scores are not those of its pairs"
    assert len({row["right"] + row["missed"] for row in rows}) == 1, "the models do not have the same reference"
    return sorted(rows, key=lambda row: -row["f1"])


def tasks(folder: Path) -> list[dict]:
    """The tasks in their groups, each with what it asks and its runs."""
    asks = dict(re.findall(r"^\| `(\w+)` +\| (.+?\?) +\|", (folder / "README.md").read_text(encoding="utf-8"), re.M))
    runs = {}
    for row in table(folder / "runs.tsv"):
        run = {"kind": row["kind"], "done": row["done"] == "yes"}
        if row["by"] != "no-model":
            run.update(seconds=float(row["seconds"]), steps=int(row["steps"]))
        runs.setdefault(row["task"], []).append(run)
    assert set(runs) == {task for group in TASKS.values() for task in group}, "the tasks are not those that are named here"
    return [{"name": group, "tasks": [{"name": name, "asks": asks[task], "runs": runs[task]} for task, name in names.items()]}
            for group, names in TASKS.items()]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    [matching], [functions] = (list(Path(sys.argv[1]).glob(f"{name}_Result_*")) for name in ("Ontology_Matching", "Function_Evaluation"))
    results = {
        "humanities": humanities(matching / "DigitalHumanities/Scores"),
        "anatomy": anatomy(matching / "Anatomy/off_the_shelf_models/Scores/models.tsv"),
        "tasks": tasks(functions),
    }
    Path("source/results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    every = [run["done"] for group in results["tasks"] for task in group["tasks"] for run in task["runs"]]
    print(f"made source/results.json: {len(results['humanities']['models'])} models, {len(results['humanities']['cases'])} test cases, "
          f"{sum(every)} of {len(every)} runs met their criterion")
