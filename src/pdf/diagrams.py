"""Generate simple diagrams for notes using matplotlib."""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from src.models.schemas import DiagramSpec


DOMAIN_COLORS = {
    "AI": "#4A90D9",
    "ML": "#50C878",
    "DL": "#9B59B6",
    "General": "#E67E22",
}


def generate_diagram(spec: DiagramSpec, domain: str = "General") -> bytes:
    """Generate a diagram image as PNG bytes."""
    diagram_type = spec.diagram_type.lower()
    if diagram_type == "architecture":
        return _architecture_diagram(spec, domain)
    if diagram_type == "comparison":
        return _comparison_diagram(spec, domain)
    if diagram_type == "timeline":
        return _timeline_diagram(spec, domain)
    return _flowchart_diagram(spec, domain)


def _setup_figure(title: str):
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=120)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title(title, fontsize=12, fontweight="bold", pad=12)
    return fig, ax


def _to_bytes(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white", edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def _flowchart_diagram(spec: DiagramSpec, domain: str) -> bytes:
    fig, ax = _setup_figure(spec.title)
    color = DOMAIN_COLORS.get(domain, DOMAIN_COLORS["General"])

    boxes = ["Input", "Process", "Model", "Output"]
    x_positions = [1.5, 3.5, 5.5, 7.5]

    for i, (label, x) in enumerate(zip(boxes, x_positions)):
        rect = mpatches.FancyBboxPatch(
            (x - 0.7, 2.5), 1.4, 1.0,
            boxstyle="round,pad=0.05",
            facecolor=color, edgecolor="#333", alpha=0.85,
        )
        ax.add_patch(rect)
        ax.text(x, 3.0, label, ha="center", va="center", fontsize=9, color="white", fontweight="bold")
        if i < len(boxes) - 1:
            ax.annotate("", xy=(x_positions[i + 1] - 0.75, 3.0), xytext=(x + 0.75, 3.0),
                        arrowprops=dict(arrowstyle="->", color="#555", lw=1.5))

    ax.text(5, 1.2, spec.description[:120], ha="center", va="top", fontsize=8,
            style="italic", wrap=True, color="#444")
    return _to_bytes(fig)


def _architecture_diagram(spec: DiagramSpec, domain: str) -> bytes:
    fig, ax = _setup_figure(spec.title)
    color = DOMAIN_COLORS.get(domain, DOMAIN_COLORS["General"])

    layers = ["Input Layer", "Hidden Layer 1", "Hidden Layer 2", "Output Layer"]
    for i, layer in enumerate(layers):
        y = 4.5 - i * 0.9
        width = 6 - i * 0.5
        x = (10 - width) / 2
        rect = mpatches.FancyBboxPatch(
            (x, y), width, 0.6,
            boxstyle="round,pad=0.03",
            facecolor=color, edgecolor="#333", alpha=0.7 + i * 0.05,
        )
        ax.add_patch(rect)
        ax.text(5, y + 0.3, layer, ha="center", va="center", fontsize=8, color="white")

    ax.text(5, 0.8, spec.description[:120], ha="center", fontsize=8, style="italic", color="#444")
    return _to_bytes(fig)


def _comparison_diagram(spec: DiagramSpec, domain: str) -> bytes:
    fig, ax = _setup_figure(spec.title)
    colors = ["#4A90D9", "#50C878"]

    for i, (label, color) in enumerate(zip(["Approach A", "Approach B"], colors)):
        x = 2.5 + i * 4
        rect = mpatches.FancyBboxPatch(
            (x - 1.2, 2.0), 2.4, 2.5,
            boxstyle="round,pad=0.05",
            facecolor=color, edgecolor="#333", alpha=0.8,
        )
        ax.add_patch(rect)
        ax.text(x, 3.25, label, ha="center", va="center", fontsize=10, color="white", fontweight="bold")

    ax.text(5, 1.0, spec.description[:120], ha="center", fontsize=8, style="italic", color="#444")
    return _to_bytes(fig)


def _timeline_diagram(spec: DiagramSpec, domain: str) -> bytes:
    fig, ax = _setup_figure(spec.title)
    color = DOMAIN_COLORS.get(domain, DOMAIN_COLORS["General"])

    ax.plot([1, 9], [3, 3], color="#555", lw=2)
    events = ["1950s", "1980s", "2010s", "Present"]
    for i, event in enumerate(events):
        x = 1.5 + i * 2.2
        ax.plot(x, 3, "o", color=color, markersize=10)
        ax.text(x, 3.5, event, ha="center", fontsize=8, fontweight="bold")
        ax.text(x, 2.3, f"Phase {i+1}", ha="center", fontsize=7, color="#666")

    ax.text(5, 1.0, spec.description[:120], ha="center", fontsize=8, style="italic", color="#444")
    return _to_bytes(fig)


def save_diagrams_for_document(sections, output_dir: Path) -> dict[str, Path]:
    """Generate and save all diagrams, returning title -> path mapping."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    for i, section in enumerate(sections):
        domain = section.domain.value if hasattr(section.domain, "value") else str(section.domain)
        for j, diagram in enumerate(section.diagrams):
            key = f"{section.title}_{diagram.title}_{i}_{j}"
            safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in key)[:80]
            path = output_dir / f"{safe_name}.png"
            png_bytes = generate_diagram(diagram, domain)
            path.write_bytes(png_bytes)
            paths[f"{section.title}::{diagram.title}"] = path

    return paths
