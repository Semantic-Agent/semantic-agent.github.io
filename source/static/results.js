// The table of the models and the test cases on the page Results. The line below
// it says more about the cell that one points at, touches or gets to with the
// arrow keys. Without JavaScript the table is the same, without that line. The
// diagrams have such a line too.

for (const box of document.querySelectorAll(".matrix")) {
  const line = box.querySelector(".readout");
  const hint = line.textContent;
  const say = (cell) => {
    box.querySelector(".said")?.classList.remove("said");
    cell.classList.add("said");
    line.textContent = cell.dataset.say;
  };
  line.hidden = false;
  // The other table has other numbers, so what was said about this one goes.
  box.querySelector(".choice").addEventListener("change", () => {
    box.querySelector(".said")?.classList.remove("said");
    line.textContent = hint;
  });

  for (const table of box.querySelectorAll("table")) {
    const rows = [...table.tBodies[0].rows].map((row) => [...row.querySelectorAll("[data-say]")]);
    // One stop for the Tab key; the arrow keys go from cell to cell.
    for (const cell of rows.flat()) cell.tabIndex = -1;
    rows[0][0].tabIndex = 0;

    const cellOf = (event) => event.target.closest("[data-say]");
    for (const kind of ["pointerover", "click", "focusin"]) {
      table.addEventListener(kind, (event) => cellOf(event) && say(cellOf(event)));
    }
    table.addEventListener("keydown", (event) => {
      const by = { ArrowDown: [1, 0], ArrowUp: [-1, 0], ArrowRight: [0, 1], ArrowLeft: [0, -1] }[event.key];
      const row = rows.findIndex((cells) => cells.includes(event.target));
      if (!by || row < 0) return;
      event.preventDefault();
      const next = rows[row + by[0]]?.[rows[row].indexOf(event.target) + by[1]];
      if (!next) return;
      event.target.tabIndex = -1;
      next.tabIndex = 0;
      next.focus();
    });
  }
}

// What one points at in a diagram is said below it. If it is a model, the same
// model lights up in all diagrams beside this one.
for (const plot of document.querySelectorAll(".plot")) {
  const line = plot.querySelector(".readout");
  const hint = line.textContent;
  const aims = [...plot.querySelectorAll(".aim")];
  const around = plot.closest(".plots") ?? plot;
  line.hidden = false;

  const clear = () => {
    around.classList.remove("picking");
    for (const one of around.querySelectorAll(".lit")) one.classList.remove("lit");
  };
  const say = (aim) => {
    clear();
    aim.classList.add("lit");
    line.textContent = `${aim.getAttribute("aria-label")}.`;
    if (!aim.dataset.model) return;
    around.classList.add("picking");
    for (const one of around.querySelectorAll(`[data-model="${aim.dataset.model}"]`)) one.classList.add("lit");
  };
  for (const aim of aims) aim.tabIndex = -1;
  aims[0].tabIndex = 0;
  for (const kind of ["pointerover", "click", "focusin"]) {
    plot.addEventListener(kind, (event) => {
      const aim = event.target.closest(".aim");
      if (aim) say(aim);
    });
  }
  plot.addEventListener("pointerleave", () => {
    clear();
    line.textContent = hint;
  });
  plot.addEventListener("focusout", clear);
  plot.addEventListener("keydown", (event) => {
    const by = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[event.key];
    const now = aims.indexOf(event.target);
    if (!by || now < 0) return;
    event.preventDefault();
    const next = aims[now + by];
    if (!next) return;
    aims[now].tabIndex = -1;
    next.tabIndex = 0;
    next.focus();
  });
}
