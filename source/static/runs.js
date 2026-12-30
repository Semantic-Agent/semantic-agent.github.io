// The two matching runs that play on the page Matching. In the HTML each run
// stands at its end, and that is all one sees without JavaScript. Here each
// gets its buttons, and shows one moment after another: in the drawing, in
// words, and in the list. One run is shown at a time.

const number = (count) => count.toLocaleString("en");

/** An element with a class and what is in it: text, or other elements. */
function make(tag, name, ...inside) {
  const element = document.createElement(tag);
  if (name) element.className = name;
  element.append(...inside.filter((one) => one !== undefined));
  return element;
}

/** The buttons of a run. "show" is called with the number of a moment; 0 is the start. */
function player(run, moments, show) {
  const [button, slider, clock] = [".play", "input", ".clock"].map((name) => run.querySelector(name));
  const steps = run.querySelectorAll(".step");
  // Hours and minutes for a long run, minutes and seconds for a short one.
  const time = (seconds) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
  const end = moments.length;
  let [now, timer] = [end, 0];

  function go(to) {
    now = Math.min(Math.max(to, 0), end);
    const moment = moments[now - 1];
    show(now);
    run.classList.toggle("fast", Boolean(timer) && moment?.wait < 1300);
    clock.textContent = `${time(moment?.at ?? 0)} of ${time(moments[end - 1].at)}`;
    slider.value = now;
    slider.style.setProperty("--done", now / end);
    slider.setAttribute("aria-valuetext", `${now} of ${end}. ${moment?.title ?? "Start"}. ${moment?.says ?? ""}`);
    // Not "disabled", which would take the focus away from the button.
    steps[0].setAttribute("aria-disabled", now === 0);
    steps[1].setAttribute("aria-disabled", now === end);
  }
  function stop() {
    clearTimeout(timer);
    timer = 0;
    run.classList.remove("fast");
    button.textContent = now === end ? "Play again" : "Play";
  }
  function next() {
    if (run.hidden) return stop();
    go(now + 1);
    if (now === end) return stop();
    timer = setTimeout(next, moments[now - 1].wait);
  }
  function play() {
    if (now === end) go(0);
    button.textContent = "Pause";
    timer = setTimeout(next, now ? 300 : 1200);
  }
  /** Goes to a moment and stays there. */
  function jump(to) {
    stop();
    go(to);
    stop();
  }

  button.addEventListener("click", () => (timer ? stop() : play()));
  slider.addEventListener("input", () => jump(Number(slider.value)));
  for (const step of steps) step.addEventListener("click", () => jump(now + Number(step.dataset.by)));
  run.querySelector(".controls").hidden = false;
  return { play, stop, jump, playing: () => timer > 0 };
}

/** One stop for the Tab key in a long list; the arrow keys go from row to row. */
function arrows(list, rows) {
  list.addEventListener("keydown", (event) => {
    const by = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    const all = [...list.querySelectorAll(rows)];
    const next = all[all.indexOf(document.activeElement) + by];
    if (!by || !next) return;
    event.preventDefault();
    next.focus();
  });
}

/** Scrolls a list, and not the page, so that a row is in view. */
function reveal(list, row, above = 0) {
  list.scrollTop += row.getBoundingClientRect().top - list.getBoundingClientRect().top - above;
}

/** Numbers as a bar, each as [number, words, class]. */
function measure(bar, shares) {
  bar.replaceChildren(...shares.filter(([many]) => many).map(([many, words, name]) => {
    const share = make("span", name, make("b", "", number(many)), ` ${words}`);
    share.style.flexGrow = many;
    return share;
  }));
}

/* ---- The small run: a moment for each step of the agent ---- */

function places(run) {
  const moments = JSON.parse(run.querySelector("script").textContent);
  const [title, sub, says, bar, list] = [".title b", ".title span", ".says", ".bar", ".list"].map((name) => run.querySelector(name));
  const parts = [...run.querySelectorAll(".drawing [data-steps]")].map((part) => [part, part.dataset.steps.split(" ").map(Number)]);
  const rows = [...list.querySelectorAll(".row")].map((row) => {
    const button = make("button", "row", ...row.childNodes);
    button.type = "button";
    button.tabIndex = -1;
    button.addEventListener("click", () => control.jump(Number(row.dataset.step)));
    row.replaceWith(button);
    return button;
  });
  arrows(list, "button");

  const control = player(run, moments, (step) => {
    const moment = moments[step - 1];
    for (const [part, steps] of parts) {
      part.classList.toggle("yet", !(steps[0] <= step));
      part.classList.toggle("on", steps.includes(step));
    }
    run.classList.toggle("ended", step === moments.length);
    title.textContent = moment?.title ?? "Two ontologies";
    sub.textContent = moment ? moment.sub : "The agent has not looked at them yet.";
    if (moment?.tools) sub.append(": ", make("code", "", moment.tools));
    says.textContent = moment?.all ?? "It looks for concepts that mean the same.";
    const [kept, doubts] = moment?.pairs ?? [0, 0];
    measure(bar, [[kept, "pairs kept", ""], [doubts, kept ? "asked about, left out" : "asked about, in doubt", "open"]]);
    (moment?.counts ?? [0, 0]).forEach((count, side) => { run.querySelector(`[data-count="${side}"]`).textContent = count; });
    rows.forEach((row, place) => {
      if (place === step - 1) row.setAttribute("aria-current", "step");
      else row.removeAttribute("aria-current");
      row.classList.toggle("yet", place >= step);
      row.tabIndex = place === Math.max(step - 1, 0) ? 0 : -1;
    });
    reveal(list, rows[Math.max(step - 1, 0)], list.clientHeight * 0.4);
  });
  return control;
}

/* ---- The large run: up to three moments for each part ---- */

async function anatomy(run) {
  const answer = await fetch(run.dataset.src);
  if (!answer.ok) throw new Error(`${run.dataset.src}: ${answer.status}`);
  const data = await answer.json();
  const { things, moments, missed, places: within } = data;
  const { classes, branches } = data.right;
  const last = moments.length;
  const other = (at) => classes[at][0];
  const [title, sub, says, bar, list, hint] =
    [".title b", ".title span", ".says", ".bar", ".list", ".hint"].map((name) => run.querySelector(name));

  // The classes of each part, by what became of them.
  const parts = new Map(data.order.map((part) => [part, { all: [], names: [], same: [], open: [] }]));
  const owner = new Map(); // of each class that is in a pair at the end
  things.forEach((thing, at) => {
    const part = parts.get(thing.part);
    part.all.push(at);
    if (thing.end === "names") part.names.push(at);
    else part.open.push(at);
    if (thing.end === "same") part.same.push(at);
    if (thing.later) owner.set(thing.later[0], at);
    else if (["names", "same"].includes(thing.end) && !thing.removed) owner.set(thing.with, at);
  });
  const pair = (at) => [at, things[at].with];
  const wrong = things.flatMap((thing, at) => (thing.wrong ? [pair(at)] : []));

  // When a part is over, and when the pairs that the agent adds are all there.
  const over = {};
  moments.forEach((moment, at) => { if (moment.kind === "add" || moment.kind === "answer") over[moment.part ?? 0] = at + 1; });
  // Where the last moment of each part is, to go there.
  const jumpTo = (part) => control.jump(over[part]);

  // How many pairs each part and each branch has at each moment.
  const counts = [{ left: {}, right: {}, done: 0 }];
  for (const moment of moments) {
    const { left, right, done } = structuredClone(counts.at(-1));
    const add = ([a, b], many) => {
      left[things[a].part] = (left[things[a].part] ?? 0) + many;
      right[classes[b][1]] = (right[classes[b][1]] ?? 0) + many;
    };
    const part = parts.get(moment.part);
    if (moment.kind === "names") part.names.forEach((at) => add(pair(at), 1));
    if (moment.kind === "answer") part.same.forEach((at) => add(pair(at), 1));
    moment.old?.forEach((gone) => add(gone, -1));
    moment.new?.forEach((come) => add(come, 1));
    counts.push({ left, right, done: done + (moment.kind === "answer" ? part.all.length : 0) });
  }

  // Over each drawing lies one more, with the threads of the moment.
  const layers = ["past", "gone", "missed", "same", "maybe", "kept", "one"];
  const drawings = ["large", "small"].map((size) => {
    const holder = run.querySelector(`.${size}`);
    const svg = holder.querySelector("svg");
    const path = (name) => {
      const made = document.createElementNS("http://www.w3.org/2000/svg", "path");
      made.setAttribute("class", name);
      svg.append(made);
      return [name, made];
    };
    const drawing = {
      ...data.drawings[size], svg, holder,
      height: svg.viewBox.baseVal.height, width: svg.viewBox.baseVal.width,
      threads: [...svg.querySelectorAll(".thread")],
      bundles: [...svg.querySelectorAll(".bundle")].map((bundle) => ({
        bundle, count: bundle.querySelector(".count"), group: Number(bundle.dataset.group),
        side: bundle.parentNode.classList.contains("left") ? "left" : "right",
      })),
      layer: Object.fromEntries(layers.map(path)),
    };
    for (const { bundle, side, group } of drawing.bundles) {
      if (side === "left") bundle.addEventListener("click", () => jumpTo(group));
    }
    return drawing;
  });
  const height = (drawing, side, at) => {
    const [top, high] = drawing.bands[side][side ? classes[at][1] : things[at].part];
    return top + high * within[side][at];
  };
  function draw(layer, lines, how = "") {
    for (const drawing of drawings) {
      const half = (drawing.to - drawing.from) / 2;
      const path = drawing.layer[layer];
      path.setAttribute("d", lines.map(([a, b]) => {
        const [y, by] = [height(drawing, 0, a), height(drawing, 1, b)];
        return `M${drawing.from} ${y.toFixed(1)}c${half} 0 ${half} ${(by - y).toFixed(1)} ${half * 2} ${(by - y).toFixed(1)}`;
      }).join(""));
      path.setAttribute("class", `${layer} ${how}`);
      if (how.includes("grow")) {
        // Starts the animation again.
        path.getBoundingClientRect();
        path.classList.remove("grow");
        requestAnimationFrame(() => path.classList.add("grow"));
      }
    }
  }

  /** Shows a class in the large drawing, with its name, and those that it is compared with. */
  function mark(at, ends = [], how = "") {
    draw("one", ends.map((end) => [at, end]), how);
    const [drawing] = drawings;
    for (const tag of drawing.holder.querySelectorAll(".tag")) tag.remove();
    if (at === undefined) return;
    const tag = (side, y, name) => {
      const made = make("span", `tag ${side} ${how}${ends.length > 1 ? " many" : ""}`, name);
      made.style.top = `${(y / drawing.height) * 100}%`;
      made.style[side] = `${((side === "left" ? drawing.from : drawing.width - drawing.to) / drawing.width) * 100}%`;
      drawing.holder.append(made);
    };
    tag("left", height(drawing, 0, at), things[at].name);
    // Names that would lie on each other move apart.
    const space = 24;
    const tags = ends.map((end) => [height(drawing, 1, end), other(end)]).sort((a, b) => a[0] - b[0]);
    tags.forEach((one, place) => { if (place) one[0] = Math.max(one[0], tags[place - 1][0] + space); });
    const low = drawing.height - 8;
    for (let place = tags.length - 1; place >= 0; place--) {
      tags[place][0] = Math.min(tags[place][0], place === tags.length - 1 ? low : tags[place + 1][0] - space);
    }
    for (const [y, name] of tags) tag("right", y, name);
  }

  /* The list. A row can be opened: then it shows what there was to choose from, and the reason. */

  const outcomes = {
    names: (thing) => other(thing.with),
    same: (thing) => other(thing.with),
    narrower: (thing) => `a kind of ${other(thing.with)}`,
    broader: (thing) => `wider than ${other(thing.with)}`,
    taken: (thing) => `${other(thing.with)} has a closer one`,
    none: () => "no partner",
  };
  function reason(thing) {
    if (thing.why) return `“${thing.why}”`;
    if (thing.end === "taken") return `“${other(thing.with)}” was in a pair already.`;
    return thing.alike[0]?.[1] >= 20 ? "The model saw no candidate that is worth a closer look." : "No name is written alike enough to ask the model.";
  }
  function options(thing) {
    const kept = thing.end === "same" ? thing.with : undefined;
    const all = thing.alike.some(([at]) => at === kept) || kept === undefined ? thing.alike : [...thing.alike, [kept]];
    return make("ul", "alike", ...all.map(([at, score]) => {
      const one = make("li", at === kept ? "kept" : "", make("span", "", other(at)));
      if (score === undefined) one.append(make("small", "far", "less alike"));
      else one.append(make("i"), make("small", "", (score / 100).toFixed(2)));
      one.style.setProperty("--share", (score ?? 0) / 100);
      return one;
    }));
  }
  /** A row for a class: what it is "with", and what one sees when it is open. "show" are the ends of its threads. */
  function row(at, words, show, how, ...inside) {
    const summary = make("summary", "", make("span", "", things[at].name), words);
    summary.tabIndex = -1;
    const made = make("details", "row", summary, make("div", "inside", ...inside));
    made.name = "row";
    made.addEventListener("toggle", () => {
      if (made.open) mark(at, ...(typeof show === "function" ? show() : [show, how]));
      else if (!list.querySelector("details[open]")) mark();
    });
    summary.addEventListener("click", () => control.stop());
    return made;
  }
  const to = (words, kept, off) => make("span", kept ? "to kept" : "to", words, off ? make("em", "", "not in the reference") : undefined);
  const judged = (at) => {
    const thing = things[at];
    const same = thing.end === "same";
    const show = () => (list.classList.contains("asking") ? [thing.alike.map(([one]) => one), "maybe"]
      : [thing.with === undefined ? [] : [thing.with], same ? "kept" : "close"]);
    return row(at, to(outcomes[thing.end](thing), same, thing.wrong), show, "", make("p", "head", "Written most alike"),
      options(thing), make("p", "why", reason(thing)));
  };
  const plain = (at) => {
    const made = make("p", "row", make("span", "", things[at].name), to(other(things[at].with), true, things[at].wrong));
    made.dataset.at = at;
    return made;
  };
  const added = ([at, end, why]) => row(at, to(other(end), true), [end], "kept", make("p", "why", `“${why}”`));
  const absent = ([at, end]) => {
    const thing = things[at];
    const had = thing.end === "names" || thing.end === "same" ? `The agent has it with “${other(thing.later?.[0] ?? thing.with)}”.`
      : `What the agent has: ${outcomes[thing.end](thing)}.`;
    return row(at, to(other(end)), [end], "close", make("p", "why", had), thing.why ? make("p", "why", reason(thing)) : undefined);
  };
  const group = (words, rows) => (rows.length ? [make("h2", "", `${number(rows.length)} ${words}`), ...rows] : []);

  /** The parts, to choose one, with the pairs that each has at a moment. */
  const contents = (step) => data.order.map((part) => {
    const size = make("span", "to", `${parts.get(part).all.length} classes`);
    if (step >= over[part]) size.append(", ", make("b", "", counts[step].left[part] ?? 0), " pairs");
    const made = make("button", "row", make("span", "", data.left.parts[part - 1][0]), size);
    made.type = "button";
    made.tabIndex = -1;
    made.addEventListener("click", () => jumpTo(part));
    return made;
  });
  function rowsOf(moment, step) {
    const part = parts.get(moment?.part);
    if (moment?.kind === "names") return group("pairs of the same name", part.names.map(plain));
    if (part) {
      const one = moment.shown;
      const among = (...ends) => part.open.filter((at) => at !== one && ends.includes(things[at].end)).map(judged);
      return [
        ...(one === undefined ? [] : [make("h2", "", "One of them"), judged(one)]),
        ...group("have a partner", among("same")),
        ...group("are close to one, but not the same", among("narrower", "broader")),
        ...group("lost it to a closer class", among("taken")),
        ...group("have none", among("none")),
      ];
    }
    if (moment?.new) return group(moment.kind === "add" ? "pairs that the agent adds" : "partners that move", moment.new.map(added));
    if (moment?.kind === "check") {
      return [
        ...group("pairs that are not in the reference", wrong.map(([at]) => (things[at].end === "names"
          ? row(at, to(other(things[at].with), true), [things[at].with], "kept", make("p", "why", "They have the same name.")) : judged(at)))),
        ...group("pairs that are missing", missed.map(absent)),
      ];
    }
    return [make("h2", "", "The parts of the mouse ontology"), ...contents(step)];
  }

  arrows(list, "summary, button");
  // A pair of the same name shows its thread while one points at it.
  list.addEventListener("pointerover", (event) => {
    const at = event.target.closest("p[data-at]")?.dataset.at;
    if (at && !control.playing()) mark(Number(at), [things[at].with], "kept");
  });

  /** The numbers of a part, later those of all pairs, and at the end how they compare with the reference. */
  function shares(moment, step) {
    const part = parts.get(moment?.part);
    if (part) {
      const open = part.all.length - part.names.length;
      return [[part.names.length, "same name", "names"], ...(moment.kind === "answer"
        ? [[part.same.length, "by the model", "same"], [open - part.same.length, "no partner", "none"]] : [[open, "to judge", "open"]])];
    }
    if (moment?.kind === "check") {
      return [[moment.pairs - wrong.length, "in the reference", "same"], [wrong.length, "not in it", "wrong"], [missed.length, "missing", "open"]];
    }
    if (counts[step].done) {
      const names = things.filter((thing) => thing.end === "names").length;
      const agent = moments.slice(0, step).flatMap((one) => one.new ?? []).length;
      return [[names, "same name", "names"], [moment.pairs - names - agent, "by the model", "same"], [agent, "by the agent", "same"]];
    }
    return [];
  }

  let listed;
  const control = player(run, moments, (step) => {
    const moment = moments[step - 1];
    const kind = moment?.kind ?? "start";
    const part = parts.get(moment?.part);
    const count = counts[step];

    // The threads of the parts that are over are faint, until the end.
    // Those that the agent changes later are not among them: the old pairs until then, and the new ones after it.
    const change = moments.findIndex((one) => one.old) + 1;
    const past = kind === "check" ? [] : [
      ...moments[change - 1].old.filter(([at]) => step > over[things[at].part] && step < change),
      ...moments.slice(0, Math.max(step - 1, 0)).flatMap((one) => one.new ?? []),
    ];
    const now = {
      past,
      same: part ? part.names.map(pair) : [],
      maybe: kind === "ask" ? part.open.flatMap((at) => things[at].alike.map(([end]) => [at, end])) : [],
      kept: kind === "answer" ? part.same.map(pair) : moment?.new ?? [],
      gone: moment?.old ?? (kind === "check" ? wrong : []),
      missed: kind === "check" ? missed : [],
    };
    const fresh = { names: "same", ask: "maybe", answer: "kept", swap: "kept", add: "kept" }[kind];
    for (const [layer, lines] of Object.entries(now)) {
      draw(layer, lines, layer === fresh ? "fresh grow" : "");
    }
    const busy = Boolean(part) || ["swap", "gaps", "add"].includes(kind);
    const hit = { left: new Set(), right: new Set() };
    if (part) hit.left.add(moment.part);
    for (const [a, b] of now[fresh] ?? []) {
      hit.left.add(things[a].part);
      hit.right.add(classes[b][1]);
    }
    for (const { svg, threads, bundles } of drawings) {
      svg.classList.toggle("busy", busy);
      for (const thread of threads) {
        const from = over[thread.dataset.part];
        thread.classList.toggle("yet", kind === "check" ? false : step <= from);
      }
      for (const { bundle, side, group, count: words } of bundles) {
        bundle.classList.toggle("on", hit[side].has(group));
        if (words) words.textContent = count[side][group] || "";
      }
    }
    run.querySelector("[data-count=done]").textContent = number(count.done);
    run.querySelector("[data-count=pairs]").textContent = number(moment?.pairs ?? 0);

    title.textContent = moment?.title ?? "Two ontologies";
    sub.textContent = moment?.sub ?? "";
    says.textContent = moment?.says ?? "The agent looks for classes that mean the same. There are no pairs yet.";
    measure(bar, shares(moment, step));

    // The question and the answers of a part are the same list, with the answers hidden at first.
    const asking = kind === "ask";
    const which = part && kind !== "names" ? `part ${moment.part}` : `moment ${step}`;
    list.classList.toggle("asking", asking);
    list.dataset.kind = kind;
    if (listed !== which) {
      mark();
      list.replaceChildren(...rowsOf(moment, step));
      list.scrollTop = 0;
      const first = list.querySelector("summary, button");
      if (first) first.tabIndex = 0;
      listed = which;
    }
    const open = list.querySelector("details[open]");
    if (moment?.shown !== undefined || kind === "add") {
      const first = list.querySelector("details");
      // Opening it marks it in the drawing. If it is open already, that has to be done here.
      if (open === first) first.dispatchEvent(new Event("toggle"));
      else first.open = true;
    } else if (open) open.dispatchEvent(new Event("toggle"));
    hint.dataset.fast = "Faster now. Press Pause to read.";
    hint.textContent = { names: "Point at a pair to see its thread.", start: "Choose a part, or press Play.", cut: "Choose a part, or go on.",
      gaps: "Choose a part, or go on." }[kind] ?? "Open a row to see the reason.";
  });
  run.querySelector(".detail").hidden = false;
  return control;
}

/* ---- Both ---- */

const still = matchMedia("(prefers-reduced-motion: reduce)");
for (const [id, start] of Object.entries({ places, anatomy })) {
  const run = document.getElementById(id);
  // Not the end first and then the beginning, while the data are on their way.
  run.classList.add("waiting");
  // It starts when it is in view. A run that is hidden is not.
  new IntersectionObserver(async (entries, observer) => {
    if (!entries.some((entry) => entry.isIntersecting)) return;
    observer.disconnect();
    try {
      const control = await start(run);
      // It plays by itself once, unless the visitor wants less motion.
      control.jump(still.matches ? Infinity : 0);
      if (!still.matches) control.play();
    } catch (error) {
      console.error(error);
    } finally {
      // Without the data it stays as it is in the HTML. What has changed until now must not fade.
      run.getBoundingClientRect();
      run.classList.remove("waiting");
    }
  }, { threshold: 0.15 }).observe(run);
}

// One run at a time, the one that the address names or else the first.
const which = document.querySelector(".which");
const links = [...which.querySelectorAll("a")];
function choose() {
  const chosen = links.find((link) => link.hash === location.hash) ?? links[0];
  for (const link of links) {
    if (link === chosen) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
    for (const part of document.querySelectorAll(`[data-run="${link.hash.slice(1)}"]`)) part.hidden = link !== chosen;
  }
}
which.addEventListener("click", (event) => {
  const link = event.target.closest("a");
  if (!link || event.ctrlKey || event.metaKey || event.shiftKey) return;
  // Without the jump that the link makes by itself.
  event.preventDefault();
  if (link.hash !== location.hash) history.pushState(null, "", link.hash);
  choose();
});
addEventListener("popstate", choose);
choose();
