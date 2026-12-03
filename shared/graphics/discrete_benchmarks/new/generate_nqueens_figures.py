"""Generate two SVG illustrations of the N-queens pseudo-Boolean benchmark.

Each N*N board is encoded row-major as a bit string of length N*N:
bit 8*(r-1) + (c-1) is 1 iff a queen stands in row r, column c.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

N = 8
OUT_DIR = Path(__file__).resolve().parent / "svg"

# A valid 8-queens solution, rows 1..8, columns 1..8.
VALID_POSITIONS = [(1, 1), (2, 5), (3, 8), (4, 6),
                   (5, 3), (6, 7), (7, 2), (8, 4)]

# Nine queens: one surplus queen and two independent attacking groups.
CONFLICT_POSITIONS = [(1, 8), (2, 6), (3, 2), (4, 5), (5, 7),
                      (5, 8), (6, 4), (7, 4), (8, 2)]

TEXT = "#1f2933"
MUTED = "#5f6b7a"
BOARD_LIGHT = "#eef2f7"
BOARD_DARK = "#ccd9e6"
PANEL = "#f8fafc"
GRID = "#d7e1ec"
NEUTRAL = "#2b4c7e"
GROUP_COLORS = ["#d73027", "#2c7fb8", "#7b3294", "#238b45"]


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#" + "".join(f"{max(0, min(255, int(v))):02x}" for v in rgb)


def darken(color: str, factor: float = 0.72) -> str:
    return rgb_to_hex(tuple(v * factor for v in hex_to_rgb(color)))


def tint(color: str, white_fraction: float = 0.84) -> str:
    rgb = hex_to_rgb(color)
    return rgb_to_hex(tuple(v * (1 - white_fraction) + 255 * white_fraction for v in rgb))


def attacks(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] == b[0] or a[1] == b[1] or abs(a[0] - b[0]) == abs(a[1] - b[1])


def conflict_data(positions: list[tuple[int, int]]):
    """Return (components, edges); components are queen-index groups."""
    adj = {i: set() for i in range(len(positions))}
    edges = []
    for i, a in enumerate(positions):
        for j, b in enumerate(positions):
            if i < j and attacks(a, b):
                adj[i].add(j)
                adj[j].add(i)
                edges.append((i, j))

    seen: set[int] = set()
    components = []
    for i in sorted(adj):
        if i in seen:
            continue
        stack = [i]
        seen.add(i)
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in sorted(adj[u]):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        components.append(sorted(comp))

    components.sort(key=lambda comp: (-len(comp), comp[0]))
    return components, edges


def queen_color_map(components: list[list[int]]) -> tuple[dict[int, str], list[tuple[str, int]]]:
    colors: dict[int, str] = {}
    legend: list[tuple[str, int]] = []
    next_color = 0
    for comp in components:
        if len(comp) == 1:
            color = NEUTRAL
        else:
            color = GROUP_COLORS[next_color % len(GROUP_COLORS)]
            next_color += 1
            legend.append((color, len(comp)))
        for idx in comp:
            colors[idx] = color
    if not legend:
        legend.append((NEUTRAL, 0))
    return colors, legend


def svg_text(x: float, y: float, value: str, *, size: float = 15,
             weight: str = "normal", fill: str = TEXT, anchor: str = "start",
             mono: bool = False) -> str:
    family = "DejaVu Sans Mono, Consolas, monospace" if mono else "DejaVu Sans, Arial, sans-serif"
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(value)}</text>'
    )


def queen_shape(cx: float, cy: float, color: str, scale: float = 1.0) -> str:
    stroke = darken(color, 0.58)
    return f'''<g transform="translate({cx:.1f} {cy:.1f}) scale({scale:.3f})">
  <path d="M -15,-8 L -8,4 L 8,4 L 15,-8 L 7,-2 L 0,-10 L -7,-2 Z"
        fill="{color}" stroke="{stroke}" stroke-width="1.1" stroke-linejoin="round"/>
  <circle cx="-15" cy="-9" r="3.1" fill="{color}" stroke="{stroke}" stroke-width="0.8"/>
  <circle cx="-7.5" cy="-12" r="3.1" fill="{color}" stroke="{stroke}" stroke-width="0.8"/>
  <circle cx="0" cy="-14" r="3.1" fill="{color}" stroke="{stroke}" stroke-width="0.8"/>
  <circle cx="7.5" cy="-12" r="3.1" fill="{color}" stroke="{stroke}" stroke-width="0.8"/>
  <circle cx="15" cy="-9" r="3.1" fill="{color}" stroke="{stroke}" stroke-width="0.8"/>
  <rect x="-4" y="3.5" width="8" height="11" rx="1.6" fill="{color}" stroke="{stroke}" stroke-width="0.9"/>
  <rect x="-13" y="13.5" width="26" height="5.5" rx="2" fill="{color}" stroke="{stroke}" stroke-width="0.9"/>
</g>'''


def render_svg(positions: list[tuple[int, int]], *, title: str,
               subtitle: str, output: Path) -> None:
    components, edges = conflict_data(positions)
    queen_colors, legend = queen_color_map(components)
    edge_count = len(edges)
    surplus = len(positions) - N

    bits = [[0] * N for _ in range(N)]
    cell_color: dict[tuple[int, int], str] = {}
    for idx, (r, c) in enumerate(positions):
        bits[r - 1][c - 1] = 1
        cell_color[(r, c)] = queen_colors[idx]

    board_x, board_y, square = 60.0, 126.0, 56.0
    grid_x, grid_y, cell = 624.0, 190.0, 36.0

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="860" '
        'viewBox="0 0 1200 860">',
        '<rect x="0" y="0" width="1200" height="860" fill="#ffffff"/>',
        svg_text(60, 52, title, size=25, weight="bold"),
        svg_text(60, 82, subtitle, size=16, fill=MUTED),
        '<line x1="60" y1="100" x2="1140" y2="100" stroke="#d7e1ec" stroke-width="1"/>',
        svg_text(60, 118, "Chessboard", size=14, weight="bold", fill=MUTED),
    ]

    # Board squares.
    for r in range(1, N + 1):
        for c in range(1, N + 1):
            x = board_x + (c - 1) * square
            y = board_y + (r - 1) * square
            fill = BOARD_LIGHT if (r + c) % 2 == 0 else BOARD_DARK
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{square}" height="{square}" '
                f'fill="{fill}" stroke="#b8c7d7" stroke-width="0.8"/>'
            )

    # Coordinates.
    for r in range(1, N + 1):
        y = board_y + (r - 0.5) * square
        parts.append(svg_text(board_x - 16, y + 5, str(r), size=12,
                              fill=MUTED, anchor="middle"))
    for c in range(1, N + 1):
        x = board_x + (c - 0.5) * square
        parts.append(svg_text(x, board_y + N * square + 23, str(c), size=12,
                              fill=MUTED, anchor="middle"))

    # Attacking pairs, drawn beneath the queens.
    for i, j in edges:
        color = queen_colors[i]
        if color == NEUTRAL:
            continue
        r1, c1 = positions[i]
        r2, c2 = positions[j]
        x1 = board_x + (c1 - 0.5) * square
        y1 = board_y + (r1 - 0.5) * square
        x2 = board_x + (c2 - 0.5) * square
        y2 = board_y + (r2 - 0.5) * square
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-width="2.1" stroke-opacity="0.38" '
            f'stroke-dasharray="5 5"/>'
        )

    # Queens.
    for idx, (r, c) in enumerate(positions):
        x = board_x + (c - 0.5) * square
        y = board_y + (r - 0.5) * square
        parts.append(queen_shape(x, y + 1, queen_colors[idx], 0.92))

    parts.extend([
        svg_text(60, 636, f"queens placed: {len(positions)} / {N}", size=14, fill=MUTED),
        svg_text(60, 660, f"attacking pairs: {edge_count}", size=14, fill=MUTED),
        svg_text(60, 684,
                 "count error: " + ("none" if surplus == 0 else f"{surplus:+d} queen"),
                 size=14, fill=MUTED),
    ])

    # Mapping panel.
    parts.extend([
        f'<rect x="580" y="112" width="360" height="640" rx="10" fill="{PANEL}" '
        f'stroke="{GRID}" stroke-width="1"/>',
        svg_text(600, 142, "Bit-string mapping (row-major, n = 64)",
                 size=15, weight="bold"),
        svg_text(600, 166, "1 = queen, 0 = empty", size=12.5, fill=MUTED),
    ])

    for c in range(1, N + 1):
        x = grid_x + (c - 0.5) * cell
        parts.append(svg_text(x, grid_y - 10, f"c{c}", size=10.5,
                              fill=MUTED, anchor="middle"))
    for r in range(1, N + 1):
        y = grid_y + (r - 0.5) * cell
        parts.append(svg_text(grid_x - 14, y + 4, f"r{r}", size=10.5,
                              fill=MUTED, anchor="end"))

    for r in range(1, N + 1):
        for c in range(1, N + 1):
            value = bits[r - 1][c - 1]
            x = grid_x + (c - 1) * cell
            y = grid_y + (r - 1) * cell
            if value:
                color = cell_color[(r, c)]
                fill = tint(color, 0.84)
                stroke = color
                digit_fill = darken(color, 0.66)
            else:
                fill = "#ffffff"
                stroke = GRID
                digit_fill = "#9aa5b1"
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{1.4 if value else 0.7}"/>'
            )
            parts.append(svg_text(x + cell / 2, y + cell / 2 + 5.5, str(value),
                                  size=15, weight="bold" if value else "normal",
                                  fill=digit_fill, anchor="middle", mono=True))

    parts.extend([
        svg_text(600, 518, "Row-major bit string x (wrapped)", size=14, weight="bold"),
        svg_text(600, 540, "index = 8*(r-1) + (c-1)", size=12, fill=MUTED),
    ])

    # One consecutive 64-bit string; line breaks are only visual wrapping.
    wrap_chars = 32
    bit_spans = []
    for idx in range(N * N):
        r = idx // N + 1
        c = idx % N + 1
        value = bits[r - 1][c - 1]
        color = cell_color[(r, c)] if value else "#9aa5b1"
        wrap = ' x="600" dy="25"' if idx and idx % wrap_chars == 0 else ""
        weight = ' font-weight="bold"' if value else ""
        bit_spans.append(f'<tspan{wrap}{weight} fill="{color}">{value}</tspan>')
    parts.append(
        '<text x="600" y="574" font-family="DejaVu Sans Mono, Consolas, monospace" '
        'font-size="16" xml:space="preserve">' + "".join(bit_spans) + "</text>"
    )

    # Legend panel.
    parts.extend([
        f'<rect x="960" y="112" width="180" height="330" rx="10" fill="{PANEL}" '
        f'stroke="{GRID}" stroke-width="1"/>',
        svg_text(978, 142, "Conflict colors", size=14, weight="bold"),
    ])
    if edge_count == 0:
        parts.append(queen_shape(991, 182, NEUTRAL, 0.55))
        parts.append(svg_text(1020, 187, "no attacks", size=13, fill=MUTED))
    else:
        for idx, (color, size) in enumerate(legend):
            y = 182 + idx * 62
            parts.append(queen_shape(991, y, color, 0.55))
            label = f"group of {size} queens"
            parts.append(svg_text(1020, y + 5, label, size=12.5, fill=MUTED))
        has_singleton = any(len(comp) == 1 for comp in components)
        if has_singleton:
            y = 182 + len(legend) * 62
            parts.append(queen_shape(991, y, NEUTRAL, 0.55))
            parts.append(svg_text(1020, y + 5, "no conflicts", size=12.5, fill=MUTED))
    parts.append(svg_text(978, 414, "same color =", size=12, fill=MUTED))
    parts.append(svg_text(978, 432, "conflict group", size=12, fill=MUTED))

    parts.extend([
        '<line x1="60" y1="790" x2="1140" y2="790" stroke="#d7e1ec" stroke-width="1"/>',
        svg_text(60, 818,
                 "Rows r1..r8 and columns c1..c8 are mapped top-to-bottom and left-to-right.",
                 size=12.5, fill=MUTED),
    ])
    parts.append("</svg>")

    output.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    render_svg(
        VALID_POSITIONS,
        title="N-queens benchmark  |  N = 8  |  valid placement",
        subtitle="8 queens, 0 attacking pairs, exactly N queens",
        output=OUT_DIR / "nqueens_valid.svg",
    )
    render_svg(
        CONFLICT_POSITIONS,
        title="N-queens benchmark  |  N = 8  |  surplus queens with conflicts",
        subtitle="9 queens, 6 attacking pairs, one surplus queen",
        output=OUT_DIR / "nqueens_surplus_conflicts.svg",
    )

    print(f"Wrote 2 N-queens SVGs in {OUT_DIR}")


if __name__ == "__main__":
    main()
