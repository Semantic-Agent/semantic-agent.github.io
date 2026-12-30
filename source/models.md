---
Menu: Setup
Link: Choose your LLM
Teaser: Claude, a model at OpenAI, or one on your own server. It looks things up in your ontologies, answers questions and proposes changes.
Title: Choose your LLM
Summary: It looks things up in your ontologies, answers questions and proposes changes. It can be Claude, a model at OpenAI, or one on a server of your own.
---

<section class="split" markdown="1">

## Set it up

<div markdown="1">
<div class="two" markdown="1">
<div markdown="1">

### Claude

```
$ export ANTHROPIC_API_KEY=...
```

Used unless you say otherwise. You need a key for Anthropic's API.

</div>
<div markdown="1">

### OpenAI

```
$ export OPENAI_API_KEY=...
```

You need a key for OpenAI's API. Then add `--model openai` to a command.

</div>
</div>

### Your own server

```
[models.local]
provider = "openai-compatible"
base_url = "http://localhost:8000/v1"
model = "the-name-the-server-uses"
```

This goes into the project's file `models.toml`. The server has to speak OpenAI's protocol, as vLLM does.

### A plan, or a program you have

A ChatGPT plan works too, and so does the `claude` or `codex` program on your machine. Check first
that the terms of your plan allow it.
[How to set it up](/Semantic-Agent/MANUAL/#use-your-chatgpt-plan-in-the-terminal)

</div>

</section>

<section class="split" markdown="1">

## What the LLM is sent

<div class="two" markdown="1">

**What it works on:** names, labels, definitions, and the files you let it read. The command says
first which model that is and which service it goes to.
[All of it, in full](/Semantic-Agent/#what-happens-to-your-data)

**To keep everything on your own server,** make its model the usual one of your project. Your keys
stay in your shell. The tool writes none into a file, and the assistant never reads files that
usually hold secrets, such as `.env`.
[How to choose a model](/Semantic-Agent/#choose-a-model)

</div>

</section>
