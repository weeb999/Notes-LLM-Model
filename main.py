#!/usr/bin/env python3
"""
Notes Generation Agent — CLI entry point.

Generate detailed AI/ML/DL study notes as PDF from topics, keywords, and Colab links.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.agent.notes_agent import NotesGenerationAgent, Settings
from src.models.schemas import Domain, GenerationInput

app = typer.Typer(
    name="notes-agent",
    help="Generate detailed AI/ML/DL study notes as PDF from topics and Colab links.",
    add_completion=False,
)
console = Console()


@app.command()
def generate(
    topics: Optional[list[str]] = typer.Option(
        None, "--topic", "-t", help="Topic or keyword (repeatable)"
    ),
    colab: Optional[list[str]] = typer.Option(
        None, "--colab", "-c", help="Google Colab URL (repeatable)"
    ),
    input_file: Optional[Path] = typer.Option(
        None, "--input", "-i", help="YAML/JSON input file with topics and colab links"
    ),
    title: Optional[str] = typer.Option(None, "--title", help="Custom document title"),
    domain: Optional[Domain] = typer.Option(None, "--domain", help="Domain hint: AI, ML, or DL"),
    depth: str = typer.Option("detailed", "--depth", help="Note depth: concise, standard, detailed"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output PDF filename"),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Config file path"),
):
    """Generate PDF study notes from topics, keywords, and Colab links."""

    if input_file:
        with open(input_file, encoding="utf-8") as f:
            if input_file.suffix in (".yaml", ".yml"):
                data = yaml.safe_load(f)
            else:
                data = json.load(f)
        gen_input = GenerationInput.model_validate(data)
    elif topics:
        gen_input = GenerationInput(
            topics=topics,
            colab_links=colab or [],
            title=title,
            domain_hint=domain,
            depth=depth,
        )
    else:
        console.print("[red]Error:[/red] Provide --topic/-t or --input/-i")
        raise typer.Exit(1)

    if title and not input_file:
        gen_input.title = title
    if colab and not input_file:
        gen_input.colab_links = list(set(gen_input.colab_links + colab))

    console.print(Panel.fit(
        "[bold]Notes Generation Agent[/bold]\n"
        f"Subject: AI / ML / DL\n"
        f"Topics: {', '.join(gen_input.all_topics()) or '(none)'}\n"
        f"Colab links: {len(gen_input.colab_links)}",
        border_style="blue",
    ))

    agent = NotesGenerationAgent(config_path=config)
    with console.status("[bold green]Generating notes..."):
        result = agent.run(gen_input, output_filename=output)

    table = Table(show_header=False, box=None)
    table.add_row("PDF", f"[green]{result['pdf_path']}[/green]")
    table.add_row("JSON", result["json_path"])
    table.add_row("Sections", str(result["sections_count"]))
    table.add_row("Colab fetched", f"{result['colab_fetched']}/{result['colab_total']}")
    table.add_row("LLM", "Yes" if result["llm_used"] else "Fallback mode")

    console.print(Panel(table, title="[bold green]Done![/bold green]", border_style="green"))


@app.command()
def init():
    """Create example input file and .env from templates."""
    examples_dir = Path("examples")
    examples_dir.mkdir(exist_ok=True)

    example_input = {
        "title": "AI, ML & Deep Learning — Comprehensive Notes",
        "topics": [
            "Introduction to Artificial Intelligence",
            "Supervised Learning",
            "Neural Networks and Backpropagation",
            "Convolutional Neural Networks",
        ],
        "keywords": [
            "gradient descent",
            "loss function",
            "overfitting",
            "TensorFlow",
        ],
        "colab_links": [
            "https://colab.research.google.com/drive/YOUR_NOTEBOOK_ID",
        ],
        "depth": "detailed",
    }

    example_path = examples_dir / "sample_input.yaml"
    with open(example_path, "w", encoding="utf-8") as f:
        yaml.dump(example_input, f, default_flow_style=False, sort_keys=False)

    env_example = Path(".env.example")
    env_path = Path(".env")
    if env_example.exists() and not env_path.exists():
        env_path.write_text(env_example.read_text(encoding="utf-8"), encoding="utf-8")

    console.print(f"[green]Created[/green] {example_path}")
    if env_path.exists():
        console.print(f"[green]Created[/green] {env_path}")
    console.print("\nNext steps:")
    console.print("  1. pip install -r requirements.txt")
    console.print("  2. Set OPENAI_API_KEY in .env")
    console.print("  3. Edit examples/sample_input.yaml with your topics and Colab links")
    console.print("  4. python main.py generate -i examples/sample_input.yaml")


if __name__ == "__main__":
    app()
