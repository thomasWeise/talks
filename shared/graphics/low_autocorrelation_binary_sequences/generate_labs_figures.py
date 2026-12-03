"""Generate an SVG illustration of three n=20 LABS candidates.

For x in {0,1}^n, s_j = 2*x_{j+1}-1 and the aperiodic autocorrelation at lag k is
    C_k = sum_{i=0}^{n-1-k} s_i*s_{i+k},   k = 1,...,n-1.
The LABS objective is f(x) = sum_{k=1}^{n-1} C_k^2 (the k=n term is zero).
Lower f means fewer repeated sub-sequences.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

N = 20
OUT_DIR = Path(__file__).resolve().parent / "svg"

EXAMPLES = [
    {
        "name": "Low-autocorrelation sequence (global optimum)",
        "file": "labs_n20_optimal.svg",
        "bits": "10011100101110100000",
        "badge": "f = 26  ·  optimal",
        "badge_color": "#238b45",
        "expected_f": 26,
        "note": "exhaustive search over all 2²⁰ strings confirms the minimum",
    },
    {
        "name": "Typical random sequence",
        "file": "labs_n20_random.svg",
        "bits": "10001011111111101100",
        "badge": "f = 170  ·  random",
        "badge_color": "#d97706",
        "expected_f": 170,
        "note": "f equals the median objective over random n=20 bit strings",
    },
    {
        "name": "Highly repetitive sequence (all ones)",
        "file": "labs_n20_allones.svg",
        "bits": "11111111111111111111",
        "badge": "f = 2470  ·  maximum",
        "badge_color": "#d73027",
        "expected_f": 2470,
        "note": "every shifted copy overlaps perfectly, giving the largest objective",
    },
]

TEXT = "#1f2933"
MUTED = "#5f6b7a"
PANEL = "#f8fafc"
GRID = "#d7e1ec"
POS = "#d73027"
NEG = "#2c7fb8"


def autocorrelations(bits: str) -> list[int]:
    s = [2 * int(ch) - 1 for ch in bits]
    return [sum(s[i] * s[i + k] for i in range(N - k)) for k in range(1, N)]


def objective(values: list[int]) -> int:
    return sum(v * v for v in values)


def svg_text(x: float, y: float, value: str, *, size: float = 14,
             weight: str = "normal", fill: str = TEXT, anchor: str = "start",
             mono: bool = False) -> str:
    family = "DejaVu Sans Mono, Consolas, monospace" if mono else "DejaVu Sans, Arial, sans-serif"
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(value)}</text>'
    )


def render_example(example: dict, y0: float) -> list[str]:
    bits = example["bits"]
    assert len(bits) == N
    corr = autocorrelations(bits)
    f = objective(corr)
    expected = example["expected_f"]
    assert f == expected, (bits, f, expected)

    max_abs = max(abs(v) for v in corr)
    scale = max(4, ((max_abs + 3) // 4) * 4)

    panel_x, panel_w, panel_h = 40.0, 1320.0, 450.0
    chart_x, chart_w = 74.0, 1240.0
    chart_top, chart_bottom = y0 + 156.0, y0 + 378.0
    zero_y = (chart_top + chart_bottom) / 2
    half = (chart_bottom - chart_top) / 2 - 10
    slot = chart_w / (N - 1)
    bar_w = slot * 0.58

    parts = [
        f'<rect x="{panel_x:.1f}" y="{y0:.1f}" width="{panel_w:.1f}" '
        f'height="{panel_h:.1f}" rx="12" fill="{PANEL}" stroke="{GRID}" stroke-width="1"/>',
        svg_text(70, y0 + 38, example["name"], size=18, weight="bold"),
        svg_text(1350, y0 + 38, example["badge"], size=17, weight="bold",
                 fill=example["badge_color"], anchor="end"),
        svg_text(70, y0 + 66, example["note"], size=12, fill=MUTED),
        svg_text(70, y0 + 94, "x:", size=13, weight="bold", fill=MUTED),
        svg_text(92, y0 + 94, bits, size=14, mono=True),
    ]

    # Bit cells.
    bx, by, cell = 70.0, y0 + 108.0, 22.0
    for i, ch in enumerate(bits):
        x = bx + i * (cell + 2)
        fill = "#e6f4ea" if ch == "1" else "#ffffff"
        stroke = "#238b45" if ch == "1" else GRID
        parts.append(
            f'<rect x="{x:.1f}" y="{by:.1f}" width="{cell}" height="{cell}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        )
        parts.append(svg_text(x + cell / 2, by + 15.5, ch, size=12,
                              weight="bold", fill=TEXT, anchor="middle", mono=True))

    # Autocorrelation chart.
    parts.extend([
        f'<line x1="{chart_x:.1f}" y1="{zero_y:.1f}" x2="{chart_x + chart_w:.1f}" '
        f'y2="{zero_y:.1f}" stroke="#9aa5b1" stroke-width="1.1"/>',
        svg_text(58, y0 + 162, f"+{scale}", size=10, fill=MUTED, anchor="end"),
        svg_text(58, zero_y + 4, "0", size=10, fill=MUTED, anchor="end"),
        svg_text(58, y0 + 374, f"-{scale}", size=10, fill=MUTED, anchor="end"),
        svg_text(70, y0 + 148, "aperiodic autocorrelation Cₖ", size=12, fill=MUTED),
    ])

    for idx, value in enumerate(corr):
        k = idx + 1
        cx = chart_x + (idx + 0.5) * slot
        x = cx - bar_w / 2
        h = abs(value) / scale * half
        color = POS if value > 0 else NEG
        if value == 0:
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{zero_y:.1f}" r="2" fill="#9aa5b1"/>'
            )
            label_y = zero_y - 7
        elif value > 0:
            parts.append(
                f'<rect x="{x:.1f}" y="{zero_y - h:.1f}" width="{bar_w:.1f}" '
                f'height="{h:.1f}" fill="{color}" fill-opacity="0.82"/>'
            )
            label_y = zero_y - h - 4
        else:
            parts.append(
                f'<rect x="{x:.1f}" y="{zero_y:.1f}" width="{bar_w:.1f}" '
                f'height="{h:.1f}" fill="{color}" fill-opacity="0.82"/>'
            )
            label_y = zero_y + h + 11
        if value != 0:
            parts.append(svg_text(cx, label_y, f"{value:+d}", size=9.5,
                                  fill=color, anchor="middle", mono=True))
        parts.append(svg_text(cx, y0 + 396, str(k), size=9.5,
                              fill=MUTED, anchor="middle"))

    return parts


def render_standalone(example: dict, output: Path) -> None:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="650" '
        'viewBox="0 0 1400 650">',
        '<rect x="0" y="0" width="1400" height="650" fill="#ffffff"/>',
        svg_text(40, 48, "Low-Autocorrelation Binary Sequences  |  n = 20",
                 size=25, weight="bold"),
        svg_text(40, 78,
                 "sⱼ = 2xⱼ₊₁ − 1    Cₖ = Σᵢ sᵢ·sᵢ₊ₖ (k = 1,...,19)    f = Σₖ Cₖ²    lower is better",
                 size=14, fill=MUTED),
        '<line x1="40" y1="96" x2="1360" y2="96" stroke="#d7e1ec" stroke-width="1"/>',
        '<circle cx="70" cy="118" r="6" fill="' + POS + '"/>',
        svg_text(84, 122, "Cₖ > 0", size=12, fill=MUTED),
        '<circle cx="170" cy="118" r="6" fill="' + NEG + '"/>',
        svg_text(184, 122, "Cₖ < 0", size=12, fill=MUTED),
        svg_text(1360, 122, "small |Cₖ| at every lag = few repeating sub-sequences",
                 size=12, fill=MUTED, anchor="end"),
    ]
    parts.extend(render_example(example, 140.0))
    parts.extend([
        '<line x1="40" y1="606" x2="1360" y2="606" stroke="#d7e1ec" stroke-width="1"/>',
        svg_text(40, 630,
                 "Bars show the aperiodic autocorrelation vector; each squared bar height contributes to f.",
                 size=12.5, fill=MUTED),
        "</svg>",
    ])
    output.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for example in EXAMPLES:
        render_standalone(example, OUT_DIR / example["file"])


if __name__ == "__main__":
    main()
