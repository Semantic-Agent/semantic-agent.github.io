"""Makes source/run-anatomy.json, the large run on the page Matching, from a run of the agent large-matcher.

    uv run read_large_run.py RUN REFERENCE

RUN is the folder of the run, in which semantic-agent worked. It has the record
of each step, each pair and each question to the model, and the agent's table of
everything it considered: that says for each class in which part of its ontology
it is, and which names are written most alike. The times are from run.log. How
many pairs there are is compared with the record at the end, and with the log
after each change.

Only names, numbers, times and the reasons that the model gave are taken: the
folder also holds the paths of the machine it ran on. And only classes count, as
in the benchmark's score: a pair of two properties is left out.
"""
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from read_run import last, pairs_of, seconds

RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
RDFS = "{http://www.w3.org/2000/01/rdf-schema#}"
OWL = "{http://www.w3.org/2002/07/owl#}"

# The question that is shown for each part, by its class in the smaller ontology, and one of the pairs that
# the agent adds by itself. Most end in a right pair, but not all: two in none, and one in a pair that is not
# in the reference.
SHOWN = {
    2: "MA_0000114", 3: "MA_0002345", 4: "MA_0000899", 5: "MA_0001106", 6: "MA_0000322", 7: "MA_0001716",
    8: "MA_0000448", 9: "MA_0000869", 10: "MA_0001101", 11: "MA_0001347", 12: "MA_0001521", 13: "MA_0000429",
    14: "MA_0000449", 15: "MA_0002616", 16: "MA_0002685", 17: "MA_0001991", 18: "MA_0002090", "added": "MA_0001423",
}

# The agent does not cut the larger ontology. For the drawing these classes divide it: each of the others
# belongs to the nearest one above it, or to the first of these if two are equally near.
BRANCHES = {
    "NCI_C13056": "Muscle", "NCI_C12366": "Bone", "NCI_C25769": "Musculoskeletal System", "NCI_C12372": "Artery",
    "NCI_C12814": "Vein", "NCI_C25762": "Cardiovascular System", "NCI_C13031": "Brain", "NCI_C13040": "Nervous System",
    "NCI_C38626": "Special Senses", "NCI_C25763": "Gastrointestinal System", "NCI_C34061": "Reproductive System",
    "NCI_C38617": "Head and Neck", "NCI_C13035": "Urinary System", "NCI_C13037": "Respiratory System",
    "NCI_C32221": "Other Body Part", "NCI_C13018": "Organ", "NCI_C13319": "Gland", "NCI_C12964": "Connective Tissue",
    "NCI_C12749": "Membrane", "NCI_C45714": "Epithelial Tissue", "NCI_C12801": "Tissue", "NCI_C12508": "Cell",
    "NCI_C13236": "Body Fluid", "NCI_C12680": "Body Region", "NCI_C12219": "Other Concept",
}


def read_name(words: str) -> tuple:
    """The key and the name of a class that is written as: MA_0000003 "organ system"."""
    key, _, name = words.partition(" ")
    return key, name.strip('"').replace("_", " ")


def read_table(table: Path) -> dict:
    """The classes of both ontologies: for each its name, its part, and the names that are written most alike."""
    with table.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    # The properties are a part of their own, the last one.
    others = {(row["ontology"], row["part"]) for row in rows if row["name"] == "ObsoleteProperty"}
    classes = {}
    for row in rows:
        if (row["ontology"], row["part"]) in others:
            continue
        key, name = read_name(row["name"])
        assert key == last(row["IRI"]) or row["IRI"].endswith(key), row
        alike = [(read_name(one)[0], round(float(score) * 100)) for score, one in
                 (each.split(" ", 1) for each in row["best candidates"].split("; ") if each)]
        classes.setdefault(row["ontology"], {})[key] = {"name": name, "part": int(row["part"]), "alike": alike,
                                                        "lost": row["what became of it"] == "lost its partner"}
    return classes


def read_branches(file: Path, keys: list) -> dict:
    """The class of BRANCHES to which each class belongs."""
    above = {}
    for entity in ET.parse(file).getroot().iter(OWL + "Class"):
        if entity.get(RDF + "about"):
            above[last(entity.get(RDF + "about"))] = [
                last(parent.get(RDF + "resource")) for parent in entity.findall(RDFS + "subClassOf") if parent.get(RDF + "resource")]

    def branch(key: str) -> str:
        level, seen = [key], set()
        while level:
            if found := [one for one in BRANCHES if one in level]:
                return found[0]
            seen.update(level)
            level = [parent for one in level for parent in above.get(one, []) if parent not in seen]
        return "NCI_C12219"  # a few classes that describe the ontology itself

    return {key: branch(key) for key in keys}


def read_answers(folder: Path) -> dict:
    """What the model said about each class it was asked to decide: a list of answers, the latest at the end.

    An answer is (relation, class of the other ontology or None, reason). The
    first of the two rounds only sorts out candidates, and gives no reason.
    """
    judged = [json.loads(file.read_text(encoding="utf-8")) for file in folder.glob("*.json")]
    answers = {}
    for one in sorted(judged, key=lambda one: one["asked_at"]):
        if "first of two rounds" in one["instructions"]:
            continue
        things = re.split(r"(?m)^THING \d+\n", one["question"])[1:]
        assert len(things) == len(one["answer"]["things"])
        for thing, said in zip(things, one["answer"]["things"]):
            key = re.match(r"class (\S+)", thing)[1]
            others = re.findall(r"(?m)^\d+\. class (\S+)", thing)
            other = others[said["candidate"] - 1] if said["candidate"] else None
            answers.setdefault(key, []).append((said["relation"] if other else "none", other, said["reason"], said["sure"]))
    return answers


def read_calls(log: list) -> list:
    """The tool calls in the log: when each ended, and what the log says about alignments before that."""
    start, calls, notes = seconds(log[0].split()[0]), [], []
    for line in log:
        found = re.match(r"(\d\d:\d\d:\d\d\.\d+)  (\w+) +(.*)", line)
        if not found:
            continue
        at = (seconds(found[1]) - start) % 86400  # it may run past midnight
        if found[2] == "alignments":
            notes.append((at, found[3]))
        elif found[2] == "tools" and (call := re.match(r"(\w+) \{", found[3])):
            calls.append({"at": at, "tool": call[1], "notes": notes})
            notes = []
    return [*calls, {"at": at, "tool": "finish", "notes": []}]


def main(folder: str, reference: str) -> None:
    folder = Path(folder)
    (record,) = (folder / ".semantic-space/runs").glob("*.json")
    (alignment,) = (folder / ".semantic-space/alignments").glob("*.json")
    (table,) = (folder / "matching").glob("*/considered.tsv")
    steps = json.loads(record.read_text(encoding="utf-8"))["steps"]
    kept = json.loads(alignment.read_text(encoding="utf-8"))
    classes = read_table(table)
    left, right = classes[kept["source"]], classes[kept["target"]]
    branches = read_branches(folder / f"ontologies/{kept['target']}.owl", list(right))
    answers = read_answers(folder / ".semantic-space/judgments")
    true = set(pairs_of(Path(reference)))

    # The pairs, by what found them.
    how = {"by equal names": "names", "by a judgment": "model", "by a judgment, not sure": "model", "by an agent": "agent"}
    pairs = {(last(pair["source"]), last(pair["target"])): pair for pair in kept["pairs"]}
    others = len(pairs)
    pairs = {pair: facts for pair, facts in pairs.items() if pair[0] in left}
    others -= len(pairs)
    found = {pair: how[facts["found_by"]] for pair, facts in pairs.items()}
    removed = [(last(pair["source"]), last(pair["target"])) for pair in kept["removed"]]
    added = {pair for pair, by in found.items() if by == "agent"}
    first = {pair[0]: pair[1] for pair in [*(pair for pair in found if pair not in added), *removed]}

    # What became of each class in its part, before the agent looked at the gaps.
    things, order = [], {key: at for at, key in enumerate(right)}
    for key, facts in left.items():
        thing = {"name": facts["name"], "part": facts["part"], "alike": [[order[other], score] for other, score in facts["alike"]]}
        said = answers.get(key, [])
        if key in first and found.get((key, first[key])) == "names":
            thing |= {"end": "names", "with": order[first[key]]}
        elif key in first:
            by = next(one for one in reversed(said) if one[1] == first[key])
            thing |= {"end": "same", "with": order[first[key]], "why": by[2]} | ({} if by[3] else {"unsure": True})
        elif said:
            relation, other, why, _ = said[-1]
            # "Same", and still no pair: the other class went to a stronger pair.
            thing |= {"end": "taken" if relation == "same" else relation, "why": why} | ({"with": order[other]} if other else {})
        elif facts["lost"]:
            # It had a partner of the same name, but that was in a pair already.
            thing |= {"end": "taken", "with": order[facts["alike"][0][0]]}
        else:
            # The first round found no candidate worth a closer look, or there was none.
            thing |= {"end": "none"}
        things.append(thing)
    place = {key: at for at, key in enumerate(left)}

    def named(pair: tuple) -> str:
        return f"{left[pair[0]]['name']} = {right[pair[1]]['name']}"

    parts = max(one["part"] for one in left.values())
    in_part = {part: [things[place[key]] for key in left if left[key]["part"] == part] for part in range(1, parts + 1)}

    moments, total = [], 0
    calls = [call for step in steps for call in step["calls"]]
    logged = read_calls((folder / "run.log").read_text(encoding="utf-8").splitlines())
    assert [call["name"] for call in calls] == [call["tool"] for call in logged]
    for call, entry in zip(calls, logged):
        tool, given, notes = call["name"], call["arguments"], entry["notes"]

        def number(pattern: str) -> int:
            """The first number that the log gives in these words."""
            return next(int(match[1]) for _, words in notes if (match := re.search(pattern, words)))

        def tell(kind: str, says: str, at: float = entry["at"], **more) -> None:
            moments.append({"kind": kind, "at": round(at), "tool": tool if tool != "finish" else "", "says": says, "pairs": total, **more})

        if tool == "find_parts":
            tell("cut", f"The agent cuts the smaller ontology into parts of at most {number(r'the largest (\d+)')} classes. It takes one after another.")
        elif tool == "match_ontologies" and given["source_part"] <= parts:
            part = given["source_part"]
            here = in_part[part]
            by = {end: sum(1 for thing in here if thing["end"] == end) for end in ("names", "same", "taken")}
            assert by["names"] + by["same"] == number(r"already; (\d+) pair"), part
            began = next(at for at, words in notes if words.startswith("grouped:"))
            asked, left_over = number(r"(\d+) to ask about"), len(here) - by["names"]
            shown = {"shown": place[SHOWN[part]]} if part in SHOWN else {}
            total += by["names"]
            if part == 1:
                assert by["names"] == by["same"] == 0
                tell("answer", f"This is only the top of the ontology. The model is asked about {asked} class, and finds no partner.", part=part)
                continue
            # The first part is explained; for the others it is enough to say how many.
            first_one = not any(moment["kind"] == "ask" for moment in moments)
            tell("names", f"{by['names']} of the {len(here)} classes have a partner with the same name."
                 + " These pairs need no model." * first_one, began, part=part)
            rest = f"the other {asked}" if asked == left_over else f"{asked} of the other {left_over}"
            tell("ask", f"The model is asked about {rest}" + (", ten at a time. Each class comes with the names that are written most alike."
                 if first_one else "."), began, part=part, **shown)
            total += by["same"]
            tell("answer", (f"It finds a partner for {by['same']} of them" if by["same"] else "It finds no partner for them")
                 + (", and gives a reason for each class that it looked at more closely." if first_one else "."), part=part, **shown)
        elif tool == "remove_pairs":
            gone = [tuple(pair.split("=")) for pair in given["pairs"]]
            assert sorted(gone) == sorted(removed)
        elif tool == "add_pairs":
            new = [(pair["source"], pair["target"]) for pair in given["pairs"]]
            assert set(new) <= added
            why = {(pair["source"], pair["target"]): pair["reason"] for pair in given["pairs"]}
            swap = {pair[1] for pair in new} <= {pair[1] for pair in removed}
            total += len(new) - len(removed) * swap
            rows = [[place[a], order[b], why[a, b]] for a, b in new]
            if swap:
                tell("swap", f"The agent looks again, and gives {len(new)} partners to the class that has the same name.", new=rows,
                     old=[[place[a], order[b]] for a, b in removed])
            elif any("Vertebra" in right[pair[1]]["name"] for pair in new):
                vertebrae = sum("Vertebra" in right[pair[1]]["name"] for pair in new)
                rows.sort(key=lambda row: row[0] != place[SHOWN["added"]])
                tell("add", f"It adds {len(new)} more pairs by itself. {vertebrae} of them are vertebrae, which the two ontologies write differently.", new=rows)
            else:
                tell("add", f"It adds {len(new)} pairs by itself, with a reason for each.", new=rows)
        elif tool == "find_missing" and not any(moment["tool"] == tool for moment in moments):
            tell("gaps", "All parts are done. Now the agent looks for gaps: classes without a partner that stand beside a pair.")
        elif tool == "finish":
            right_ones = len(set(found) & true)
            tell("check", f"The benchmark has a reference, which the agent does not see. {right_ones:,} of the {total:,} pairs are in it, "
                          f"{total - right_ones} are not, and {len(true) - right_ones} are missing.")
        sized = [int(match[1]) for _, words in notes if (match := re.search(r"which has (\d+) now", words))]
        # The part with the properties comes last, and the pair in it is not counted here.
        assert not sized or tool == "remove_pairs" or sized[-1] - total in (0, others), (tool, sized, total)
    assert total == len(found)

    for a, b in set(found) - true:
        things[place[a]]["wrong"] = True
    for a, b in removed:
        things[place[a]]["removed"] = True
    for a, b in added:
        things[place[a]]["later"] = [order[b], pairs[a, b]["reason"]]
    missed = sorted([place[a], order[b]] for a, b in true - set(found))
    many = {part: len(here) for part, here in in_part.items()}
    roots = {part: "" for part in many}
    for row in re.findall(r"(?m)^ +(\d+) .*\)  +(.+)$", next(call["answer"] for call in calls if call["name"] == "find_parts")):
        if int(row[0]) in roots:
            roots[int(row[0])] = row[1]

    result = {
        "left": {"name": kept["source"], "parts": [[*describe(roots[part]), many[part]] for part in many]},
        "right": {"name": kept["target"], "branches": [[name, list(branches.values()).count(key)] for key, name in BRANCHES.items()],
                  "classes": [[facts["name"], list(BRANCHES).index(branches[key])] for key, facts in right.items()]},
        "reference": len(true), "missed": missed, "moments": moments, "things": things,
    }
    lines = ",\n".join(f' {json.dumps(key)}: ' + (
        "[\n" + ",\n".join("  " + json.dumps(one, ensure_ascii=False) for one in value) + "\n ]" if key in ("moments", "things")
        else json.dumps(value, ensure_ascii=False)) for key, value in result.items())
    Path("source/run-anatomy.json").write_text("{\n" + lines + "\n}\n", encoding="utf-8")
    print(f"source/run-anatomy.json: {len(steps)} steps, {moments[-1]['at']} s, {total:,} pairs, {len(set(found) & true):,} of them right, {len(true):,} in the reference")
    for by in ("names", "model", "agent"):
        here = {pair for pair in found if found[pair] == by}
        print(f"  by {by}: {len(here)}, right: {len(here & true)}")


def describe(words: str) -> list:
    """A part of the smaller ontology in a few words, and in more, from how the tool describes it."""
    names = re.findall(r'\S+ "([^"]+)"', words)
    if "and its descendants" in words:
        return [names[0], f"“{names[0]}” and everything below it"]
    if not names:
        return ["the top", "the top of the ontology"]
    branches = f"{re.search(r'(\d+) branches below', words)[1]} branches, from “{names[-2]}” to “{names[-1]}”"
    if len(names) == 3:
        return [names[0], f"“{names[0]}” and {branches}"]
    return [f"{names[-2]} …", branches]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
