"""Generate PDF, per-benchmark SVG, and 3D SVG figures for nine benchmarks.

For each benchmark and each scale n in {4, 16, 128}, the figures show the
normalized objective values attainable by bit strings with k = |x| ones.
When the objective is determined by k alone, one curve is drawn. When it is
not, the shaded band gives the exact minimum and maximum over all strings
with that k.

Run with:
    /home/user/venv/bin/python generate_benchmark_figures.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401  (registers 3d projection)

OUT_DIR = Path(__file__).resolve().parent
SCALES = (4, 16, 128)
N_3D_VALUES = tuple(sorted({int(round(v)) for v in np.geomspace(4, 128, 36)}))
X_GRID_3D = np.linspace(0.0, 1.0, 129)

LINE = "#1f4e79"
LINE_2 = "#b23a48"
FILL = "#8ecae6"
GRID = "#d9d9d9"
TEXT = "#222222"
PANEL = "#f6f8fa"


# ---------------------------------------------------------------------------
# Exact attainable-value data, parameterized by k = |x|.
# Each data function returns (k, lower, upper, f_max_for_this_n).
# ---------------------------------------------------------------------------


def onemax_data(n: int):
    k = np.arange(n + 1)
    values = (n - k) / n
    return k, values, values, n


def leadingones_data(n: int):
    # If the first bit is 0, f = n. If all k ones are leading, f = n - k.
    # For k = n the string is 1^n, so f = 0.
    k = np.arange(n + 1)
    lower = (n - k) / n
    upper = np.ones(n + 1)
    lower[n] = 0.0
    upper[n] = 0.0
    return k, lower, upper, n


def linharm_data(n: int):
    # f(x) = sum_i i * (1 - x_i). For z = n - k zero bits:
    # minimum puts zeros at i = 1..z; maximum puts zeros at i = n-z+1..n.
    k = np.arange(n + 1)
    z = n - k
    lower = z * (z + 1) // 2
    upper = z * (2 * n - z + 1) // 2
    f_max = n * (n + 1) // 2
    return k, lower / f_max, upper / f_max, f_max


def binint_data(n: int):
    # f(x) = sum_i 2^(i-1) * (1 - x_i). Normalize by 2^n - 1.
    # Python integers avoid overflow for n = 128.
    k = np.arange(n + 1)
    denominator = (1 << n) - 1
    lower = np.array(
        [((1 << int(z)) - 1) / denominator for z in n - k], dtype=float
    )
    upper = np.array(
        [((1 << n) - (1 << (n - int(z)))) / denominator for z in n - k],
        dtype=float,
    )
    return k, lower, upper, denominator


def trap_data(n: int):
    k = np.arange(n + 1)
    values = np.where(k == 0, 0, n - k + 1) / (n + 1)
    return k, values, values, n + 1


def twomax_data(n: int):
    # Exactly as supplied: f(1^n) = 0; otherwise f = 1 + min(k, n-k).
    k = np.arange(n + 1)
    values = np.where(k == n, 0, 1 + np.minimum(k, n - k)) / (1 + n // 2)
    return k, values, values, 1 + n // 2


def jump_plateau_data(n: int, kind: str):
    """Jump and Plateau with ω = sqrt(n), depending only on |x|."""
    k = np.arange(n + 1)
    omega = float(np.sqrt(n))
    base = (n - k).astype(float)
    outside = (k <= n - omega) | (k == n)

    if kind == "jump":
        values = np.where(outside, base, omega + k)
    elif kind == "plateau":
        values = np.where(outside, base, np.full(n + 1, omega))
    else:
        raise ValueError(kind)

    f_max = float(values.max())
    return k, values / f_max, values / f_max, f_max


def ising_data(n: int):
    # On a cycle, f = 2 * (number of 1-runs). For 0 < k < n, the number of
    # runs ranges from 1 to min(k, n-k); constant strings have f = 0.
    k = np.arange(n + 1)
    lower = np.where((k == 0) | (k == n), 0, 2).astype(float)
    upper = 2 * np.minimum(k, n - k)
    f_max = int(upper.max())
    return k, lower / f_max, upper / f_max, f_max


BENCHMARKS = [
    {
        "key": "OneMax",
        "title": "OneMax",
        "formula": r"$f(x)=n-|x|$",
        "note": (
            "Depends only on |x|. Every bit string with the same number of ones has "
            "the same value. Unique minimizer: |x| = n."
        ),
        "envelope": False,
        "data": onemax_data,
    },
    {
        "key": "LeadingOnes",
        "title": "LeadingOnes",
        "formula": r"$f(x)=n-\sum_{i=1}^{n}\prod_{j=1}^{i}x_j$",
        "note": (
            "Depends on the leading prefix, not only |x|. The band spans all strings "
            "with fixed |x|: best case puts all ones first, worst case starts with 0. "
            "Unique minimizer: x = 1^n."
        ),
        "envelope": True,
        "data": leadingones_data,
    },
    {
        "key": "LinHarm",
        "title": "LinHarm",
        "formula": r"$f(x)=\frac{n(n+1)}{2}-\sum_{i=1}^{n}i\,x_i$",
        "note": (
            "Equivalently, f(x) is the sum of indices of zero bits. The lower envelope "
            "puts zero bits at low indices; the upper envelope puts them at high indices. "
            "Unique minimizer: x = 1^n."
        ),
        "envelope": True,
        "data": linharm_data,
    },
    {
        "key": "BinInt",
        "title": "BinInt",
        "formula": r"$f(x)=(2^n-1)-\sum_{i=1}^{n}2^{i-1}x_i$",
        "note": (
            "Equivalently, f(x) is the binary integer represented by the zero-bit mask. "
            "High-order zeros dominate: the lower envelope collapses quickly, while the "
            "upper envelope stays near 1 until |x|/n approaches 1. Unique minimizer: x = 1^n."
        ),
        "envelope": True,
        "data": binint_data,
    },
    {
        "key": "Trap",
        "title": "Trap",
        "formula": r"$f(x)=0$ if $|x|=0$, else $n-|x|+1$",
        "note": (
            "Depends only on |x|. The all-zeros string is the unique global optimum and "
            "is separated from the rest of the landscape by a one-unit jump at |x| = 0."
        ),
        "envelope": False,
        "data": trap_data,
    },
    {
        "key": "TwoMax",
        "title": "TwoMax",
        "formula": r"$f(x)=0$ if $|x|=n$, else $1+n-\max\{|x|,n-|x|\}$",
        "note": (
            "Plotted exactly as defined. The all-ones string has value 0, the all-zeros "
            "string has value 1, and the largest values occur near |x|/n = 1/2."
        ),
        "envelope": False,
        "data": twomax_data,
    },
    {
        "key": "Jump",
        "title": "Jump (ω=√n)",
        "formula": r"$f=n-|x|$ if $|x|=n$ or $|x|\leq n-\omega$, else $\omega+|x|$, $\omega=\sqrt{n}$",
        "note": (
            "Depends only on |x|. For |x| ≤ n−ω the curve equals n−|x|; for "
            "n−ω < |x| < n it jumps to ω+|x|; the all-ones string has value 0. "
            "Normalization is max_k f(k), attained at |x| = n−1."
        ),
        "envelope": False,
        "data": lambda n: jump_plateau_data(n, "jump"),
    },
    {
        "key": "Plateau",
        "title": "Plateau (ω=√n)",
        "formula": r"$f=n-|x|$ for $|x|\leq n-\omega$ or $|x|=n$, else $\omega$, $\omega=\sqrt{n}$",
        "note": (
            "Depends only on |x|. The deceptive region n−ω < |x| < n is flat at "
            "ω=√n; the all-ones string is the unique minimizer with value 0. "
            "Normalization is max_k f(k)."
        ),
        "envelope": False,
        "data": lambda n: jump_plateau_data(n, "plateau"),
    },
    {
        "key": "Ising1D",
        "title": "Ising 1D",
        "formula": r"$f(x)=\sum_{i=1}^{n}|x_i-x_{i\%n+1}|$",
        "note": (
            "Counts transitions around a cycle, i.e. twice the number of 1-runs. "
            "Constant strings have value 0; for fixed 0 < k < n the attainable values "
            "are even numbers between the lower and upper envelopes."
        ),
        "envelope": True,
        "data": ising_data,
    },
]

# Distinct colors and point markers for the 2D and 3D benchmark plots.
# "empty" markers are drawn with no face color; "x" and "+" have no face.
BENCHMARK_STYLES = {
    "OneMax": {"color": "#ff0000", "marker": "o", "empty": True},
    "LeadingOnes": {"color": "#008080", "marker": "s", "empty": True},
    "LinHarm": {"color": "#e83e8c", "marker": "p", "empty": False},
    "BinInt": {"color": "#8b4513", "marker": "*", "empty": False},
    "Trap": {"color": "#0000ff", "marker": "^", "empty": True},
    "TwoMax": {"color": "#dc6900", "marker": "+", "empty": False},
    "Jump": {"color": "#9400d3", "marker": "D", "empty": False},
    "Plateau": {"color": "#006400", "marker": "x", "empty": False},
    "Ising1D": {"color": "#b8860b", "marker": "h", "empty": False},
}


def _shade(color: str, factor: float) -> str:
    """Return a darker hex shade of *color* for upper envelopes/wireframes."""
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(
        f"{max(0, min(255, round(channel * factor))):02x}" for channel in rgb
    )


# ---------------------------------------------------------------------------
# Plotting helpers
# ---------------------------------------------------------------------------


def style_axis(ax: plt.Axes, n: int, show_ylabel: bool) -> None:
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.03, 1.05)
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.grid(True, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.set_facecolor("white")
    ax.set_title(f"n = {n}", fontsize=11, color=TEXT, pad=8)
    ax.set_xlabel(r"$|x|/n$", fontsize=10, color=TEXT)
    if show_ylabel:
        ax.set_ylabel(r"normalized objective  $f/f_{\max}$", fontsize=10, color=TEXT)
    ax.tick_params(colors=TEXT, labelsize=9)


def _marker_style(style: dict, size: float, color: str | None = None) -> dict:
    edge = color or style["color"]
    face = "none" if style["empty"] else edge
    return dict(
        marker=style["marker"],
        markersize=size,
        markerfacecolor=face,
        markeredgecolor=edge,
        markeredgewidth=0.9,
    )


def _scatter_style(style: dict, size: float, color: str) -> dict:
    base = dict(marker=style["marker"], s=size, depthshade=False)
    if style["marker"] in {"+", "x"}:
        base["facecolors"] = color
    else:
        base.update(
            facecolors="none" if style["empty"] else color,
            edgecolors=color,
            linewidths=0.9,
        )
    return base


def _draw_surface_mesh(
    ax: plt.Axes,
    xx: np.ndarray,
    yy: np.ndarray,
    zz: np.ndarray,
    color: str,
    row_step: int = 4,
    col_step: int = 16,
    linewidth: float = 0.9,
    alpha: float = 0.95,
) -> None:
    """Draw sparse mesh lines that follow the full-resolution surface.

    plot_wireframe connects only the sampled grid points, so on a curved
    surface its straight segments cut through the plotted facets. Plotting
    full rows/columns keeps every drawn line on the surface itself.
    """
    for row in range(0, zz.shape[0], row_step):
        ax.plot(
            xx[row, :], yy[row, :], zz[row, :],
            color=color, linewidth=linewidth, alpha=alpha,
        )
    for col in range(0, zz.shape[1], col_step):
        ax.plot(
            xx[:, col], yy[:, col], zz[:, col],
            color=color, linewidth=linewidth, alpha=alpha,
        )


def plot_scale(ax: plt.Axes, bench: dict, n: int, show_ylabel: bool) -> None:
    k, lower, upper, _ = bench["data"](n)
    x = k / n
    style = BENCHMARK_STYLES[bench["key"]]
    color = style["color"]
    upper_color = _shade(color, 0.62)
    markersize = 4.6 if n <= 16 else 3.6
    markevery = 1 if n <= 16 else 4
    marker_kwargs = _marker_style(style, markersize)
    upper_marker_kwargs = _marker_style(style, markersize, upper_color)

    if bench["envelope"]:
        ax.fill_between(x, lower, upper, color=color, alpha=0.14, linewidth=0)
        ax.plot(
            x, lower,
            color=color,
            linewidth=2.0,
            markevery=markevery,
            label="minimum",
            **marker_kwargs,
        )
        ax.plot(
            x, upper,
            color=upper_color,
            linewidth=1.7,
            markevery=markevery,
            label="maximum",
            **upper_marker_kwargs,
        )
    else:
        ax.plot(
            x, lower,
            color=color,
            linewidth=2.3,
            markevery=markevery,
            label="f(x)",
            **marker_kwargs,
        )

    style_axis(ax, n, show_ylabel)


def render_overview() -> plt.Figure:
    fig, axes = plt.subplots(3, 3, figsize=(13.5, 10.0), facecolor="white")

    flat_axes = axes.ravel()
    for idx, bench in enumerate(BENCHMARKS):
        ax = flat_axes[idx]
        plot_scale(ax, bench, 16, show_ylabel=(idx % 3 == 0))
        ax.set_title(bench["title"], fontsize=10.5, color=TEXT, pad=5)
        ax.legend(frameon=False, fontsize=7.0, loc="best", handlelength=1.6)

    fig.subplots_adjust(left=0.065, right=0.985, top=0.97, bottom=0.075, wspace=0.24, hspace=0.42)
    return fig


def render_detail(bench: dict) -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.62), facecolor="white")

    for idx, (ax, n) in enumerate(zip(axes, SCALES)):
        plot_scale(ax, bench, n, show_ylabel=(idx == 0))

    if bench["envelope"]:
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(
            handles,
            labels,
            loc="lower center",
            bbox_to_anchor=(0.5, 0.035),
            ncol=2,
            frameon=False,
            fontsize=9.5,
        )

    fig.subplots_adjust(
        left=0.07, right=0.98, top=0.91,
        bottom=0.18 if bench["envelope"] else 0.11, wspace=0.20,
    )
    return fig


def render_3d(bench: dict) -> plt.Figure:
    """Dense 3D surface over |x|/n and a logarithmically spaced scale axis."""
    fig = plt.figure(figsize=(11.0, 7.2), facecolor="white")
    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor("white")

    n_values = np.asarray(N_3D_VALUES, dtype=float)
    y_values = np.log2(n_values)
    xx, yy = np.meshgrid(X_GRID_3D, y_values)

    lower_rows = []
    upper_rows = []
    for n in N_3D_VALUES:
        k, lower, upper, _ = bench["data"](n)
        lower_rows.append(np.interp(X_GRID_3D, k / n, lower))
        upper_rows.append(np.interp(X_GRID_3D, k / n, upper))
    lower_grid = np.vstack(lower_rows)
    upper_grid = np.vstack(upper_rows)

    # Coarser, darker mesh over the fine surface: fewer lines, but each is clear.
    mesh_xx = xx[::4, ::16]
    mesh_yy = yy[::4, ::16]
    style = BENCHMARK_STYLES[bench["key"]]
    color = style["color"]
    upper_color = _shade(color, 0.62)
    wire_color = _shade(color, 0.55)
    upper_wire_color = _shade(color, 0.40)
    scatter_kwargs = _scatter_style(style, 26, color)
    upper_scatter_kwargs = _scatter_style(style, 22, upper_color)

    if bench["envelope"]:
        ax.plot_surface(
            xx, yy, lower_grid,
            color=color, alpha=0.50, linewidth=0, shade=True, antialiased=True,
        )
        ax.plot_surface(
            xx, yy, upper_grid,
            color=upper_color, alpha=0.40, linewidth=0, shade=True, antialiased=True,
        )
        _draw_surface_mesh(
            ax, xx, yy, lower_grid, wire_color,
            row_step=4, col_step=16, linewidth=0.9, alpha=0.95,
        )
        _draw_surface_mesh(
            ax, xx, yy, upper_grid, upper_wire_color,
            row_step=4, col_step=16, linewidth=0.9, alpha=0.95,
        )
        ax.scatter(
            mesh_xx.ravel(), mesh_yy.ravel(), lower_grid[::4, ::16].ravel(),
            **scatter_kwargs,
        )
        ax.scatter(
            mesh_xx.ravel(), mesh_yy.ravel(), upper_grid[::4, ::16].ravel(),
            **upper_scatter_kwargs,
        )
    else:
        ax.plot_surface(
            xx, yy, lower_grid,
            color=color, alpha=0.62, linewidth=0, shade=True, antialiased=True,
        )
        _draw_surface_mesh(
            ax, xx, yy, lower_grid, wire_color,
            row_step=4, col_step=16, linewidth=1.0, alpha=0.95,
        )
        ax.scatter(
            mesh_xx.ravel(), mesh_yy.ravel(), lower_grid[::4, ::16].ravel(),
            **scatter_kwargs,
        )

    ax.set_xlabel(r"$|x|/n$", fontsize=11, color=TEXT, labelpad=8)
    ax.set_ylabel("scale n (log₂ axis)", fontsize=11, color=TEXT, labelpad=8)
    ax.set_zlabel(r"$f/f_{\max}$", fontsize=11, color=TEXT, labelpad=8)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(1.9, 7.1)
    ax.set_zlim(0.0, 1.05)
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticks([2.0, 3.0, 4.0, 5.0, 6.0, 7.0])
    ax.set_yticklabels(["4", "8", "16", "32", "64", "128"])
    ax.set_zticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(colors=TEXT, labelsize=8.5)
    ax.grid(True, color=GRID, linewidth=0.5)
    ax.view_init(elev=26, azim=-58)
    ax.set_box_aspect((1.0, 0.85, 0.7))

    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.06)
    return fig


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    svg_dir = OUT_DIR / "svg"
    svg_dir.mkdir(parents=True, exist_ok=True)

    multipage_pdf = OUT_DIR / "benchmark_landscapes.pdf"
    overview_pdf = OUT_DIR / "benchmark_landscapes_overview.pdf"

    overview_fig = render_overview()

    with PdfPages(multipage_pdf) as pdf:
        pdf.savefig(overview_fig, facecolor="white")
        for bench in BENCHMARKS:
            fig = render_detail(bench)
            pdf.savefig(fig, facecolor="white")
            svg_path = svg_dir / f"{bench['key']}.svg"
            fig.savefig(svg_path, facecolor="white", bbox_inches="tight")
            plt.close(fig)

    overview_fig.savefig(overview_pdf, facecolor="white", bbox_inches="tight")
    plt.close(overview_fig)

    for bench in BENCHMARKS:
        fig = render_3d(bench)
        fig.savefig(svg_dir / f"{bench['key']}_3d.svg", facecolor="white")
        plt.close(fig)

    print(f"Wrote {multipage_pdf}")
    print(f"Wrote {overview_pdf}")
    print(f"Wrote {2 * len(BENCHMARKS)} SVG files in {svg_dir}")


if __name__ == "__main__":
    main()
