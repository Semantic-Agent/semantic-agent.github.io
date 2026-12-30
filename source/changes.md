---
Menu: Changes
Link: Change an ontology
Teaser: You see which statements would go in and which would come out before anything happens. Your own file is only read.
Title: Nothing changes until you accept it
Summary: A model can only propose a change, and so can you. A proposal shows which statements would come out and which would go in. This one corrects a mistake in the Pizza ontology.
---

<section class="split" markdown="1">

## The same change in the terminal

<div markdown="1">

```
$ semantic-agent block get pizza --about FourSeasons
Block b-72ec946785@1c1db63b  (new)
...
$ semantic-agent propose replace b-72ec946785 four-seasons.ttl
Proposal p-b2a9cd056e  (proposed)
...
Nothing has been changed yet.
$ semantic-agent proposal accept p-b2a9cd056e
Accepted p-b2a9cd056e. Ontology 'pizza' has changed:
...
$ semantic-agent export pizza --to pizza-new.owl
Exported pizza: 1944 statements to pizza-new.owl
```

<div class="two" markdown="1">

A *block* is a piece of the ontology, here everything about one class. You rewrite its Turtle in a
file and hand it back, and only the difference becomes the proposal. A model edits an ontology in
the same way. [All about changes](/Semantic-Agent/MANUAL/#changing-an-ontology)

**A proposal can go out of date.** It can only be accepted while the ontology still says what the
proposal was made from. If something else changed the same block in the meantime, it is refused and
has to be made again.

</div>

</div>

</section>

<section class="split" markdown="1">

## Who may accept

<div class="two" markdown="1">

**You.** A chat asks you about each proposal: accept, reject, or later. With `-p`, in an agent's run
and through Claude Code, the tools that accept one are not there. (Claude Code can also type commands
itself; its own permission questions cover that.)

**The assistant, only if you say so.** `chat --mode auto` lets it decide for that one chat. Each
decision is shown, and recorded with its reason.
[Auto mode](/Semantic-Agent/MANUAL/#auto-mode)

</div>

</section>

<section class="split" markdown="1">

## Your ontology files are only read

<div class="folder" markdown="1">

- **pizza.owl** <span>Yours. The tool works on a copy of it.</span>
- **pizza-new.owl** <span>Written because you asked for it, with `export`.</span>
- **.semantic-space/** <span>What the tool keeps, in plain files that you can put under version control.</span>
  - **ontologies/pizza/** <span></span>
    - **base.owl** <span>Its copy of your file.</span>
    - **accepted.ttl** <span>The statements put in by proposals you accepted.</span>
    - **removed.json** <span>The statements they took out.</span>
  - **proposals/** <span>Every proposal, and what became of it.</span>
  - **alignments/** <span>The pairs between two ontologies.</span>
  - **runs/** <span>Every run and every chat.</span>
  - **models.toml** <span>The models of this project. Your keys stay in your shell.</span>

</div>

</section>
