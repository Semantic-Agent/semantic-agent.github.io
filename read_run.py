"""Makes source/run-places.json, the matching run that the page Matching replays, from a run of the benchmark.

    uv run read_run.py SNAPSHOT TEST-CASES REFERENCES MODEL CASE SETTING REPEAT

SNAPSHOT is a folder of semantic-agent-benchmark/snapshots/ with its two zip
files unpacked; TEST-CASES and REFERENCES are the folders DH/ and reference/
beside it. The step numbers, the times and what each step looked at are read
from the run's log, and so is what the run printed, for the example "Match" of
the home page: the calls, and how it ended. Nothing else of the log is taken: it
also holds the paths of the machine it ran on.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
SKOS = "{http://www.w3.org/2004/02/skos/core#}"
ALIGNMENT = "{http://knowledgeweb.semanticweb.org/heterogeneity/alignment}"
LANGUAGE = "{http://www.w3.org/XML/1998/namespace}lang"


def last(iri: str) -> str:
    return re.split("[/#]", iri)[-1]


def concepts(file: Path) -> tuple[dict, dict]:
    """The names of the concepts of a SKOS file, in English where there is one, and what each is below."""
    names, above = {}, {}
    for entity in ET.parse(file).getroot():
        key = last(entity.get(RDF + "about", ""))
        labels = {label.get(LANGUAGE): label.text for label in entity.findall(SKOS + "prefLabel")}
        if labels and entity.find(SKOS + "hasTopConcept") is None:
            names[key] = labels.get("en") or labels.get("fr") or next(iter(labels.values()))
        for broader in entity.findall(SKOS + "broader"):
            above[key] = last(broader.get(RDF + "resource"))
    # The scheme itself has a label too, but no concept is above or below it.
    linked = {*above, *above.values()}
    return {key: name for key, name in names.items() if key in linked}, above


def pairs_of(file: Path) -> list:
    """The pairs of an alignment, in either way of writing its cells."""
    text = file.read_text(encoding="utf-8")
    found = re.findall(r'<entity1 rdf:resource="([^"]+)"\s*/>\s*<entity2 rdf:resource="([^"]+)"', text)
    return [(last(a), last(b)) for a, b in found]


def seconds(clock: str) -> float:
    hours, minutes, rest = clock.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest)


def listed(names: list) -> str:
    """Names as words, such as "a, b and c"."""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def shortly(names: list) -> str:
    """The same for a few of them, such as "a, b and 6 more"."""
    return listed(names if len(names) < 4 else [*names[:2], f"{len(names) - 2} more"])


def sentence(parts: list) -> str:
    """What a step did, as one sentence."""
    words = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + ", and " + parts[-1]
    return words[0].upper() + words[1:] + "."


def verdict(pairs: dict, left: dict, right: dict) -> str:
    """How the pairs that were kept compare with the reference alignment."""
    kept = [facts["true"] for facts in pairs.values() if facts["kept"]]
    missed = [f"{left[a]} and {right[b]}" for (a, b), facts in pairs.items() if facts["true"] and not facts["kept"]]
    said = f"finished. {f'All {len(kept)}' if all(kept) else f'{sum(kept)} of the {len(kept)}'} pairs are in the reference alignment"
    return said + (f", which has one more: {missed[0]}" if len(missed) == 1 else "")


def read_steps(log: list) -> tuple[list, float]:
    """The steps of a run: when each ended, and its tool calls as (tool, what it was given, whether it worked)."""
    start, steps = seconds(log[0].split()[0]), []
    for line in log:
        found = re.match(r"(\d\d:\d\d:\d\d\.\d+)  (\w+) +(.*)", line)
        if not found:
            continue
        at, area, words = seconds(found[1]) - start, found[2], found[3]
        if area == "model" and words.startswith("reply "):
            steps.append({"at": round(at, 1), "calls": [], "questions": 0})
        elif area == "alignments" and (asked := re.search(r"(\d+) question\(s\)", words)):
            steps[-1]["questions"] += int(asked[1])
        elif area == "tools" and (call := re.match(r"(\w+) (\{.*)", words)):
            steps[-1]["calls"].append((call[1], call[2], "): could not: " not in words and "}: could not: " not in words))
            steps[-1]["at"] = round(at, 1)
    return steps, at


def printed_by(log: list) -> dict:
    """What one saw in the terminal: a line for each call, with the number of its step, and the last lines."""
    calls = [line for line in log if re.match(r" *\d+  \w+", line)]
    end = [line for line in log[log.index("Finished."):] if re.match(r"Finished\.|summary: |Second opinions: ", line)]
    assert not any(re.search(r"(?<![\w<])/\w+/\w+", line) for line in calls + end), "a path of the machine is in what is taken"
    return {"calls": calls, "end": end}


def main(snapshot: str, cases: str, references: str, model: str, case: str, setting: str, repeat: str) -> None:
    run = Path(snapshot, "run-logs/runs", model, case, setting, f"rep{repeat}", "run.log")
    log = run.read_text(encoding="utf-8").splitlines()
    kept = pairs_of(Path(snapshot, "results", model, "alignments", f"{case}__{setting}__rep{repeat}.rdf"))
    true = pairs_of(Path(references, case, "reference.rdf"))
    left, right = re.search(r"Match (\S+) with (\S+)\.", log[0]).groups()
    names, above = {}, {}
    for ontology, file in ((left, "source.rdf"), (right, "target.rdf")):
        names[ontology], above[ontology] = concepts(Path(cases, case, file))

    steps, took = read_steps(log)
    pairs = {pair: {"kept": pair in kept, "true": pair in true} for pair in [*kept, *true]}
    told = []
    for step in steps:
        opened, words, searched, whole = {left: [], right: []}, [], None, set()
        asks, tools, questions = [], [], []
        for tool, given, worked in step["calls"]:
            if tool not in tools:
                tools.append(tool)
            ontology = (re.search(r'"ontology": "([^"]+)"', given) or [None, None])[1]
            if tool == "describe_entity":
                key = re.search(r'"entity": "([^"]+)"', given)[1]
                if worked and key not in opened[ontology]:
                    opened[ontology].append(key)
            elif tool == "search_entities":
                searched = ontology
                words.append("“" + re.search(r'"text": "([^"]+)"', given)[1] + "”")
            elif tool == "class_tree":
                whole.add(ontology)
            elif tool == "find_candidates":
                whole |= {left, right}
            elif tool == "judge_pairs":
                # The log keeps the beginning of a long call: the first question is in it, with
                # the names, and in most cases the beginning of the id.
                first = re.match(r'\{"questions": \[\{"candidates": \["([^"]+)"\], "doubt": "\S+ (.+?)(?: \(| vs )', given)
                begins = (re.search(r'"entity": "(\w+)', given) or ["", ""])[1]
                source = next(key for key, name in names[left].items() if name == first[2] and key.startswith(begins))
                pairs.setdefault((source, first[1]), {"kept": False, "true": False})
                asks.append(((source, first[1]), worked))
                if question := re.search(r" vs \S+ .+?: ([^\":]+\?)\"", given):
                    questions.append(question[1])

        def say(name: Callable) -> str:
            """What the step did. "name" makes words of several names: all of them, or a few."""
            says = []
            if tools == ["list_ontologies"]:
                says.append("asks which ontologies there are")
            if "class_tree" in tools:
                says.append("reads the tree of " + listed(sorted(whole)))
            if "find_candidates" in tools:
                says.append("compares all the names, to get candidates")
            for ontology, keys in opened.items():
                if keys:
                    says.append(f"opens {name([names[ontology][key] for key in keys])} in {ontology}")
            if searched:
                says.append(f"searches {searched} for {name(words)}")
            for (source, target), worked in asks:
                a, b = names[left][source], names[right][target]
                if worked:
                    many = f"{step['questions']} second opinions" if step["questions"] > 1 else "a second opinion"
                    says.append(f"asks for {many}, first on {a} and {b}")
                else:
                    says += [f"asks for second opinions, first on {a} and {b}", "gets no usable answer"]
            if "save_alignment" in tools:
                says.append(f"keeps {len(kept)} pairs")
            if "finish" in tools or not says:
                says.append(verdict(pairs, names[left], names[right]))
            return sentence(says)

        told.append({
            "at": step["at"], "tools": tools, "says": say(shortly), "all": say(listed), "questions": questions,
            "left": opened[left], "right": opened[right],
            "whole": sorted(whole | ({searched} if searched else set())),
            "asks": [list(pair) for pair, _ in asks], "saves": "save_alignment" in tools,
        })

    shown = {pair[1] for pair in pairs} | {key for step in told for key in step["right"]}
    result = {
        "model": model, "case": case, "setting": setting, "repeat": int(repeat), "seconds": round(took),
        "left": {"name": left, "concepts": {key: [name, above[left].get(key)] for key, name in names[left].items()}},
        "right": {"name": right, "count": len(names[right]),
                  "concepts": {key: names[right][key] for key in names[right] if key in shown}},
        "reference": len(true),
        "pairs": [{"left": a, "right": b, **facts} for (a, b), facts in pairs.items()],
        "steps": told,
        "printed": printed_by(log),
    }
    text = json.dumps(result, ensure_ascii=False, indent=1)
    # A list of plain values on one line.
    text = re.sub(r"\[\s*((?:\"[^\"\n]*\"|null)(?:,\s*(?:\"[^\"\n]*\"|null))*)\s*\]",
                  lambda found: "[" + re.sub(r",\s+", ", ", found[1]) + "]", text)
    Path("source/run-places.json").write_text(text + "\n", encoding="utf-8")
    print(f"source/run-places.json: {len(told)} steps, {len(kept)} pairs kept, {len(true)} in the reference")


if __name__ == "__main__":
    if len(sys.argv) != 8:
        sys.exit(__doc__)
    main(*sys.argv[1:])
