---
Menu: Agents
Link: Give an agent a task
Teaser: Five agents, each for one kind of work. A check decides whether a result is accepted, and every run is recorded step by step.
Title: Give an agent a task
Summary: It works by itself until the task is done, or gives up and says why. It can propose changes, but it cannot accept them.
---

<section class="split" markdown="1">

## Each result is checked before you get it

<div markdown="1">

```
$ semantic-agent agent run explorer "What can be written by an author?"
```

| Agent | A task for it | Its result is accepted only if |
|---|---|---|
| explorer | What can be written by an author? | every entity it names exists in the project |
| editor | Add a class for poems, below Work. | it holds at least one proposal made in this run |
| placer | Place 'Novel' in library. | the proposal adds one class, below the classes it names |
| matcher | Match library with shop. | the list of pairs exists and was made in this run |
| large-matcher | Match mouse with human. | every class was examined, or it says why not |

If the check fails, the agent is told why and goes on working.
[Which tools each agent has](/figures/#agents), and [more about agents](/Semantic-Agent/MANUAL/#agents)

</div>

</section>

<section class="split" markdown="1">

## Every run is recorded

<div markdown="1">

```
$ semantic-agent run list
$ semantic-agent run show r-3f9a1c0b72
```

You can read later what the model was told, each tool it called and what came back, with tokens and
time. Two runs of the same task can differ, so look at what an agent found before you use it.

</div>

</section>

<section class="split" markdown="1">

## Or talk with the assistant

<div markdown="1">

| Where | What to run |
|---|---|
| [In a chat](/Semantic-Agent/MANUAL/#chat), where each proposal is put to you | `semantic-agent chat` |
| [From a script](/Semantic-Agent/MANUAL/#one-task-without-a-chat--p), where nothing is accepted | `semantic-agent -p "TASK"` |
| [In Claude Code](/Semantic-Agent/MANUAL/#chat-in-claude-code), after you register your project once | `claude mcp add semantic-agent -- semantic-agent mcp --project PATH` |

</div>

</section>
