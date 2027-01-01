// The things that react: the buttons that copy a command, the trees, which grow
// when one gets to them, the proposal
// that a visitor accepts or rejects, and the figures, which open in the whole
// window. The matching runs that play are in runs.js.
// Their buttons are hidden in the HTML and shown here, so a page without
// JavaScript has no button that does nothing.

/** Lets a button copy a text, and say so. */
function copies(button, text) {
  if (!navigator.clipboard) return;
  button.hidden = false;
  button.addEventListener("click", async () => {
    let said = "Copied";
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      said = "Not copied";
    }
    button.firstChild.data = said; // what follows names the command, for those who only hear it
    button.dataset.said = said; // the button in the opening has no words, and shows this beside it
    setTimeout(() => { button.firstChild.data = "Copy"; delete button.dataset.said; }, 1600);
  });
}
for (const button of document.querySelectorAll("[data-copy]")) copies(button, document.getElementById(button.dataset.copy).textContent);

// The code on the other pages, and how to cite the paper, get the same button, if it is only commands, or a file. Where the
// answers of the tool stand between the commands, it shows what happened and is not there to be copied.
for (const block of document.querySelectorAll(".topic .highlight, .paper .highlight")) {
  const text = block.querySelector("code").textContent.trimEnd();
  const typed = [...block.querySelectorAll("i + b")].map((line) => line.textContent);
  if (typed.length && typed.length < text.split("\n").length) continue;
  const button = document.createElement("button");
  button.type = "button";
  button.hidden = true;
  button.innerHTML = 'Copy<span class="aside"> this code</span><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="5.5" y="5.5" width="8.7" height="8.7" rx="2"/><path d="M10.6 5.3V3.8a2 2 0 0 0-2-2H3.8a2 2 0 0 0-2 2v4.8a2 2 0 0 0 2 2h1.5"/></svg>';
  block.append(button);
  copies(button, typed.join("\n") || text);
}

// A tree further down the page waits until one gets there, and so does a diagram. Without JavaScript it grows at once.
const arrives = new IntersectionObserver((entries) => {
  for (const { target, isIntersecting } of entries) {
    if (!isIntersecting) continue;
    target.classList.remove("waiting");
    arrives.unobserve(target);
  }
}, { threshold: 0.3 });
for (const tree of document.querySelectorAll(".fan, .plot")) {
  tree.classList.add("waiting");
  arrives.observe(tree);
}

const proposal = document.getElementById("proposal");
if (proposal) {
  // What semantic-agent itself answers to each decision.
  const answers = {
    proposed: "Nothing has been changed yet.",
    accepted: "Ontology 'pizza' has changed. Your file pizza.owl is as it was.",
    rejected: "Ontology 'pizza' is unchanged.",
  };
  const buttons = document.getElementById("decide");

  buttons.addEventListener("click", (event) => {
    const state = event.target.dataset.decide;
    if (!state) return;
    proposal.dataset.state = state;
    document.getElementById("state").textContent = state;
    document.getElementById("answer").textContent = answers[state];
    for (const button of buttons.children) {
      button.hidden = (button.dataset.decide === "proposed") === (state === "proposed");
    }
    // The pressed button is gone now; keep the keyboard where it was.
    buttons.querySelector("button:not([hidden])").focus({ preventScroll: true });
  });
  buttons.hidden = false;
}

// A figure in the whole window. The button at its caption opens it, and so does
// the figure itself. It opens whole, unless it would then be no larger than on
// the page or its letters too small to read; then it is larger, to be moved about.
const viewer = document.getElementById("viewer");
if (viewer) {
  const READABLE = 2; // pixels for a point: the letters are drawn at 6 to 8 points
  const figures = [...document.querySelectorAll(".group figure")];
  const stage = viewer.querySelector(".stage");
  const image = stage.querySelector("img");
  const button = (name) => viewer.querySelector(`[data-do=${name}]`);
  let at = 0;
  let points; // the width and the height of the figure in print
  let scale;
  let from; // where the page was, and with which figure

  const whole = () => Math.min((stage.offsetWidth - 32) / points[0], (stage.offsetHeight - 32) / points[1]);

  // What is in the middle of the window, or at the place given, stays there.
  function draw(size, x = stage.clientWidth / 2, y = stage.clientHeight / 2) {
    const least = Math.min(whole(), READABLE);
    const next = Math.min(Math.max(size, least), Math.max(whole(), READABLE) * 4);
    const before = image.getBoundingClientRect();
    const box = stage.getBoundingClientRect();
    const across = (box.left + x - before.left) / before.width;
    const down = (box.top + y - before.top) / before.height;
    scale = next;
    image.style.width = `${Math.round(points[0] * scale) + 32}px`; // with its white border
    const after = image.getBoundingClientRect();
    stage.scrollLeft += after.left + across * after.width - box.left - x;
    stage.scrollTop += after.top + down * after.height - box.top - y;
    stage.classList.toggle("wider", stage.scrollWidth > stage.clientWidth || stage.scrollHeight > stage.clientHeight);
    button("smaller").disabled = scale <= least;
  }

  function show(number) {
    at = number;
    const shown = figures[at].querySelector(".picture img");
    const title = figures[at].querySelector("h3");
    points = [Number(shown.dataset.points), shown.dataset.points * shown.getAttribute("height") / shown.getAttribute("width")];
    image.src = shown.src;
    image.alt = shown.alt;
    image.width = shown.getAttribute("width");
    image.height = shown.getAttribute("height");
    const name = document.createElement("span");
    name.textContent = title.firstElementChild.textContent;
    viewer.querySelector("h2").replaceChildren(name, title.lastChild.textContent);
    button("previous").disabled = at === 0;
    button("next").disabled = at === figures.length - 1;
    const across = (stage.clientWidth - 32) / points[0];
    const larger = Math.min((shown.getBoundingClientRect().width / points[0]) * 1.3, across);
    draw(Math.max(whole(), larger, READABLE));
    stage.scrollTo(0, 0);
  }

  function open(number) {
    from = { number, top: window.scrollY };
    viewer.showModal();
    show(number);
    stage.focus({ preventScroll: true });
  }

  const actions = {
    close: () => viewer.close(),
    previous: () => { if (at > 0) show(at - 1); },
    next: () => { if (at < figures.length - 1) show(at + 1); },
    smaller: () => draw(scale / 1.3),
    larger: () => draw(scale * 1.3),
    whole: () => draw(whole()),
  };

  figures.forEach((figure, number) => {
    const enlarge = figure.querySelector(".open button");
    enlarge.hidden = false;
    enlarge.addEventListener("click", () => open(number));
    figure.querySelector(".picture").addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey) return; // a new tab, as with any link
      event.preventDefault();
      open(number);
    });
  });
  viewer.addEventListener("click", (event) => actions[event.target.dataset.do]?.());
  viewer.addEventListener("keydown", (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const sideways = stage.scrollWidth > stage.clientWidth; // then the arrows move the figure
    const action = { "+": "larger", "=": "larger", "-": "smaller", 0: "whole",
                     ArrowLeft: !sideways && "previous", ArrowRight: !sideways && "next" }[event.key];
    if (!action) return;
    event.preventDefault();
    actions[action]();
  });
  // Two fingers on a touchpad, or the wheel with Ctrl.
  stage.addEventListener("wheel", (event) => {
    if (!event.ctrlKey) return;
    event.preventDefault();
    const box = stage.getBoundingClientRect();
    draw(scale * Math.exp(-event.deltaY / 200), event.clientX - box.left, event.clientY - box.top);
  }, { passive: false });
  // A mouse takes hold of the figure. Fingers scroll it without help.
  stage.addEventListener("pointermove", (event) => {
    if (event.pointerType !== "mouse" || event.buttons !== 1) return;
    stage.setPointerCapture(event.pointerId);
    stage.scrollLeft -= event.movementX;
    stage.scrollTop -= event.movementY;
  });
  window.addEventListener("resize", () => { if (viewer.open) draw(scale); });
  // Back to where the page was, or to the figure that was looked at last.
  viewer.addEventListener("close", () => {
    if (at === from.number) window.scrollTo({ top: from.top, behavior: "instant" });
    else figures[at].scrollIntoView({ behavior: "instant" });
    figures[at].querySelector(".open button").focus({ preventScroll: true });
  });
}
