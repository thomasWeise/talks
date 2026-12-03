"""Generate a flip-sensitivity atlas for all nine pseudo-Boolean benchmarks.

For a string x, let x^i be x with bit i flipped and

    Δ_i(x) = f(x^i) - f(x).

Each detail page shows two coordinated views:

1. average |Δ_i| over uniform random strings (the global position profile);
2. a large strip of labeled bit rectangles above the per-bit Δ_i bars.

The overview page shows exact context maps. For weight-only functions the
context is |x|; for position-dependent ones it is prefix, flip direction, or
local neighborhood. Jump and Plateau use ω = sqrt(n).

Run with:
    /home/user/venv/bin/python generate_flip_impact_figures.py
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import SymLogNorm, TwoSlopeNorm
from matplotlib.patches import Rectangle

OUT_DIR = Path(__file__).resolve().parent
SVG_DIR = OUT_DIR / "svg"
N = 24

LINE = "#1f4e79"
LINE_2 = "#b23a48"
GOOD = "#2b7bba"
BAD = "#b23a48"
NEUTRAL = "#c9d2dc"
TEXT = "#222222"
GRID = "#d9d9d9"
BIT0 = "#eef2f7"
BIT1 = "#1f4e79"
CMAP = plt.cm.RdBu_r  # low/negative = blue (decrease), high/positive = red (increase)

POSITIONS = np.arange(1, N + 1)


# ---------------------------------------------------------------------------
# Weight-only objective values g(k, n)
# ---------------------------------------------------------------------------
def onemax_value(k: int, n: int) -> float:
    return float(n - k)


def trap_value(k: int, n: int) -> float:
    return 0.0 if k == 0 else float(n - k + 1)


def twomax_value(k: int, n: int) -> float:
    return 0.0 if k == n else float(1 + n - max(k, n - k))


def jump_value(k: int, n: int) -> float:
    omega = math.sqrt(n)
    return float(n - k) if (k == n or k <= n - omega) else float(omega + k)


def plateau_value(k: int, n: int) -> float:
    omega = math.sqrt(n)
    return float(n - k) if (k == n or k <= n - omega) else float(omega)


def expected_impact_weight(value_fn):
    """Exact E|Δ_i| for any function depending only on k=|x|."""
    def expected(n: int) -> np.ndarray:
        denominator = float(2 ** n)
        out = np.zeros(n, dtype=float)
        for k in range(n + 1):
            p = math.comb(n, k) / denominator
            base = value_fn(k, n)
            if k < n:
                delta = value_fn(k + 1, n) - base
                out += p * ((n - k) / n) * abs(delta)
            if k > 0:
                delta = value_fn(k - 1, n) - base
                out += p * (k / n) * abs(delta)
        return out
    return expected


def weight_delta_fn(value_fn):
    """Exact Δ_i for one string of a weight-only function."""
    def delta(bits: np.ndarray) -> np.ndarray:
        n = len(bits)
        k = int(bits.sum())
        base = value_fn(k, n)
        out = np.empty(n, dtype=float)
        for idx, bit in enumerate(bits):
            if bit == 0:
                out[idx] = value_fn(k + 1, n) - base
            else:
                out[idx] = value_fn(k - 1, n) - base
        return out
    return delta


def weight_context(value_fn, n: int) -> tuple[np.ndarray, list[str]]:
    """Rows k=|x|, columns 0→1 and 1→0; Δ for a weight-only function."""
    matrix = np.zeros((n + 1, 2), dtype=float)
    for k in range(n + 1):
        base = value_fn(k, n)
        if k < n:
            matrix[k, 0] = value_fn(k + 1, n) - base
        if k > 0:
            matrix[k, 1] = value_fn(k - 1, n) - base
    labels = [str(v) if v % 4 == 0 or v == n else "" for v in range(n + 1)]
    return matrix, labels


# ---------------------------------------------------------------------------
# Exact impact computations
# ---------------------------------------------------------------------------
def expected_impact_leadingones(n: int) -> np.ndarray:
    """Exact E|Δ_i| over uniform x for LeadingOnes.

    Both a 1→0 flip inside the leading run and a 0→1 flip at its boundary
    have the same magnitude distribution: t with probability 2^-(i+t),
    plus the all-ones tail with probability 2^-n.
    """
    out = np.zeros(n, dtype=float)
    for idx, i in enumerate(range(1, n + 1)):
        total = 0.0
        for t in range(1, n - i + 1):
            total += t * 2.0 ** (-(i + t))
        total += (n - i + 1) * 2.0 ** (-n)
        out[idx] = 2.0 * total
    return out


def expected_impact_linharm(n: int) -> np.ndarray:
    """Exact E|Δ_i| = i for LinHarm."""
    return np.arange(1, n + 1, dtype=float)


def expected_impact_binint(n: int) -> np.ndarray:
    """Exact E|Δ_i| = 2^(i-1) for BinInt."""
    return 2.0 ** np.arange(0, n, dtype=float)


def expected_impact_ising(n: int) -> np.ndarray:
    """Exact E|Δ_i| = 1 for the 1D Ising cycle with uniform bits."""
    return np.ones(n, dtype=float)


expected_impact_onemax = expected_impact_weight(onemax_value)
expected_impact_trap = expected_impact_weight(trap_value)
expected_impact_twomax = expected_impact_weight(twomax_value)
expected_impact_jump = expected_impact_weight(jump_value)
expected_impact_plateau = expected_impact_weight(plateau_value)

delta_onemax = weight_delta_fn(onemax_value)
delta_trap = weight_delta_fn(trap_value)
delta_twomax = weight_delta_fn(twomax_value)
delta_jump = weight_delta_fn(jump_value)
delta_plateau = weight_delta_fn(plateau_value)


def leadingones_delta(bits: np.ndarray) -> np.ndarray:
    """Exact Δ_i for a single LeadingOnes string."""
    prefix = 0
    while prefix < len(bits) and bits[prefix] == 1:
        prefix += 1

    out = np.zeros(len(bits), dtype=float)
    for idx in range(len(bits)):
        i = idx + 1
        if bits[idx] == 1 and i <= prefix:
            out[idx] = prefix - i + 1
        elif bits[idx] == 0 and i == prefix + 1:
            out[idx] = -1.0
    return out


def ising_delta(bits: np.ndarray) -> np.ndarray:
    """Exact Δ_i for the 1D Ising cycle."""
    n = len(bits)
    out = np.zeros(n, dtype=float)
    for idx in range(n):
        left = bits[(idx - 1) % n]
        cur = bits[idx]
        right = bits[(idx + 1) % n]
        before = int(cur != left) + int(cur != right)
        after = int((1 - cur) != left) + int((1 - cur) != right)
        out[idx] = after - before
    return out


def leadingones_context(n: int) -> tuple[np.ndarray, list[str]]:
    """Rows are prefix length ℓ; columns are bit i; canonical x = 1^ℓ 0^(n-ℓ)."""
    matrix = np.zeros((n + 1, n), dtype=float)
    for ell in range(n + 1):
        for i in range(1, n + 1):
            if i <= ell:
                matrix[ell, i - 1] = ell - i + 1
            elif i == ell + 1:
                matrix[ell, i - 1] = -1.0
    labels = [str(v) if v % 4 == 0 or v == n else "" for v in range(n + 1)]
    return matrix, labels


def linharm_context(n: int) -> tuple[np.ndarray, list[str]]:
    vals = np.arange(1, n + 1, dtype=float)
    return np.vstack([-vals, vals]), ["0→1", "1→0"]


def binint_context(n: int) -> tuple[np.ndarray, list[str]]:
    # Signed log2 magnitude: color stays readable although true Δ is exponential.
    vals = np.arange(0, n, dtype=float)
    return np.vstack([-vals, vals]), ["0→1", "1→0"]


def ising_context(n: int) -> tuple[np.ndarray, list[str]]:
    patterns = [f"{v:03b}" for v in range(8)]
    matrix = np.zeros((8, n), dtype=float)
    for row, text in enumerate(patterns):
        left, cur, right = (int(ch) for ch in text)
        before = int(cur != left) + int(cur != right)
        after = int((1 - cur) != left) + int((1 - cur) != right)
        matrix[row, :] = after - before
    return matrix, patterns


# ---------------------------------------------------------------------------
# Plotting helpers
# ---------------------------------------------------------------------------
def _ticks(ax: plt.Axes, n: int) -> None:
    ax.set_xlim(0.5, n + 0.5)
    ax.set_xticks(np.arange(2, n + 1, 4))
    ax.tick_params(axis="both", labelsize=8, colors=TEXT)


def _impact_colors(values: np.ndarray) -> np.ndarray:
    colors = []
    for v in values:
        if v > 0:
            colors.append(BAD)
        elif v < 0:
            colors.append(GOOD)
        else:
            colors.append(NEUTRAL)
    return np.asarray(colors)


def _draw_bit_rectangles(
    ax: plt.Axes,
    bits: np.ndarray,
    y0: float,
    height: float,
    digit_size: float,
    width: float = 0.84,
    edgecolor: str = "white",
    linewidth: float = 0.8,
) -> None:
    """Draw one labeled rectangle per bit, centered on x = 1..n."""
    for i, bit in enumerate(bits, start=1):
        value = int(bit)
        rect = Rectangle(
            (i - width / 2, y0), width, height,
            facecolor=BIT1 if value else BIT0,
            edgecolor=edgecolor, linewidth=linewidth, zorder=5,
        )
        ax.add_patch(rect)
        ax.text(
            i, y0 + height / 2, str(value),
            ha="center", va="center", fontsize=digit_size,
            color="white" if value else TEXT,
            fontweight="bold", zorder=6,
        )


def render_page(spec: dict) -> plt.Figure:
    n = N
    fig = plt.figure(figsize=(11.0, 6.6), facecolor="white")
    gs = fig.add_gridspec(
        2, 1,
        height_ratios=[1.0, 2.5],
        hspace=0.45,
        left=0.09, right=0.93, top=0.96, bottom=0.10,
    )

    # 1. Average absolute impact by position.
    ax_eff = fig.add_subplot(gs[0])
    impact = spec["expected"](n)
    ax_eff.fill_between(POSITIONS, impact, color=LINE, alpha=0.12)
    ax_eff.plot(POSITIONS, impact, color=LINE, linewidth=2.0)
    if spec["log_effect"]:
        ax_eff.set_yscale("log", base=2)
    ax_eff.set_title("Average |Δf| by bit position", fontsize=10.5, color=TEXT, pad=4)
    ax_eff.set_ylabel("E|Δf|", fontsize=9, color=TEXT)
    ax_eff.grid(True, color=GRID, linewidth=0.5)
    ax_eff.set_xlim(0.5, n + 0.5)
    ax_eff.set_xticks(np.arange(2, n + 1, 4))
    ax_eff.tick_params(labelsize=8, colors=TEXT)
    for spine in ("top", "right"):
        ax_eff.spines[spine].set_visible(False)

    # 2. Actual per-bit Δ, with a larger aligned strip of labeled bit rectangles.
    bits = spec["bits"](n)
    ax_delta = fig.add_subplot(gs[1])
    delta = spec["delta"](bits)
    shown = spec["show_delta"](delta)
    ax_delta.bar(POSITIONS, shown, color=_impact_colors(delta), width=0.8, zorder=2)
    ax_delta.axhline(0.0, color="#888888", linewidth=0.8, zorder=1)

    ymin = min(0.0, float(np.min(shown)))
    ymax = max(0.0, float(np.max(shown)))
    span = max(ymax - ymin, 1.0)
    pad = 0.10 * span
    strip_height = 0.24 * span
    strip_y = ymax + 0.07 * span
    ax_delta.set_ylim(ymin - pad, strip_y + strip_height + 0.05 * span)
    _draw_bit_rectangles(
        ax_delta, bits, strip_y, strip_height,
        digit_size=9.0, width=0.84,
        edgecolor="#777777", linewidth=0.6,
    )

    ax_delta.set_ylabel(spec["delta_ylabel"], fontsize=9, color=TEXT)
    ax_delta.set_title(
        "Effect of flipping each labeled bit",
        fontsize=10.5, color=TEXT, pad=4,
    )
    _ticks(ax_delta, n)
    ax_delta.grid(True, axis="y", color=GRID, linewidth=0.5, zorder=0)
    for side in ("top", "right"):
        ax_delta.spines[side].set_visible(False)

    return fig


def _draw_mini_map(ax: plt.Axes, matrix: np.ndarray, labels: list[str],
                   norm, title: str, ylabel: str,
                   xlabels: list[str] | None = None) -> None:
    ax.imshow(matrix, cmap=CMAP, norm=norm, origin="lower", aspect="auto",
              interpolation="nearest")
    ax.set_title(title, fontsize=10.5, color=LINE, pad=5)
    if xlabels is None:
        ax.set_xlabel("bit position i", fontsize=8.5, color=TEXT)
        ax.set_xticks(np.arange(0, N, 6))
        ax.set_xticklabels(np.arange(1, N + 1, 6), fontsize=7.5)
    else:
        ax.set_xlabel("flip direction", fontsize=8.5, color=TEXT)
        ax.set_xticks(np.arange(len(xlabels)))
        ax.set_xticklabels(xlabels, fontsize=7.5)
    ax.set_ylabel(ylabel, fontsize=8.5, color=TEXT, rotation=0, labelpad=18)
    ax.set_yticks(np.arange(len(labels)))
    ax.set_yticklabels(labels, fontsize=7)
    ax.tick_params(colors=TEXT)


def render_overview() -> plt.Figure:
    fig, axes = plt.subplots(3, 3, figsize=(14.0, 11.0), facecolor="white")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.97, bottom=0.06,
                        wspace=0.30, hspace=0.45)

    for ax, spec in zip(axes.ravel(), PAGES):
        matrix, labels, norm, xlabels = spec["context"](N)
        _draw_mini_map(
            ax, matrix, labels, norm,
            spec["title"], spec["context_ylabel"], xlabels,
        )

    return fig


# ---------------------------------------------------------------------------
# Page specifications
# ---------------------------------------------------------------------------
def _mark_none(ax: plt.Axes, bits: np.ndarray) -> None:
    return None


def _mark_leadingones(ax: plt.Axes, bits: np.ndarray) -> None:
    ell = int(bits.sum())
    ax.axvline(ell + 0.5, color=BAD, linewidth=2.0)


def _mark_linharm(ax: plt.Axes, bits: np.ndarray) -> None:
    return None


def _mark_binint(ax: plt.Axes, bits: np.ndarray) -> None:
    return None


def _mark_ising(ax: plt.Axes, bits: np.ndarray) -> None:
    walls = [i for i in range(1, N) if bits[i - 1] != bits[i]]
    if bits[0] != bits[-1]:
        walls.append(N)
    for i in walls:
        ax.axvline(i - 0.5, color=BAD, linewidth=1.2, alpha=0.9)


def _longest_run(bits: np.ndarray) -> int:
    """Longest run of equal bits, counted for both 0s and 1s."""
    runs: list[int] = []
    for value in (0, 1):
        padded = np.concatenate(([False], bits == value, [False]))
        changes = np.flatnonzero(np.diff(padded.astype(int)))
        runs.extend(np.diff(changes).tolist())
    return int(max(runs, default=0))


def _bits_with_k_random(k: int, seed: int):
    """Reproducible, well-mixed bit string with exactly k ones.

    LeadingOnes is deliberately excluded from this helper: its canonical
    1^ell 0^(n-ell) shape is what makes the position dependence visible.
    """
    def make(n: int) -> np.ndarray:
        kk = min(max(k, 0), n)
        base = np.concatenate([
            np.ones(kk, dtype=int),
            np.zeros(n - kk, dtype=int),
        ])
        if kk in (0, n):
            return base

        minority = min(kk, n - kk)
        majority = max(kk, n - kk)
        target_run = max(2, math.ceil(majority / (minority + 1)) + 1)
        rng = np.random.default_rng(seed)
        best = base.copy()
        best_run = _longest_run(base)
        for _ in range(2000):
            candidate = rng.permutation(base)
            run = _longest_run(candidate)
            if run < best_run:
                best, best_run = candidate, run
            if run <= target_run:
                return candidate
        return best

    return make


def _bits_balanced_random(seed: int):
    return lambda n: _bits_with_k_random(n // 2, seed)(n)


def _bits_ising_demo(n: int) -> np.ndarray:
    """Balanced n=24 string with one run of four equal bits (positions 10-13).

    Flipping an interior bit of that run creates two domain walls, giving
    Δf = +2 (red/worse), while singleton bits still give Δf = -2 (blue/better).
    """
    fixed = "101010100111100101010010"
    if n == len(fixed):
        return np.array([int(ch) for ch in fixed], dtype=int)
    return _bits_balanced_random(19)(n)


def _bits_leadingones(n: int) -> np.ndarray:
    ell = n // 3
    return np.concatenate([np.ones(ell, dtype=int), np.zeros(n - ell, dtype=int)])


def _delta_linharm(bits: np.ndarray) -> np.ndarray:
    return np.where(bits == 0, -POSITIONS, POSITIONS).astype(float)


def _delta_binint(bits: np.ndarray) -> np.ndarray:
    weights = 2.0 ** np.arange(0, len(bits))
    return np.where(bits == 0, -weights, weights)


def _weight_context_spec(value_fn):
    def make(n: int):
        matrix, labels = weight_context(value_fn, n)
        v = float(np.max(np.abs(matrix))) or 1.0
        return (
            matrix,
            labels,
            TwoSlopeNorm(vmin=-v, vcenter=0, vmax=v),
            ["0→1", "1→0"],
        )
    return make


PAGES = [
    {
        "key": "OneMax",
        "title": "OneMax",
        "expected": expected_impact_onemax,
        "log_effect": False,
        "bits": lambda n: _bits_with_k_random(n // 2, 101)(n),
        "delta": delta_onemax,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_none,
        "context": _weight_context_spec(onemax_value),
        "context_ylabel": "weight k",
        "caption": (
            "f = n − |x|.  Setting any bit gives Δf = −1; clearing any bit gives +1. "
            "All positions are equivalent; red = increase, blue = decrease."
        ),
    },
    {
        "key": "LeadingOnes",
        "title": "LeadingOnes",
        "expected": expected_impact_leadingones,
        "log_effect": False,
        "bits": _bits_leadingones,
        "delta": leadingones_delta,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_leadingones,
        "context": lambda n: (
            *leadingones_context(n),
            SymLogNorm(linthresh=1, vmin=-2, vmax=n, base=2),
            None,
        ),
        "context_ylabel": "prefix length ℓ",
        "caption": (
            "f = n − (length of initial 1-run).  Only prefix bits and the first 0 can "
            "change the prefix; other flips have Δf = 0.  Red = increase, blue = decrease."
        ),
    },
    {
        "key": "LinHarm",
        "title": "LinHarm",
        "expected": expected_impact_linharm,
        "log_effect": False,
        "bits": _bits_balanced_random(7),
        "delta": _delta_linharm,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_linharm,
        "context": lambda n: (
            *linharm_context(n),
            TwoSlopeNorm(vmin=-n, vcenter=0, vmax=n),
            ["0→1", "1→0"],
        ),
        "context_ylabel": "flip direction",
        "caption": (
            "f = n(n+1)/2 − Σ i·x_i.  No context is needed: setting bit i gives Δf = −i, "
            "clearing it gives +i.  Influence grows linearly; red = increase, blue = decrease."
        ),
    },
    {
        "key": "BinInt",
        "title": "BinInt",
        "expected": expected_impact_binint,
        "log_effect": False,
        "bits": _bits_balanced_random(11),
        "delta": _delta_binint,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_binint,
        "context": lambda n: (
            *binint_context(n),
            TwoSlopeNorm(vmin=-(n - 1), vcenter=0, vmax=n - 1),
            ["0→1", "1→0"],
        ),
        "context_ylabel": "flip direction",
        "caption": (
            "f = 2^n − 1 − Σ 2^(i−1)·x_i.  Setting bit i gives Δf = −2^(i−1); "
            "clearing it gives +2^(i−1).  Linear y-axes; red = increase."
        ),
    },
    {
        "key": "Trap",
        "title": "Trap",
        "expected": expected_impact_trap,
        "log_effect": False,
        "bits": lambda n: _bits_with_k_random(1, 211)(n),
        "delta": delta_trap,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_none,
        "context": _weight_context_spec(trap_value),
        "context_ylabel": "weight k",
        "caption": (
            "f = 0 at |x| = 0, else n−|x|+1.  From k = 1, clearing the single 1 "
            "reaches the optimum with Δf = −n; other flips change f by ±1."
        ),
    },
    {
        "key": "TwoMax",
        "title": "TwoMax",
        "expected": expected_impact_twomax,
        "log_effect": False,
        "bits": lambda n: _bits_with_k_random(n // 2, 307)(n),
        "delta": delta_twomax,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_none,
        "context": _weight_context_spec(twomax_value),
        "context_ylabel": "weight k",
        "caption": (
            "f = 0 at |x| = n, otherwise 1+n−max{|x|, n−|x|}.  Near k = n/2 any "
            "single flip moves toward one optimum, so Δf = −1 here."
        ),
    },
    {
        "key": "Jump",
        "title": "Jump (ω=√n)",
        "expected": expected_impact_jump,
        "log_effect": False,
        "bits": lambda n: _bits_with_k_random(int(n - math.sqrt(n)) + 1, 401)(n),
        "delta": delta_jump,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_none,
        "context": _weight_context_spec(jump_value),
        "context_ylabel": "weight k",
        "caption": (
            "f = n−|x| for k ≤ n−ω or k = n, else ω+|x| with ω=√n.  The shown "
            "string sits just past the cliff: clearing a bit gives a large negative Δf."
        ),
    },
    {
        "key": "Plateau",
        "title": "Plateau (ω=√n)",
        "expected": expected_impact_plateau,
        "log_effect": False,
        "bits": lambda n: _bits_with_k_random(int(n - math.sqrt(n)) + 1, 503)(n),
        "delta": delta_plateau,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_none,
        "context": _weight_context_spec(plateau_value),
        "context_ylabel": "weight k",
        "caption": (
            "f = n−|x| for k ≤ n−ω or k = n, else ω=√n.  Inside the flat deceptive "
            "region most flips have Δf = 0; crossing back below the threshold is small."
        ),
    },
    {
        "key": "Ising1D",
        "title": "Ising 1D",
        "expected": expected_impact_ising,
        "log_effect": False,
        "bits": _bits_ising_demo,
        "delta": ising_delta,
        "show_delta": lambda d: d,
        "delta_ylabel": "Δf",
        "mark_bits": _mark_ising,
        "context": lambda n: (
            *ising_context(n),
            TwoSlopeNorm(vmin=-2, vcenter=0, vmax=2),
            None,
        ),
        "context_ylabel": "local triple",
        "caption": (
            "f = number of domain walls on a cycle.  The rule is translation-invariant: "
            "000/111 give Δf = +2, 010/101 give −2, others 0.  Red = increase, blue = decrease."
        ),
    },
]


def main() -> None:
    SVG_DIR.mkdir(parents=True, exist_ok=True)

    pdf_path = OUT_DIR / "flip_sensitivity_atlas.pdf"
    overview_svg = SVG_DIR / "flip_sensitivity_overview.svg"

    overview = render_overview()
    with PdfPages(pdf_path) as pdf:
        pdf.savefig(overview, facecolor="white")
        for spec in PAGES:
            fig = render_page(spec)
            pdf.savefig(fig, facecolor="white")
            fig.savefig(SVG_DIR / f"{spec['key']}_impact.svg", facecolor="white")
            plt.close(fig)

    overview.savefig(overview_svg, facecolor="white")
    plt.close(overview)

    print(f"Wrote {pdf_path}")
    print(f"Wrote {overview_svg}")
    print(f"Wrote {len(PAGES)} impact SVGs in {SVG_DIR}")


if __name__ == "__main__":
    main()
