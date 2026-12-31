"""Draws trees as strands: one line from each leaf back to the root.

Lines that share a parent run side by side, so a branch is as thick as the
number of leaves on it. build.py hands the drawings to the templates.
"""

UNIT = 18  # the height of a row, in the units of the drawing
GAP = 2.7  # from one strand to the next, where they run side by side

# How wide the letters of the site's font are at the weight of the names in the
# replay, in parts of its size. For any other: 0.57.
WIDTHS = {
    "a": 0.53, "b": 0.59, "c": 0.49, "d": 0.58, "e": 0.53, "f": 0.4, "g": 0.55, "h": 0.58, "i": 0.27, "j": 0.27,
    "k": 0.56, "l": 0.27, "m": 0.87, "n": 0.58, "o": 0.6, "p": 0.59, "q": 0.59, "r": 0.41, "s": 0.46, "t": 0.42,
    "u": 0.57, "v": 0.53, "w": 0.82, "x": 0.56, "y": 0.54, "z": 0.51, " ": 0.19, "-": 0.43, "'": 0.22,
    "A": 0.71, "B": 0.66, "C": 0.68, "D": 0.73, "E": 0.6, "F": 0.58, "G": 0.73, "H": 0.75, "I": 0.3, "J": 0.31,
    "K": 0.69, "L": 0.58, "M": 0.96, "N": 0.75, "O": 0.81, "P": 0.64, "Q": 0.81, "R": 0.68, "S": 0.6, "T": 0.64,
    "U": 0.73, "V": 0.7, "W": 1.04, "X": 0.7, "Y": 0.67, "Z": 0.68, "/": 0.45, "…": 0.77,
}


def read_tree(text: str) -> list:
    """The leaves of an indented tree, such as "semantic-agent tree" prints, each as its path from the root.

    A step of a path is (number of the line, its first word).
    """
    path, leaves, lines = [], [], [line for line in text.splitlines() if line.strip()]
    depth = [(len(line) - len(line.lstrip())) // 2 for line in lines]
    for number, line in enumerate(lines):
        path = [*path[: depth[number]], (number, line.split()[0])]
        if number + 1 == len(lines) or depth[number + 1] <= depth[number]:
            leaves.append(path)
    return leaves


def bundle(text: str, bends: list, rows: float = 1, aim: float = 0.5, special: dict | None = None,
           trunk: float = 0.9, gap: float = GAP, unit: float = UNIT, width: float = 1000,
           apart: float = 0) -> tuple[list, float]:
    """The strands of an indented tree, and how many rows they take.

    Each strand is its "name", its "path" from the root, the "rows" it takes,
    the "y" where it ends and "d", the line. For the other words see fan().

    In a tree with many strands on several levels, "apart" says how far from
    each other the strands turn. All turns of a level then stay between its
    bends, and the outer strands turn first, so that no two of them can cross.
    """
    leaves = read_tree(text)
    sizes = [(special or {}).get(path[-1][1], (rows, aim)) for path in leaves]
    ends, top = [], 0
    for size, at in sizes:
        ends.append((top + at) * unit)
        top += size
    height = top * unit

    members = {}  # the leaves of each branch
    for leaf, path in enumerate(leaves):
        for number, _ in path:
            members.setdefault(number, []).append(leaf)

    def height_at(leaf: int, level: int) -> float:
        """How far down a strand runs after so many turns."""
        group = members[leaves[leaf][level][0]]
        if len(group) == 1 and level:
            return ends[leaf]
        middle = (ends[group[0]] + ends[group[-1]]) / 2 if level else trunk * height
        return middle + (group.index(leaf) - (len(group) - 1) / 2) * gap

    drawn, digits = [], 1 if apart else 0
    for leaf, path in enumerate(leaves):
        x, y = -2000, height_at(leaf, 0)
        line = f"M{x} {y:.1f}"  # from far outside, for wide windows
        for level, (number, _) in enumerate(path[1:]):
            to, (start, stop) = height_at(leaf, level + 1), bends[level]
            up = to < y
            if apart:
                # The strands that turn the same way, from the outermost one.
                same = [one for one in members[path[level][0]] if len(leaves[one]) > level + 1
                        and (height_at(one, level + 1) < height_at(one, level)) == up]
                turn = same.index(leaf) if up else len(same) - 1 - same.index(leaf)
                start += turn * apart
                stop -= (len(same) - 1 - turn) * apart
            elif not level:
                # Strands that turn together keep their distance in the turn.
                group = members[number]
                start += (leaf if up else len(leaves) - 1 - leaf) * gap
                stop += (group.index(leaf) if up else len(group) - 1 - group.index(leaf)) * gap
            if not x <= start < stop:
                raise ValueError(f"The strand of {path[-1][1]} would run backwards: turn {level + 1} has too little room.")
            half = (start + stop) / 2
            line += f"H{start:.{digits}f}C{half:.{digits}f} {y:.1f} {half:.{digits}f} {to:.1f} {stop:.{digits}f} {to:.1f}"
            x, y = stop, to
        drawn.append({"name": path[-1][1], "path": [step for _, step in path[:-1]], "rows": sizes[leaf][0],
                      "y": ends[leaf], "d": f"{line}H{width:g}"})
    return drawn, top


def fan(text: str, bends: list, proposed: tuple = (), **how) -> dict:
    """A tree that comes in from the left and opens towards the right.

    Each leaf takes "rows" rows, and its strand ends "aim" rows below its top;
    "special" gives other values for single leaves, as {name: (rows, aim)}.
    "bends" says where the strands turn to the next level, as pairs from 0 (the
    left edge) to 1000; "trunk" says how far down they come in, from 0 to 1.
    The strands of the leaves in "proposed" get the class "it".

    The drawing has no size of its own: the page stretches it to the width it
    has and to the height of the rows. Returns "svg", "rows" (how many there are
    in all) and "leaves", each with its "name", "rows" and the "path" above it.
    """
    leaves, rows = bundle(text, bends, **how)
    # "--n" is for the animation: one strand grows after the other.
    drawn = "".join(f'<path{' class="it"' if leaf["name"] in proposed else ""} style="--n: {number}" d="{leaf["d"]}"/>'
                    for number, leaf in enumerate(leaves))
    svg = f'<svg viewBox="0 0 1000 {rows * UNIT:g}" preserveAspectRatio="none" aria-hidden="true">{drawn}</svg>'
    return {"svg": svg, "rows": rows, "leaves": leaves}


def sheaf(count: int, gap: float = 0.13) -> str:
    """Strands that leave one point, in the middle on the left, and open to "count" rows on the right.

    Like fan(), without a size of its own. "gap" is how far they are apart where they begin, in rows.
    Each comes at a time of its own, which the page gives as "--t0", "--t1" and so on.
    """
    drawn = []
    for row in range(count):
        end = 10 * row + 5
        start = 5 * count + 10 * gap * (row - (count - 1) / 2)
        drawn.append(f'<path style="--at: var(--t{row})" d="M0 {start:g}H8C55 {start:g} 45 {end:g} 92 {end:g}H100"/>')
    return f'<svg viewBox="0 0 100 {10 * count}" preserveAspectRatio="none" aria-hidden="true">{"".join(drawn)}</svg>'


def width_of(name: str) -> float:
    """How wide a name is in the font of the site, in parts of its size."""
    return sum(WIDTHS.get(letter, 0.57) for letter in name)


def replay(run: dict, width: int, reach: int, row: float, thin: float, size: float, gap: float,
           every: int = 1, flat: bool = False) -> str:
    """The drawing that replays source/run-places.json: two ontologies from both sides, and the pairs between them.

    The strands of both end "reach" from the sides. A concept that is in a pair
    has its name there and takes a "row"; the others take a "thin" one. The left
    one is a tree. The right one is a flat list, too long to draw each strand of
    it for itself: one in "every" is drawn, and they fade before they end. The
    names of a pair stand at the same height. With "flat" there is no room for
    the branches of the tree.

    What changes during the run has the steps in which the agent looked at it
    in "data-steps"; source/static/site.js does the rest.
    """
    left, right, steps = run["left"]["concepts"], run["right"]["concepts"], run["steps"]
    partner = {}
    for pair in run["pairs"]:
        partner.setdefault(pair["right"], []).append(pair["left"])

    def looked(side: str, key: str) -> str:
        """The steps in which a concept was opened, asked about or put into a pair."""
        ends = 0 if side == "left" else 1
        kept = any(pair["kept"] and pair[side] == key for pair in run["pairs"])
        return " ".join(
            str(number) for number, step in enumerate(steps, 1)
            if key in step[side] or key in [pair[ends] for pair in step["asks"]] or (kept and step["saves"]))

    def whole(name: str) -> str:
        """The steps in which an ontology was searched or read as a whole."""
        return " ".join(str(number) for number, step in enumerate(steps, 1) if name in step["whole"])

    # The tree, with a strand for each concept: one that has others below it stands above them.
    named = {pair["left"] for pair in run["pairs"]}
    below = {}
    for key, (_, above) in left.items():
        below.setdefault(above, []).append(key)

    def spread(keys: list) -> list:
        """The same concepts, with the named ones evenly among the others."""
        many = [key for key in keys if key in named]
        few = [key for key in keys if key not in named]
        places = [(at / max(len(many), 1), 0, key) for at, key in enumerate(many)]
        return [key for *_, key in sorted(places + [((at + 0.5) / max(len(few), 1), 1, key) for at, key in enumerate(few)])]

    def lines(key: str, depth: int) -> list:
        under = below.get(key, [])
        own = ["  " * depth + key] + (["  " * (depth + 1) + key] if under else [])
        return own + [line for child in spread(under) for line in lines(child, depth + 1)]

    (root,) = (key for key, (_, above) in left.items() if above not in left)
    text = "\n".join(lines(root, 0))
    if flat:
        first, *others = text.split()
        text = "\n  ".join([first, *dict.fromkeys(others)])
    bends = [(-0.9 * reach, 0.3 * reach)] if flat else [(reach * a, reach * b) for a, b in ((0.01, 0.56), (0.57, 0.8), (0.81, 0.95))]
    tree, rows = bundle(text, bends, rows=thin / row, aim=thin / row / 2, special=dict.fromkeys(named, (1, 0.5)),
                        trunk=0.5, gap=gap, unit=row, width=reach, apart=0 if flat else gap * 0.8)
    height = rows * row
    at = {strand["name"]: strand["y"] for strand in tree}

    svg, over = [f'<g class="all" data-steps="{whole(run["left"]["name"])}">'], []
    for strand in tree:
        key = strand["name"]
        svg.append(f'<path class="one" data-steps="{looked("left", key)}" d="{strand["d"]}"/>')
        if key in named:
            over.append(f'<text class="one" data-steps="{looked("left", key)}" x="{reach + size * 0.5:g}" '
                        f'y="{strand["y"] + size * 0.34:.1f}">{left[key][0]}</text>')
    svg.append("</g>")

    # The list. A concept with a name is at the height of its partner, any other in a place of its own.
    count = run["right"]["count"]
    level = {key: at[partners[0]] for key, partners in partner.items()}
    others = [key for key in right if key not in level]
    for number, key in enumerate(others):
        level[key] = height * (number + 0.5) / len(others)

    def strand_to(y: float, stop: float) -> str:
        start = height / 2 + (y / height - 0.5) * count * gap / 8
        return f"M{width + 2000} {start:.1f}H{width - reach * 0.05:.0f}C{width - reach * 0.4:.0f} {start:.1f} " \
               f"{width - reach * 0.4:.0f} {y:.1f} {width - reach * 0.75:.0f} {y:.1f}H{width - stop:.0f}"

    rest = "".join(strand_to(height * (number + 0.5) / count, reach * 0.93) for number in range(0, count, every))
    fade = f"fade{width}"
    svg.append(f'<linearGradient id="{fade}" gradientUnits="userSpaceOnUse" x1="{width - reach * 0.95:.0f}" '
               f'x2="{width - reach * 0.45:.0f}"><stop stop-color="var(--strand)" stop-opacity="0"/>'
               f'<stop offset="1" stop-color="var(--strand)"/></linearGradient>')
    svg.append(f'<g class="all" data-steps="{whole(run["right"]["name"])}"><path class="rest" stroke="url(#{fade})" d="{rest}"/>')
    for key, y in level.items():
        svg.append(f'<path class="one" data-steps="{looked("right", key)}" d="{strand_to(y, reach)}"/>')
        if key in partner:
            over.append(f'<text class="one right" data-steps="{looked("right", key)}" x="{width - reach - size * 0.5:g}" '
                        f'y="{y + size * 0.34:.1f}">{right[key]}</text>')
    svg.append("</g>")

    for pair in run["pairs"]:
        a, b = at[pair["left"]], level[pair["right"]]
        start = reach + size + width_of(left[pair["left"]][0]) * size
        stop = width - reach - size - width_of(right[pair["right"]]) * size
        middle = (start + stop) / 2
        asked = [number for number, step in enumerate(steps, 1) if [pair["left"], pair["right"]] in step["asks"]]
        saved = [number for number, step in enumerate(steps, 1) if step["saves"]] if pair["kept"] else []
        line = f"M{start:.1f} {a:.1f}" + (f"H{stop:.1f}" if abs(a - b) < 0.1 else
                                          f"C{middle:.1f} {a:.1f} {middle:.1f} {b:.1f} {stop:.1f} {b:.1f}")
        for kind, numbers in (("asked", asked), ("kept", saved)):
            if numbers:
                over.append(f'<path class="one {kind}" data-steps="{" ".join(map(str, numbers))}" d="{line}"/>')
    return f'<svg viewBox="0 0 {width} {height:.0f}" font-size="{size}" aria-hidden="true">{"".join(svg + over)}</svg>'


def shorten(name: str, letters: int) -> str:
    """A name without its last words, if it is longer than that."""
    if len(name) <= letters:
        return name
    if len(name.removesuffix(" System")) < len(name):
        return name.removesuffix(" System")
    words = name.removesuffix(" …").split()
    while len(" ".join(words)) + 2 > letters and len(words) > 1:
        words.pop()
    return " ".join(words) + " …"


def arrange(run: dict) -> dict:
    """Where everything of source/run-anatomy.json lies, so that the lines between the two ontologies cross little.

    The parts of the left ontology are in the order in which the agent takes
    them. The branches of the right one lie where most of their partners are,
    and so do the classes in each part and in each branch. Returns "order", the
    numbers of the parts and those of the branches from top to bottom, "places",
    for each class how far down it is in its part or branch, from 0 to 1, and
    "pairs", those at the end, as (left class, right class, the part it is from
    or 0 if the agent added it later).
    """
    things, others = run["things"], run["right"]["classes"]
    pairs = [(at, thing["with"], thing["part"]) for at, thing in enumerate(things)
             if thing["end"] in ("names", "same") and "removed" not in thing]
    pairs += [(at, thing["later"][0], 0) for at, thing in enumerate(things) if "later" in thing]
    parts = list(dict.fromkeys(moment["part"] for moment in run["moments"] if "part" in moment))

    # What each class is drawn to: its partner, or else the name that is written most like its own.
    draws = {at: other for at, other, _ in pairs}
    drawn = {}
    for at, thing in enumerate(things):
        if at not in draws and thing["alike"]:
            draws[at] = thing["alike"][0][0]
    for at, other in draws.items():
        drawn.setdefault(other, []).append(at)
    partners = {other: [at] for at, other, _ in pairs}

    groups = [{part: [at for at, thing in enumerate(things) if thing["part"] == part] for part in parts},
              {branch: [at for at, (_, its) in enumerate(others) if its == branch] for branch in range(len(run["right"]["branches"]))}]
    orders = [parts, list(groups[1])]
    level = [[0.0] * len(things), [0.0] * len(others)]

    def spread(side: int) -> None:
        """Gives each class its height, in classes from the top."""
        top = 0
        for group in orders[side]:
            for place, at in enumerate(groups[side][group]):
                level[side][at] = top + place
            top += len(groups[side][group])

    spread(0)
    for turn in range(4):
        # First the branches, then the classes in them, then those of the left side, and again.
        aims = {at: sum(level[0][one] for one in near) / len(near)
                for at in range(len(others)) if (near := partners.get(at) or drawn.get(at))}
        if not turn:
            means = {}
            for branch, members in groups[1].items():
                near = [level[0][partners[at][0]] for at in members if at in partners]
                means[branch] = sum(near) / len(near) if near else len(things)
            orders[1].sort(key=means.get)
        for members in groups[1].values():
            middle = [aims[at] for at in members if at in aims]
            middle = sum(middle) / len(middle) if middle else 0
            members.sort(key=lambda at: aims.get(at, middle))
        spread(1)
        for members in groups[0].values():
            members.sort(key=lambda at: level[1][draws[at]] if at in draws else 0)
        spread(0)
    places = [{at: (place + 0.5) / len(members) for members in side.values() for place, at in enumerate(members)} for side in groups]
    return {"order": orders, "places": [[round(one[at], 3) for at in range(len(one))] for one in places], "pairs": pairs}


def weave(run: dict, lie: dict, width: int, height: int, size: float, rooms: tuple, fan: int, least: float,
          every: int, gap: float, letters: int, numbers: bool = True) -> dict:
    """The drawing for source/run-anatomy.json: two large ontologies, and a thread for each of the pairs at the end.

    "lie" is what arrange() returned. Both ontologies come in from the sides,
    with a strand for one in "every" class. Each part or branch is a bundle that
    has its name in the middle of it, like the label on a cable, and that opens
    towards the other side. "rooms" says how wide the names may be on the left
    and on the right, "fan" how long a bundle takes to open, and "least" how high
    one is at least. With "numbers" there is a place for the number of its pairs.

    Returns the "svg", and for source/static/site.js, which draws the threads of
    each moment, "from" and "to", the ends of the threads, and "bands", the top
    and the height of each part and each branch.
    """
    edges = (rooms[0] + fan, width - rooms[1] - fan)
    sizes = ({at + 1: part[2] for at, part in enumerate(run["left"]["parts"])},
             {at: branch[1] for at, branch in enumerate(run["right"]["branches"])})
    names = ({at + 1: part[0] for at, part in enumerate(run["left"]["parts"])},
             {at: branch[0] for at, branch in enumerate(run["right"]["branches"])})
    totals = ({}, {})
    for at, other, _ in lie["pairs"]:
        for side, group in enumerate((run["things"][at]["part"], run["right"]["classes"][other][1])):
            totals[side][group] = totals[side].get(group, 0) + 1

    bands, svg = ({}, {}), []
    for side, order in enumerate(lie["order"]):
        # Each band has room for its name, and shares in the rest by its size.
        between = 2.5
        one = (height - (least + between) * len(order) + between) / sum(sizes[side].values())
        top = 0
        for group in order:
            bands[side][group] = (round(top, 1), round(least + one * sizes[side][group], 1))
            top += least + one * sizes[side][group] + between

        svg.append(f'<g class="{("left", "right")[side]}">')
        for group in order:
            top, high = bands[side][group]
            name, count = shorten(names[side][group], letters), totals[side].get(group, 0)
            many = max(2, round(sizes[side][group] / every))
            # The name stands in the bundle, which goes on behind it.
            apart = min(gap, (high - 2) / many)
            behind = size * (0.4 + width_of(name) + (0.4 + 0.6 * 3) * numbers + 0.45)
            line = ""
            for strand in range(many):
                y = top + high / 2 + (strand - (many - 1) / 2) * apart
                root = height / 2 + (y - height / 2) * 0.1
                to = top + high * (strand + 0.5) / many
                a, b = rooms[side], rooms[side] + fan
                line += f"M-2000 {root:.1f}H-260C-120 {root:.1f} -120 {y:.1f} 0 {y:.1f}"
                line += f"M{behind:.0f} {y:.1f}H{a}C{(a + b) / 2:g} {y:.1f} {(a + b) / 2:g} {to:.1f} {b} {to:.1f}"
            turned = f' transform="translate({width}) scale(-1 1)"' if side else ""
            x = f"{width - size * 0.4:g}" if side else f"{size * 0.4:g}"
            words = [name.replace("&", "&amp;")]
            if numbers:
                words.append(f'<tspan class="count">{count}</tspan>')
            svg.append(f'<g class="bundle" data-group="{group}"><path{turned} d="{line}"/>'
                       f'<text x="{x}" y="{top + high / 2 + size * 0.34:.1f}">{" ".join(words[::-1] if side else words)}</text></g>')
        svg.append("</g>")

    def height_of(side: int, group: int, at: int) -> float:
        top, high = bands[side][group]
        return top + high * lie["places"][side][at]

    threads, middle = {}, (edges[1] - edges[0]) / 2
    for at, other, part in lie["pairs"]:
        a = height_of(0, run["things"][at]["part"], at)
        b = height_of(1, run["right"]["classes"][other][1], other)
        threads.setdefault(part, []).append(f"M{edges[0]} {a:.1f}c{middle:g} 0 {middle:g} {b - a:.1f} {middle * 2:g} {b - a:.1f}")
    for part, lines in threads.items():
        svg.append(f'<path class="thread" data-part="{part}" d="{"".join(lines)}"/>')
    return {"svg": f'<svg viewBox="0 0 {width} {height}" font-size="{size}" aria-hidden="true">{"".join(svg)}</svg>',
            "from": edges[0], "to": edges[1], "bands": bands}
