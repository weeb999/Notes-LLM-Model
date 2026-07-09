"""In-memory single-topic notes generation service."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env file using absolute path relative to project root
PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")

from src.colab.parser import fetch_colab_content
from src.content.topic_generator import TopicNotesGenerator
from src.models.schemas import ColabReference, Domain, TopicNotes
from src.render.html_renderer import render_topic_html
from src.render.pdf_renderer import html_to_pdf_bytes


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-2.5-flash"


def _parse_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _parse_keywords(text: str) -> list[str]:
    if not text.strip():
        return []
    parts = re.split(r"[,;\n]+", text)
    return [p.strip() for p in parts if p.strip()]


def _safe_filename(topic: str) -> str:
    name = re.sub(r"[^\w\s-]", "", topic).strip().replace(" ", "_")
    return (name[:60] or "study_notes") + ".pdf"


@dataclass
class GeneratedNotes:
    notes: TopicNotes
    html: str
    pdf_bytes: bytes
    filename: str


class TopicNotesService:
    """Generate one topic's notes entirely in memory."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or Settings()
        self.generator = TopicNotesGenerator(
            api_key=self.settings.gemini_api_key,
            model=self.settings.gemini_model,
        )

    def generate(
        self,
        topic: str,
        keywords: list[str],
        reference_links: list[str],
        domain_hint: Optional[Domain] = None,
        fetch_references: bool = True,
    ) -> GeneratedNotes:
        topic = topic.strip()
        if not topic:
            raise ValueError("Topic name is required.")

        colab_refs: list[ColabReference] = []
        if fetch_references:
            for link in reference_links[:3]:
                if "colab" in link or "drive.google" in link:
                    colab_refs.append(fetch_colab_content(link, timeout=20))

        notes = self.generator.generate(
            topic=topic,
            keywords=keywords,
            reference_links=reference_links,
            colab_refs=colab_refs,
            domain_hint=domain_hint,
        )

        html = render_topic_html(notes)
        pdf_bytes = html_to_pdf_bytes(html)

        return GeneratedNotes(
            notes=notes,
            html=html,
            pdf_bytes=pdf_bytes,
            filename=_safe_filename(topic),
        )

    @staticmethod
    def parse_keywords(text: str) -> list[str]:
        return _parse_keywords(text)

    @staticmethod
    def parse_links(text: str) -> list[str]:
        return _parse_lines(text)
