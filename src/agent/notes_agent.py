"""Main notes generation agent orchestrator."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.colab.parser import fetch_all_colab_links, parse_local_notebook
from src.content.generator import ContentGenerator
from src.models.schemas import ColabReference, GenerationInput, NotesDocument
from src.pdf.builder import NotesPDFBuilder
from src.pdf.diagrams import save_diagrams_for_document


PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    output_dir: str = "output"


def load_config(config_path: str | Path = "config.yaml") -> dict:
    path = Path(config_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


class NotesGenerationAgent:
    """
    Orchestrates the full notes generation pipeline:
    1. Parse input (topics, keywords, Colab links)
    2. Fetch Colab notebook content
    3. Generate structured notes via LLM
    4. Create diagrams and PDF output
    """

    def __init__(
        self,
        config_path: str | Path = "config.yaml",
        settings: Optional[Settings] = None,
    ):
        self.config = load_config(config_path)
        self.settings = settings or Settings()
        gen_config = self.config.get("generation", {})
        pdf_config = self.config.get("pdf", {})

        self.content_generator = ContentGenerator(
            api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
            max_tokens=gen_config.get("max_tokens", 8000),
        )
        self.pdf_builder = NotesPDFBuilder(
            margin_cm=pdf_config.get("margin_cm", 2.0),
            include_toc=pdf_config.get("include_toc", True),
            include_page_numbers=pdf_config.get("include_page_numbers", True),
        )
        self.output_dir = Path(self.settings.output_dir)
        self.colab_timeout = self.config.get("colab", {}).get("fetch_timeout", 30)

    def run(
        self,
        gen_input: GenerationInput,
        output_filename: Optional[str] = None,
    ) -> dict:
        """
        Execute the full pipeline and return result metadata.
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        colab_refs = self._fetch_colab_content(gen_input)

        if not self.content_generator.is_available:
            print("Note: OPENAI_API_KEY not set. Using template-based fallback generation.")

        document = self.content_generator.generate(gen_input, colab_refs)

        safe_title = "".join(c if c.isalnum() or c in " -_" else "" for c in document.title)[:60].strip()
        pdf_name = output_filename or f"{safe_title}_{run_id}.pdf"
        pdf_path = self.output_dir / pdf_name

        diagram_dir = self.output_dir / f"_diagrams_{run_id}"
        diagram_paths = save_diagrams_for_document(document.sections, diagram_dir)

        self.pdf_builder.build(document, pdf_path, diagram_paths)

        json_path = self.output_dir / f"{Path(pdf_name).stem}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(document.model_dump(), f, indent=2, default=str)

        return {
            "success": True,
            "pdf_path": str(pdf_path.resolve()),
            "json_path": str(json_path.resolve()),
            "title": document.title,
            "sections_count": len(document.sections),
            "colab_fetched": sum(1 for r in colab_refs if not r.fetch_error),
            "colab_total": len(colab_refs),
            "llm_used": self.content_generator.is_available,
        }

    def _fetch_colab_content(self, gen_input: GenerationInput) -> list[ColabReference]:
        refs: list[ColabReference] = []

        for link in gen_input.colab_links:
            link = link.strip()
            if link.endswith(".ipynb") and Path(link).exists():
                refs.append(parse_local_notebook(link))
            else:
                refs.extend(fetch_all_colab_links([link], self.colab_timeout))

        return refs

    @classmethod
    def from_input_file(cls, input_path: str | Path, **kwargs) -> tuple["NotesGenerationAgent", GenerationInput]:
        """Load agent and validated input from a YAML/JSON input file."""
        path = Path(input_path)
        with open(path, encoding="utf-8") as f:
            if path.suffix in (".yaml", ".yml"):
                data = yaml.safe_load(f)
            else:
                data = json.load(f)

        agent = cls(**kwargs)
        gen_input = GenerationInput.model_validate(data)
        return agent, gen_input
