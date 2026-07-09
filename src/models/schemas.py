"""Data models for the notes generation agent."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Domain(str, Enum):
    AI = "AI"
    ML = "ML"
    DL = "DL"
    GENERAL = "General"


class ColabReference(BaseModel):
    url: str
    title: Optional[str] = None
    file_id: Optional[str] = None
    extracted_code: list[str] = Field(default_factory=list)
    extracted_markdown: list[str] = Field(default_factory=list)
    fetch_error: Optional[str] = None


class CodeExample(BaseModel):
    language: str = "python"
    code: str
    explanation: str = ""
    source_colab: Optional[str] = None


class DiagramSpec(BaseModel):
    title: str
    description: str
    diagram_type: str = "flowchart"  # flowchart | architecture | comparison | timeline


class NoteSection(BaseModel):
    title: str
    domain: Domain = Domain.GENERAL
    definition: str = ""
    key_points: list[str] = Field(default_factory=list)
    detailed_explanation: str = ""
    examples: list[str] = Field(default_factory=list)
    code_examples: list[CodeExample] = Field(default_factory=list)
    diagrams: list[DiagramSpec] = Field(default_factory=list)
    colab_references: list[str] = Field(default_factory=list)
    related_topics: list[str] = Field(default_factory=list)


class NotesDocument(BaseModel):
    title: str
    subject: str = "Artificial Intelligence and Machine Learning"
    keywords: list[str] = Field(default_factory=list)
    introduction: str = ""
    sections: list[NoteSection] = Field(default_factory=list)
    summary: str = ""
    references: list[str] = Field(default_factory=list)
    colab_links: list[str] = Field(default_factory=list)


class GenerationInput(BaseModel):
    """User input for note generation."""

    topics: list[str] = Field(default_factory=list, description="Topics or keywords to cover")
    keywords: list[str] = Field(default_factory=list, description="Additional keywords")
    colab_links: list[str] = Field(default_factory=list, description="Google Colab notebook URLs")
    reference_links: list[str] = Field(default_factory=list, description="Optional reference URLs")
    title: Optional[str] = None
    domain_hint: Optional[Domain] = None
    depth: str = "detailed"

    def all_topics(self) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for item in self.topics + self.keywords:
            normalized = item.strip()
            if normalized and normalized.lower() not in seen:
                seen.add(normalized.lower())
                result.append(normalized)
        return result


class ConceptBlock(BaseModel):
    title: str
    explanation: str


class DetailedBlock(BaseModel):
    heading: str
    content: str
    bullet_points: list[str] = Field(default_factory=list)


class TopicNotes(BaseModel):
    """Rich single-topic notes document for printing."""

    topic: str
    domain: Domain = Domain.GENERAL
    keywords: list[str] = Field(default_factory=list)
    overview: str = ""
    definition: str = ""
    intuition: str = ""
    key_concepts: list[ConceptBlock] = Field(default_factory=list)
    detailed_sections: list[DetailedBlock] = Field(default_factory=list)
    code_examples: list[CodeExample] = Field(default_factory=list)
    applications: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
    summary: str = ""
    further_reading: list[str] = Field(default_factory=list)
    reference_links: list[str] = Field(default_factory=list)
