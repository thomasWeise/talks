"""Generate an SVG showing why LABS are useful for lunar echo ranging."""

from __future__ import annotations

from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "svg"
LABS_BITS = "10011100101110100000"
N = len(LABS_BITS)


def labs_corr() -> list[int]:
    s = [2 * int(ch) - 1 for ch in LABS_BITS]
    return [sum(s[i] * s[i + k] for i in range(N - k)) for k in range(1, N)]


def correlation_bars(cx: float, baseline: float, half_height: float,
                     values: dict[int, int], color: str, peak_label: bool) -> list[str]:
    lags = list(range(-10, 11))
    slot = 360 / len(lags)
    bar_w = slot * 0.56
    scale = N
    parts = []
    for lag in lags:
        value = values.get(lag, 0)
        x = cx + lag * slot - bar_w / 2
        h = abs(value) / scale * half_height
        if value == 0:
            parts.append(f'<rect x="{x:.1f}" y="{baseline - 1:.1f}" width="{bar_w:.1f}" height="2" fill="#64748b"/>')
        elif value > 0:
            parts.append(
                f'<rect x="{x:.1f}" y="{baseline - h:.1f}" width="{bar_w:.1f}" '
                f'height="{h:.1f}" fill="{color}" fill-opacity="0.92"/>'
            )
        else:
            parts.append(
                f'<rect x="{x:.1f}" y="{baseline:.1f}" width="{bar_w:.1f}" '
                f'height="{h:.1f}" fill="{color}" fill-opacity="0.55"/>'
            )
    parts.append(f'<line x1="{cx - 180:.1f}" y1="{baseline:.1f}" x2="{cx + 180:.1f}" y2="{baseline:.1f}" stroke="#64748b" stroke-width="1"/>')
    parts.append(
        f'<text x="{cx:.1f}" y="{baseline - half_height - 10:.1f}" text-anchor="middle" '
        f'font-family="DejaVu Sans, Arial, sans-serif" font-size="11" fill="{color}">C(0) = {N}</text>'
    )
    if peak_label:
        parts.append(
            f'<text x="{cx:.1f}" y="{baseline + 16:.1f}" text-anchor="middle" '
            f'font-family="DejaVu Sans, Arial, sans-serif" font-size="10" fill="#94a3b8">true delay</text>'
        )
    return parts


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUT_DIR / "labs_application_moon_echo.svg"

    corr = labs_corr()
    labs_values = {0: N}
    rep_values = {0: N}
    for lag in range(1, 11):
        value = corr[lag - 1]
        labs_values[lag] = value
        labs_values[-lag] = value
        rep_value = N - lag
        rep_values[lag] = rep_value
        rep_values[-lag] = rep_value

    stars = [
        (90, 120, 1.2), (160, 70, 0.8), (320, 110, 1.0), (520, 90, 0.7),
        (640, 150, 1.1), (700, 60, 0.8), (80, 380, 0.9), (660, 360, 1.0),
        (120, 500, 0.7), (690, 520, 0.9), (40, 230, 0.8), (610, 250, 0.7),
        (500, 180, 0.9), (280, 60, 0.7), (720, 430, 0.8), (20, 610, 0.9),
    ]

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760">',
        '<defs>',
        '<linearGradient id="space" x1="0" y1="0" x2="0" y2="1">',
        '<stop offset="0" stop-color="#07111f"/><stop offset="1" stop-color="#122238"/>',
        '</linearGradient>',
        '<radialGradient id="moonGrad" cx="35%" cy="22%" r="78%">',
        '<stop offset="0" stop-color="#e2e8f0"/><stop offset="0.55" stop-color="#9aa5b1"/>',
        '<stop offset="1" stop-color="#475569"/>',
        '</radialGradient>',
        '<linearGradient id="panelGrad" x1="0" y1="0" x2="1" y2="1">',
        '<stop offset="0" stop-color="#1e3a5f"/><stop offset="1" stop-color="#0f172a"/>',
        '</linearGradient>',
        '<linearGradient id="bodyGrad" x1="0" y1="0" x2="1" y2="1">',
        '<stop offset="0" stop-color="#f1f5f9"/><stop offset="0.5" stop-color="#b8c2cc"/>',
        '<stop offset="1" stop-color="#64748b"/>',
        '</linearGradient>',
        '<linearGradient id="signalGrad" x1="0" y1="0" x2="0" y2="1">',
        '<stop offset="0" stop-color="#38bdf8" stop-opacity="0.34"/>',
        '<stop offset="1" stop-color="#38bdf8" stop-opacity="0.02"/>',
        '</linearGradient>',
        '<marker id="arrowCyan" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#38bdf8"/></marker>',
        '<marker id="arrowAmber" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#f59e0b"/></marker>',
        '<clipPath id="moonClip"><circle cx="390" cy="700" r="330"/></clipPath>',
        '</defs>',
        '<rect width="1200" height="760" fill="url(#space)"/>',
    ]

    for x, y, r in stars:
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#e2e8f0" opacity="0.55"/>')

    parts.extend([
        '<text x="40" y="46" font-family="DejaVu Sans, Arial, sans-serif" font-size="23" font-weight="bold" fill="#f8fafc">Why LABS matter: unambiguous lunar echo ranging</text>',
        '<text x="40" y="72" font-family="DejaVu Sans, Arial, sans-serif" font-size="13" fill="#a9bbce">A coded pulse with a sharp autocorrelation peak gives one clear delay estimate.</text>',
        '<path d="M 60 300 Q 390 20 720 300" fill="none" stroke="#5b7b9c" stroke-width="1.5" stroke-dasharray="6 8" opacity="0.85"/>',
        '<circle cx="390" cy="700" r="330" fill="url(#moonGrad)" stroke="#cbd5e1" stroke-width="1.2"/>',
    ])

    craters = [
        (220, 470, 30, 13), (330, 430, 18, 8), (470, 455, 36, 15),
        (560, 520, 23, 10), (170, 560, 42, 17), (390, 565, 31, 13),
        (500, 625, 46, 19), (285, 655, 26, 11), (620, 645, 20, 9),
    ]
    parts.append('<g clip-path="url(#moonClip)">')
    for cx, cy, rx, ry in craters:
        parts.extend([
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#6b7684" stroke="#cbd5e1" stroke-width="1.1" opacity="0.9"/>',
            f'<ellipse cx="{cx - rx * 0.12:.1f}" cy="{cy - ry * 0.18:.1f}" rx="{rx * 0.72:.1f}" ry="{ry * 0.62:.1f}" fill="#4b5563" opacity="0.65"/>',
        ])
    parts.append('</g>')

    # Signal cone and outgoing pulse.
    parts.extend([
        '<polygon points="225,195 420,395 520,395" fill="url(#signalGrad)"/>',
        '<line x1="225" y1="195" x2="470" y2="392" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#arrowCyan)"/>',
        '<path d="M 285 250 Q 335 285 385 275" fill="none" stroke="#38bdf8" stroke-width="1.4" opacity="0.8"/>',
        '<path d="M 330 300 Q 385 335 435 320" fill="none" stroke="#38bdf8" stroke-width="1.4" opacity="0.6"/>',
        '<path d="M 380 350 Q 430 380 480 365" fill="none" stroke="#38bdf8" stroke-width="1.4" opacity="0.45"/>',
        '<path d="M 470 392 Q 360 300 225 195" fill="none" stroke="#f59e0b" stroke-width="2.2" marker-end="url(#arrowAmber)"/>',
        '<path d="M 540 410 Q 390 330 225 195" fill="none" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="5 5" opacity="0.7" marker-end="url(#arrowAmber)"/>',
        '<text x="292" y="252" font-family="DejaVu Sans, Arial, sans-serif" font-size="12" fill="#7dd3fc">coded transmit pulse x</text>',
        '<text x="392" y="342" font-family="DejaVu Sans, Arial, sans-serif" font-size="12" fill="#fbbf24">echoes at several delays</text>',
    ])

    # Satellite.
    parts.append('<g transform="translate(225 195) rotate(-18) scale(0.92)">')
    parts.extend([
        '<rect x="-118" y="-17" width="76" height="34" rx="2" fill="url(#panelGrad)" stroke="#93c5fd" stroke-width="1"/>',
        '<rect x="42" y="-17" width="76" height="34" rx="2" fill="url(#panelGrad)" stroke="#93c5fd" stroke-width="1"/>',
    ])
    for i in range(1, 4):
        x = -118 + i * 19
        parts.append(f'<line x1="{x}" y1="-17" x2="{x}" y2="17" stroke="#60a5fa" stroke-width="0.8" opacity="0.75"/>')
        x2 = 42 + i * 19
        parts.append(f'<line x1="{x2}" y1="-17" x2="{x2}" y2="17" stroke="#60a5fa" stroke-width="0.8" opacity="0.75"/>')
    parts.extend([
        '<line x1="-42" y1="0" x2="-30" y2="0" stroke="#cbd5e1" stroke-width="3"/>',
        '<line x1="30" y1="0" x2="42" y2="0" stroke="#cbd5e1" stroke-width="3"/>',
        '<rect x="-30" y="-24" width="60" height="48" rx="5" fill="url(#bodyGrad)" stroke="#e2e8f0" stroke-width="1"/>',
        '<rect x="-22" y="-16" width="44" height="28" rx="2" fill="#334155"/>',
        '<line x1="0" y1="-24" x2="0" y2="-42" stroke="#cbd5e1" stroke-width="2"/>',
        '<path d="M -28 -42 Q 0 -66 28 -42 Q 0 -52 -28 -42 Z" fill="#e2e8f0" stroke="#94a3b8" stroke-width="1"/>',
        '<circle cx="0" cy="-45" r="3" fill="#f59e0b"/>',
        '<text x="0" y="6" text-anchor="middle" font-family="DejaVu Sans Mono, monospace" font-size="9" fill="#f8fafc">LABS</text>',
        '</g>',
    ])

    # Right analysis panel.
    parts.extend([
        '<rect x="730" y="100" width="430" height="580" rx="14" fill="#0f1e31" stroke="#334c66" stroke-width="1.2"/>',
        '<text x="756" y="134" font-family="DejaVu Sans, Arial, sans-serif" font-size="17" font-weight="bold" fill="#f8fafc">Matched-filter response</text>',
        '<text x="756" y="156" font-family="DejaVu Sans, Arial, sans-serif" font-size="11" fill="#a9bbce">correlate the echo with the transmitted code</text>',
        '<text x="756" y="204" font-family="DejaVu Sans, Arial, sans-serif" font-size="13" font-weight="bold" fill="#4ade80">LABS code</text>',
        '<text x="1134" y="204" text-anchor="end" font-family="DejaVu Sans, Arial, sans-serif" font-size="11" fill="#a9bbce">one sharp peak</text>',
    ])
    parts.extend(correlation_bars(950, 330, 105, labs_values, "#22c55e", True))
    parts.extend([
        '<text x="756" y="404" font-family="DejaVu Sans, Arial, sans-serif" font-size="13" font-weight="bold" fill="#f87171">Repetitive code</text>',
        '<text x="1134" y="404" text-anchor="end" font-family="DejaVu Sans, Arial, sans-serif" font-size="11" fill="#a9bbce">many tall peaks</text>',
    ])
    parts.extend(correlation_bars(950, 530, 105, rep_values, "#ef4444", False))
    parts.extend([
        '<line x1="756" y1="590" x2="1134" y2="590" stroke="#334c66" stroke-width="1"/>',
        '<text x="756" y="616" font-family="DejaVu Sans, Arial, sans-serif" font-size="12" fill="#cbd5e1">Sharp peak → precise distance.</text>',
        '<text x="756" y="640" font-family="DejaVu Sans, Arial, sans-serif" font-size="12" fill="#cbd5e1">Tall sidelobes → ambiguous echoes.</text>',
        '<rect x="0" y="710" width="1200" height="50" fill="#07111f" opacity="0.88"/>',
        '<text x="40" y="741" font-family="DejaVu Sans, Arial, sans-serif" font-size="11.5" fill="#d6e2f0">Schematic: a LABS-tagged pulse lets the receiver separate the true echo from weaker delayed returns.</text>',
        '</svg>',
    ])

    output.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
