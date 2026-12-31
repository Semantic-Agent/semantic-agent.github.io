---
Menu: Results
Link: See how well it works
Teaser: Ontology matching on two tracks of the OAEI, and 28 tasks with known answers. Of the 139 runs of these tasks, 132 met their criterion.
Title: How well it works
Summary: The evaluation results of our paper, with ontology matching on two tracks of the OAEI and 28 tasks with known answers. We ran and scored everything ourselves, so these are not official results of the OAEI.
---

<section class="over" id="humanities" markdown="1">

## Matching small vocabularies

<div data-chart="humanities"></div>

<div class="two" markdown="1">

**The task.** Match eight pairs of small vocabularies, often in different languages, from the
[Digital Humanities track](https://oaei.ontologymatching.org/2026/digitalhumanities/) of the OAEI. Each
number is the mean F1 of three runs.

**What it shows.** Claude Fable 5.2, Claude Opus 5.5 and Inkling-2-mini, which has open weights, do best,
with about 0.80. A second opinion asks the same model again about unsure pairs, and rarely helps.

**Compared with others.** The best participant of OAEI 2026, LogMap KG, has 0.61. We scored our runs
ourselves, following the OAEI. [All participants](/figures/#matching-results)

**One exception.** \* Inkling-2-mini was reminded to finish after 60 and 100 replies.

</div>

The same runs as diagrams, without second opinions except in the third. Point at a model to see it in all four.

<div data-chart="plots"></div>

</section>

<section class="over" id="anatomy" markdown="1">

## Matching large ontologies

<div data-chart="anatomy"></div>

<div class="two" markdown="1">

**The task.** Match the anatomy of the mouse with that of the human, from the
[Anatomy track](https://oaei.ontologymatching.org/2026/anatomy/) of the OAEI. The reference has 1,516 pairs.
[Watch the run of Claude Opus 5.5](/matching/#anatomy)

**What it shows.** Each model finds more than nine in ten pairs. *Recall+* counts only the pairs that
comparing labels does not find. Each model ran once, so small differences may be chance.

</div>

</section>

<section class="over" id="tasks" markdown="1">

## 28 tasks with known answers

<div markdown="1">

Each mark is one run of Semantic-Agent 0.1.0b1: 99 with Claude Haiku 5.5, and 40 that test a command alone.
They show whether a function works, not how well it does in general.

<div data-chart="tasks"></div>

<div data-chart="seconds"></div>

</div>

</section>

<section class="split" id="data" markdown="1">

## Check it yourself

<div class="two three" markdown="1">

**The paper.** *Semantic-Agent: A Framework for Ontology Engineering with LLM-based Agents*

**The data.** [All results](https://github.com/Semantic-Agent/semantic-agent-benchmark-result) and
[the 28 tasks](https://github.com/Semantic-Agent/semantic-agent-eval)

**See more.** [Supplementary figures](/figures/),
[what was counted](https://github.com/Semantic-Agent/semantic-agent-benchmark-result/blob/main/Function_Evaluation_Result_Dec_2026/README.md#what-is-counted),
[credits and licences](https://github.com/Semantic-Agent/semantic-agent-benchmark-result/blob/main/Ontology_Matching_Result_Dec_2026/README.md#credits)

</div>

</section>
