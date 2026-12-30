---
Menu: Matching
Link: Match two ontologies
Teaser: You get a list of pairs, as an RDF Alignment file or an SSSOM table. Watch an agent find 11 of them, and another one 1,495, in runs from our benchmark.
Title: Match two ontologies
Summary: You get a list of pairs, and both ontologies stay as they are. Here are two real runs from our benchmark. Stop them where you like, and look up what the agent asked, what it chose, and why.
---

<section class="split" data-run="places" markdown="1">

## Archaeological places

<div markdown="1">

<div class="two" markdown="1">

**The task.** The agent `matcher` looks for the concepts that mean the same in PACTOLS, a French
thesaurus, and in the PARTHENOS vocabularies. This is a test case of the
[DH benchmark](https://doi.org/10.5281/zenodo.12731588), which the OAEI uses. The model is
Inkling-2-mini, an open-weight one.

**The steps.** The agent opens almost every concept of the small ontology. The large one it searches
by name, and it opens only what looks close. Where it is in doubt, it asks for a second opinion: these
pairs have a dashed line. The log of the run names only the first pair of each such request, so there
were more than you see.

**The result.** It keeps 11 pairs, and all of them are right. It misses one, deposit and depot. It
asked about that pair, was still not sure, and left it out.

**How typical is it?** It is one of the better runs, with F1 0.96. Over all eight test cases this model
has a mean F1 of 0.80 with second opinions, as here, and 0.79 without. [The results of all models](/figures/#matching-results)

</div>

</div>

</section>

<section class="split" data-run="anatomy" markdown="1">

## Mouse and human anatomy

<div markdown="1">

<div class="two" markdown="1">

**The task.** The agent `large-matcher` matches the anatomy of the mouse with that of the human, 2,744
classes with 3,304. This is the [Anatomy track](https://oaei.ontologymatching.org/2026/anatomy/) of
the OAEI. The model is Claude Opus 5.5.

**The steps.** The agent takes the mouse ontology a part at a time. You see three moments of each. First
come the pairs of the same name, 931 in all, which need no model. Then the model is asked about the
other classes, and each has lines to the names that are written most alike. Then the pairs that the model
found stay, 536 in all. At the end the agent moves two pairs, looks at the gaps and adds 26 more.

**What you can look up.** Stop at a part and open a class: you see what it was compared with, what the
model chose, and the reason it gave. The notes and searches of the agent are left out here. The branches
on the human side are ours, for the drawing.

**The result.** 1,438 of the 1,495 pairs are in the reference, and 78 of the reference are missing. All
28 that the agent chose by itself are right. 54 of the 57 that are not in the reference come from the
model, so look at these first. The last moment lists them all, with the reasons, and you can judge for
yourself.

**How typical is it?** The F1 is 0.955 by our own scoring. The best system of the OAEI 2026 has 0.951.
But this is a single run. In the same round GPT-5.5 had 0.954 and Claude Haiku 5.5 0.941, also in one
run each. Inkling-2-mini, the model of the small example, has a mean of 0.92 over three runs.

</div>

</div>

</section>

<section class="split" markdown="1">

## Equal names need no model

<div markdown="1">

```
$ semantic-agent alignment match library shop --method words
Kept alignment a-3c556a2ee2: library -> shop, 2 pairs, each proposed.
...
$ semantic-agent alignment show a-3c556a2ee2
...
  1  Book   = Book    0.90  proposed  by equal names
  2  Person = Person  0.90  proposed  by equal names
```

The library has an Author and the shop has a Writer. They are left over, because their names differ.
That is work for a model.

</div>

</section>

<section class="split" markdown="1">

## Different names do

<div markdown="1">

| Your case | What to run |
|---|---|
| two small ontologies | `semantic-agent agent run matcher "Match A with B."` |
| one or both have thousands of classes | `semantic-agent agent run large-matcher "Match A with B."` |
| the same fixed steps each time, no agent | `semantic-agent alignment match A B --method judgments` |

The agents read both ontologies and judge what they compare. The large-matcher works through the
smaller ontology a part at a time and keeps notes.
[How to match](/Semantic-Agent/#match-two-ontologies)

</div>

</section>

<section class="split" markdown="1">

## Take the pairs with you

<div markdown="1">

Look at the pairs, and take out what is wrong. The ending of the file then chooses its format: the
RDF Alignment format of the Ontology Alignment Evaluation Initiative, or an
[SSSOM](https://w3id.org/sssom) table.

```
$ semantic-agent alignment export a-3c556a2ee2 --to pairs.rdf
Exported a-3c556a2ee2: 2 pairs to pairs.rdf, as the OAEI's RDF Alignment format
```

</div>

</section>
