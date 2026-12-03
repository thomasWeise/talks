"""Generate a splash-slide overview of six combinatorial-optimization applications."""

from __future__ import annotations

from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "svg"
OUTPUT = OUT_DIR / "application_areas_overview.svg"

TEXT = "#08111f"
MUTED = "#334155"
CARD = "#ffffff"
BORDER = "#64748b"
PANEL = "#f8fafc"

COLORS = [
    "#0b57c7",  # MAX-SAT
    "#c1121f",  # LABS
    "#ea580c",  # TSP
    "#6a00cc",  # QAP
    "#00876c",  # Job Shop
    "#c0005f",  # 2D Bin Packing
]


def hex_to_rgb(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def mix(c1: str, c2: str, t: float) -> str:
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    return "#" + "".join(f"{round(x * (1 - t) + y * t):02x}" for x, y in zip(a, b))


def txt(x: float, y: float, value: str, *, size: float = 14,
        weight: str = "normal", fill: str = TEXT, anchor: str = "start",
        mono: bool = False) -> str:
    family = ("DejaVu Sans Mono, Consolas, monospace" if mono
              else "DejaVu Sans, Arial, sans-serif")
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{value}</text>'
    )


def card_shell(x: float, y: float, w: float, h: float, color: str,
               index: int, title: str, subtitle: str, tag: str) -> list[str]:
    return [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="18" '
        f'fill="{CARD}" stroke="{BORDER}" stroke-width="1.8"/>',
        f'<rect x="{x:.1f}" y="{y:.1f}" width="10" height="{h:.1f}" rx="5" fill="{color}"/>',
        txt(x + 28, y + 42, title, size=18.5, weight="bold", fill=color),
        txt(x + 28, y + 64, subtitle, size=12, fill=MUTED),
        f'<circle cx="{x + w - 32:.1f}" cy="{y + 34:.1f}" r="19" fill="{color}"/>',
        txt(x + w - 32, y + 40, str(index), size=17, weight="bold",
            fill="#ffffff", anchor="middle"),
        f'<rect x="{x + 20:.1f}" y="{y + 82:.1f}" width="{w - 40:.1f}" height="136" '
        f'rx="10" fill="{PANEL}" stroke="#cbd5e1" stroke-width="1.2"/>',
        f'<rect x="{x + 20:.1f}" y="{y + 231:.1f}" width="{max(74, 8 * len(tag) + 20)}" height="24" '
        f'rx="12" fill="{mix("#ffffff", color, 0.16)}" stroke="{color}" stroke-width="1.2"/>',
        txt(x + 20 + max(74, 8 * len(tag) + 20) / 2, y + 248, tag,
            size=10.5, weight="bold", fill=color, anchor="middle"),
    ]


def render_maxsat(px: float, py: float, color: str) -> list[str]:
    clauses = ["x1 ∨ ¬x2", "x2 ∨ x3", "¬x1 ∨ x3"]
    satisfied = [True, True, False]
    parts = []
    for i, (clause, ok) in enumerate(zip(clauses, satisfied)):
        cx = px + 18 + i * 135
        parts.append(
            f'<rect x="{cx:.1f}" y="{py + 18:.1f}" width="118" height="50" rx="10" '
            f'fill="#ffffff" stroke="{color}" stroke-width="2"/>'
        )
        parts.append(txt(cx + 55, py + 49, clause, size=13.5, anchor="middle"))
        badge = "#00876c" if ok else "#c1121f"
        parts.append(f'<circle cx="{cx + 101:.1f}" cy="{py + 32:.1f}" r="11" fill="{badge}"/>')
        parts.append(txt(cx + 101, py + 37, "✓" if ok else "✕",
                         size=13, weight="bold", fill="#ffffff", anchor="middle"))
    parts.append(txt(px + 20, py + 104, "assignment:  x1=1   x2=1   x3=0",
                     size=12.5, mono=True, fill=MUTED))
    parts.append(txt(px + 400, py + 104, "2 / 3", size=14, weight="bold",
                     fill=color, anchor="end"))
    return parts


def render_labs(px: float, py: float, color: str) -> list[str]:
    bits = "10011100101110100000"
    values = [1, -1, 2, -1, 0, 1, -2, 1, 0, -1, 20,
              -1, 0, 1, -2, 1, 0, -1, 2, -1, 1]
    parts = [
        txt(px + 210, py + 22, bits, size=12.5, mono=True,
            fill=color, weight="bold", anchor="middle"),
        f'<line x1="{px + 30:.1f}" y1="{py + 100:.1f}" x2="{px + 390:.1f}" '
        f'y2="{py + 100:.1f}" stroke="#94a3b8" stroke-width="1.4"/>',
    ]
    bar_w, step, start_x = 12, 17, px + 34
    for i, v in enumerate(values):
        bx = start_x + i * step
        h = abs(v) * 3
        if v > 0:
            parts.append(
                f'<rect x="{bx:.1f}" y="{py + 100 - h:.1f}" width="{bar_w}" height="{h:.1f}" '
                f'rx="2" fill="{color if i == 10 else mix(color, "#ffffff", 0.35)}"/>'
            )
        elif v < 0:
            parts.append(
                f'<rect x="{bx:.1f}" y="{py + 100:.1f}" width="{bar_w}" height="{h:.1f}" '
                f'rx="2" fill="#0055cc" opacity="0.85"/>'
            )
        else:
            parts.append(
                f'<line x1="{bx + 6:.1f}" y1="{py + 99:.1f}" x2="{bx + 6:.1f}" '
                f'y2="{py + 102:.1f}" stroke="#94a3b8" stroke-width="2"/>'
            )
    parts.append(txt(px + 210, py + 126, "autocorrelation C(k)",
                     size=11, fill=MUTED, anchor="middle"))
    return parts


def render_tsp(px: float, py: float, color: str) -> list[str]:
    nodes = [(38, 38), (108, 22), (185, 50), (262, 26), (345, 40),
             (386, 98), (285, 116), (175, 104), (70, 112)]
    tour = [0, 2, 4, 5, 6, 7, 8, 1, 3, 0]
    parts = []
    alt = " ".join(f"{px + x:.1f},{py + y:.1f}" for x, y in nodes)
    parts.append(
        f'<polygon points="{alt}" fill="none" stroke="#94a3b8" stroke-width="1.4" '
        f'stroke-dasharray="4 6" opacity="0.8"/>'
    )
    path = " ".join(f"{px + nodes[i][0]:.1f},{py + nodes[i][1]:.1f}" for i in tour)
    parts.append(
        f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="3.2" '
        f'stroke-linejoin="round"/>'
    )
    for i, (nx, ny) in enumerate(nodes):
        parts.append(
            f'<circle cx="{px + nx:.1f}" cy="{py + ny:.1f}" r="7.5" fill="#ffffff" '
            f'stroke="{color}" stroke-width="2.6"/>'
        )
        if i in (0, 5):
            parts.append(
                f'<circle cx="{px + nx:.1f}" cy="{py + ny:.1f}" r="2.6" fill="{color}"/>'
            )
    parts.append(txt(px + 400, py + 132, "tour length ↓",
                     size=11.5, weight="bold", fill=color, anchor="end"))
    return parts


def render_qap(px: float, py: float, color: str) -> list[str]:
    cell, gap = 18, 4
    left_x, right_x, grid_y = px + 50, px + 260, py + 20
    flow = [[0.9, 0.2, 0.7, 0.1],
            [0.2, 0.8, 0.3, 0.6],
            [0.7, 0.4, 0.9, 0.2],
            [0.1, 0.6, 0.3, 0.8]]
    dist = [[0.1, 0.4, 0.8, 0.6],
            [0.4, 0.1, 0.5, 0.9],
            [0.8, 0.5, 0.2, 0.3],
            [0.6, 0.9, 0.3, 0.1]]
    parts = []
    for base, matrix in ((left_x, flow), (right_x, dist)):
        for r in range(4):
            for c in range(4):
                v = matrix[r][c]
                parts.append(
                    f'<rect x="{base + c * (cell + gap):.1f}" y="{grid_y + r * (cell + gap):.1f}" '
                    f'width="{cell}" height="{cell}" rx="3" fill="{mix("#ffffff", color, v * 0.82):s}" '
                    f'stroke="{mix("#ffffff", color, 0.65)}" stroke-width="1"/>'
                )
    links = [(0, 0, 3, 2), (2, 1, 0, 3), (3, 3, 1, 0)]
    for lr, lc, rr, rc in links:
        x1 = left_x + lc * (cell + gap) + cell / 2
        y1 = grid_y + lr * (cell + gap) + cell / 2
        x2 = right_x + rc * (cell + gap) + cell / 2
        y2 = grid_y + rr * (cell + gap) + cell / 2
        parts.append(
            f'<path d="M {x1:.1f} {y1:.1f} C {x1 + 55:.1f} {y1 - 18:.1f}, '
            f'{x2 - 55:.1f} {y2 + 18:.1f}, {x2:.1f} {y2:.1f}" fill="none" '
            f'stroke="{color}" stroke-width="2.6" opacity="0.7"/>'
        )
    parts.append(txt(left_x + 42, py + 126, "flow", size=11.5,
                     weight="bold", fill=color, anchor="middle"))
    parts.append(txt(right_x + 42, py + 126, "distance", size=11.5,
                     weight="bold", fill=color, anchor="middle"))
    return parts


def render_jobshop(px: float, py: float, color: str) -> list[str]:
    job_colors = ["#00876c", "#0055cc", "#ea580c", "#6a00cc"]
    jobs = [
        [(45, 70, 0), (125, 90, 1), (225, 65, 3)],
        [(30, 80, 2), (120, 60, 0), (190, 100, 1)],
        [(60, 60, 1), (130, 95, 3), (235, 70, 2)],
        [(20, 75, 3), (105, 85, 2), (200, 75, 0)],
    ]
    parts = []
    for r, blocks in enumerate(jobs):
        ry = py + 18 + r * 26
        parts.append(txt(px + 8, ry + 15, f"M{r + 1}", size=10.5,
                         weight="bold", fill=MUTED))
        parts.append(
            f'<line x1="{px + 42:.1f}" y1="{ry + 17:.1f}" x2="{px + 400:.1f}" '
            f'y2="{ry + 17:.1f}" stroke="#cbd5e1" stroke-width="1.2"/>'
        )
        for bx, bw, job in blocks:
            jc = job_colors[job]
            parts.append(
                f'<rect x="{px + bx:.1f}" y="{ry:.1f}" width="{bw}" height="19" rx="5" '
                f'fill="{jc}" stroke="{mix("#ffffff", jc, 0.25)}" stroke-width="1"/>'
            )
            parts.append(txt(px + bx + bw / 2, ry + 14, "ABCD"[job],
                             size=10.5, weight="bold", fill="#ffffff", anchor="middle"))
    parts.append(
        f'<rect x="{px + 190:.1f}" y="{py + 44:.1f}" width="100" height="19" rx="5" '
        f'fill="none" stroke="#c1121f" stroke-width="2.4" stroke-dasharray="4 3"/>'
    )
    parts.append(txt(px + 400, py + 132, "no overlaps →", size=11.5,
                     weight="bold", fill=color, anchor="end"))
    return parts


def render_binpacking(px: float, py: float, color: str) -> list[str]:
    parts = [
        f'<rect x="{px + 22:.1f}" y="{py + 18:.1f}" width="250" height="100" rx="8" '
        f'fill="#ffffff" stroke="{color}" stroke-width="3"/>',
        txt(px + 24, py + 14, "bin", size=10.5, weight="bold", fill=color),
    ]
    pieces = [
        (32, 28, 78, 38, "#c0005f"),
        (116, 28, 52, 60, "#0b57c7"),
        (174, 28, 84, 38, "#ea580c"),
        (32, 72, 70, 38, "#6a00cc"),
        (108, 94, 110, 18, "#00876c"),
        (174, 72, 84, 18, "#c1121f"),
    ]
    for bx, by, bw, bh, pc in pieces:
        parts.append(
            f'<rect x="{px + bx:.1f}" y="{py + by:.1f}" width="{bw}" height="{bh}" rx="4" '
            f'fill="{mix("#ffffff", pc, 0.68)}" stroke="{pc}" stroke-width="2"/>'
        )
    parts.append(
        f'<rect x="{px + 307:.1f}" y="{py + 38:.1f}" width="76" height="46" rx="4" '
        f'fill="#ffffff" stroke="{color}" stroke-width="2.6" stroke-dasharray="6 4"/>'
    )
    parts.append(
        f'<path d="M {px + 306:.1f} {py + 61:.1f} Q {px + 285:.1f} {py + 88:.1f} '
        f'{px + 260:.1f} {py + 92:.1f}" fill="none" stroke="{color}" stroke-width="2.6" '
        f'stroke-dasharray="5 4" marker-end="url(#arrowBin)"/>'
    )
    parts.append(txt(px + 345, py + 111, "place", size=11.5,
                     weight="bold", fill=color, anchor="middle"))
    return parts


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" '
        'viewBox="0 0 1600 900">',
        '<defs>',
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#ffffff"/>'
        '<stop offset="1" stop-color="#eaf0f8"/></linearGradient>',
        '<pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse">'
        '<circle cx="2" cy="2" r="1.2" fill="#94a3b8" opacity="0.35"/></pattern>',
    ]
    for i, color in enumerate(COLORS):
        parts.append(
            f'<marker id="arrow{i}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/></marker>'
        )
    parts.append(
        '<marker id="arrowBin" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{COLORS[5]}"/></marker>'
    )
    parts.extend([
        '</defs>',
        '<rect width="1600" height="900" fill="url(#bg)"/>',
        '<rect width="1600" height="900" fill="url(#dots)"/>',
        txt(70, 54, "Six worlds of hard search", size=34, weight="bold"),
        txt(70, 88, "One optimization language · six very different structures",
            size=16, fill=MUTED),
    ])
    for i, color in enumerate(COLORS):
        parts.append(
            f'<rect x="{70 + i * 244:.1f}" y="116" width="240" height="6" rx="3" '
            f'fill="{color}"/>'
        )

    # Relationship arrows from every application to the common core.
    arrow_specs = [
        ("M 300 410 Q 430 455 650 455", COLORS[0], 0),
        ("M 800 410 L 800 455", COLORS[1], 1),
        ("M 1300 410 Q 1170 455 950 455", COLORS[2], 2),
        ("M 300 550 Q 430 505 650 535", COLORS[3], 3),
        ("M 800 550 L 800 535", COLORS[4], 4),
        ("M 1300 550 Q 1170 505 950 535", COLORS[5], 5),
    ]
    for d, color, idx in arrow_specs:
        parts.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3" '
            f'opacity="0.85" marker-end="url(#arrow{idx})"/>'
        )

    cards = [
        (70, 150, "Maximum Satisfiability",
         "choose truth values that satisfy most clauses", "LOGIC", render_maxsat),
        (570, 150, "LABS",
         "find sequences with near-zero autocorrelation", "SIGNALS", render_labs),
        (1070, 150, "Traveling Salesperson Problem",
         "visit every city once, as cheaply as possible", "ROUTES", render_tsp),
        (70, 555, "Quadratic Assignment Problem",
         "match facilities to locations using flows and distances", "LAYOUTS", render_qap),
        (570, 555, "Job Shop Scheduling",
         "order operations on machines without conflicts", "SCHEDULES", render_jobshop),
        (1070, 555, "2D Bin Packing",
         "pack rectangles tightly into the fewest bins", "GEOMETRY", render_binpacking),
    ]
    for idx, (x, y, title, subtitle, tag, renderer) in enumerate(cards):
        parts.extend(card_shell(x, y, 460, 255, COLORS[idx], idx + 1,
                                title, subtitle, tag))
        parts.extend(renderer(x + 20, y + 82, COLORS[idx]))

    parts.extend([
        f'<rect x="540" y="455" width="520" height="80" rx="40" fill="#0f172a" '
        f'stroke="#0f172a" stroke-width="2"/>',
        txt(800, 488, "COMBINATORIAL OPTIMIZATION", size=20, weight="bold",
            fill="#ffffff", anchor="middle"),
        txt(800, 513, "constraints · objectives · structure", size=12.5,
            fill="#cbd5e1", anchor="middle"),
        txt(1530, 866, "splash overview", size=11.5, fill=MUTED, anchor="end"),
        '</svg>',
    ])

    OUTPUT.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
