"""Generate structured notes content using LLM."""

from __future__ import annotations

import json
import os
import re
from typing import Optional

from openai import OpenAI

from src.content.prompts import COLAB_CONTEXT_TEMPLATE, SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from src.models.schemas import ColabReference, GenerationInput, NotesDocument, NoteSection


def _build_colab_context(refs: list[ColabReference]) -> str:
    if not refs:
        return "No Colab notebooks provided."

    parts: list[str] = []
    for ref in refs:
        status = "Fetched successfully" if not ref.fetch_error else ref.fetch_error
        markdown = "\n".join(ref.extracted_markdown[:5]) or "(none)"
        code = "\n---\n".join(ref.extracted_code[:5]) or "(none)"
        parts.append(
            COLAB_CONTEXT_TEMPLATE.format(
                url=ref.url,
                title=ref.title or "Untitled",
                status=status,
                markdown=markdown[:3000],
                code=code[:5000],
            )
        )
    return "\n".join(parts)


def _extract_json(text: str) -> dict:
    """Extract JSON from LLM response, handling markdown fences."""
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if fence_match:
        text = fence_match.group(1)

    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        text = text[start:end]

    return json.loads(text)


class ContentGenerator:
    """Generates structured notes using OpenAI API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        max_tokens: int = 8000,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.max_tokens = max_tokens
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    @property
    def is_available(self) -> bool:
        return bool(self.api_key and self.client)

    def generate(
        self,
        gen_input: GenerationInput,
        colab_refs: list[ColabReference],
    ) -> NotesDocument:
        if not self.is_available:
            return self._generate_fallback(gen_input, colab_refs)

        topics_str = "\n".join(f"- {t}" for t in gen_input.all_topics()) or "- General AI/ML/DL overview"
        colab_context = _build_colab_context(colab_refs)

        user_prompt = USER_PROMPT_TEMPLATE.format(
            topics=topics_str,
            colab_context=colab_context,
            depth=gen_input.depth,
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=self.max_tokens,
            temperature=0.7,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content or "{}"
        data = _extract_json(raw)

        if gen_input.title:
            data["title"] = gen_input.title

        data["colab_links"] = list(
            set(data.get("colab_links", []) + gen_input.colab_links)
        )

        return NotesDocument.model_validate(data)

    def _generate_fallback(
        self,
        gen_input: GenerationInput,
        colab_refs: list[ColabReference],
    ) -> NotesDocument:
        """Template-based fallback when no API key is configured."""
        topics = gen_input.all_topics() or ["Introduction to AI, ML, and DL"]
        title = gen_input.title or f"Study Notes: {', '.join(topics[:3])}"

        sections: list[NoteSection] = []

        fetched_refs = [r for r in colab_refs if not r.fetch_error]
        if fetched_refs:
            for ref in fetched_refs:
                topic = ref.title or f"Notebook {ref.file_id[:8] if ref.file_id else 'unknown'}"
                domain = self._infer_domain(topic)
                code_examples = []
                for code in ref.extracted_code[:3]:
                    code_examples.append(
                        {
                            "language": "python",
                            "code": code[:2000],
                            "explanation": f"Code from Colab: {topic}",
                            "source_colab": ref.url,
                        }
                    )

                markdown_summary = " ".join(ref.extracted_markdown[:2])[:500]
                sections.append(
                    NoteSection(
                        title=topic,
                        domain=domain,
                        definition=self._default_definition(topic, domain),
                        key_points=self._default_key_points(topic, domain),
                        detailed_explanation=(
                            markdown_summary
                            if markdown_summary
                            else self._default_explanation(topic, domain)
                        ),
                        examples=[f"Hands-on implementation in Colab: {topic}"],
                        code_examples=code_examples,
                        diagrams=[
                            {
                                "title": f"{topic} Overview",
                                "description": f"Visual overview of {topic} concepts and workflow",
                                "diagram_type": "flowchart",
                            }
                        ],
                        colab_references=[ref.url],
                        related_topics=[t for t in topics if t.lower() not in topic.lower()][:3],
                    )
                )

        for topic in topics:
            if any(topic.lower() in s.title.lower() or s.title.lower() in topic.lower() for s in sections):
                continue
            domain = self._infer_domain(topic)
            code_examples = []

            for ref in fetched_refs:
                for code in ref.extracted_code[:2]:
                    if any(kw.lower() in code.lower() for kw in topic.split() if len(kw) > 3):
                        code_examples.append(
                            {
                                "language": "python",
                                "code": code[:1500],
                                "explanation": f"Code from Colab notebook related to {topic}",
                                "source_colab": ref.url,
                            }
                        )

            sections.append(
                NoteSection(
                    title=topic,
                    domain=domain,
                    definition=self._default_definition(topic, domain),
                    key_points=self._default_key_points(topic, domain),
                    detailed_explanation=self._default_explanation(topic, domain),
                    examples=[f"Practical application of {topic} in industry and research"],
                    code_examples=code_examples,
                    diagrams=[
                        {
                            "title": f"{topic} Overview",
                            "description": f"Visual overview of {topic} concepts and workflow",
                            "diagram_type": "flowchart",
                        }
                    ],
                    colab_references=[r.url for r in fetched_refs],
                    related_topics=[t for t in topics if t != topic][:3],
                )
            )

        return NotesDocument(
            title=title,
            keywords=topics,
            introduction=(
                "These notes cover key concepts in Artificial Intelligence, Machine Learning, "
                "and Deep Learning. Each section provides definitions, explanations, examples, "
                "and code references from the provided Colab notebooks."
            ),
            sections=sections,
            summary="Review the key definitions, practice the code examples in Colab, and explore related topics.",
            references=[
                "Goodfellow, Bengio & Courville - Deep Learning",
                "Bishop - Pattern Recognition and Machine Learning",
                "Scikit-learn Documentation",
                "TensorFlow / PyTorch Documentation",
            ],
            colab_links=gen_input.colab_links,
        )

    @staticmethod
    def _infer_domain(topic: str) -> str:
        topic_lower = topic.lower()
        dl_keywords = ["neural", "deep", "cnn", "rnn", "lstm", "transformer", "backprop", "gradient"]
        ml_keywords = ["regression", "classification", "clustering", "svm", "random forest", "xgboost", "feature"]

        if any(kw in topic_lower for kw in dl_keywords):
            return "DL"
        if any(kw in topic_lower for kw in ml_keywords):
            return "ML"
        if any(kw in topic_lower for kw in ["search", "logic", "expert", "knowledge", "nlp", "vision"]):
            return "AI"
        return "General"

    @staticmethod
    def _default_definition(topic: str, domain: str) -> str:
        definitions = {
            "AI": f"{topic} is a concept within Artificial Intelligence involving intelligent behavior simulation.",
            "ML": f"{topic} is a Machine Learning technique for learning patterns from data.",
            "DL": f"{topic} is a Deep Learning approach using multi-layer neural networks.",
        }
        return definitions.get(domain, f"{topic} is a fundamental concept in AI/ML/DL.")

    @staticmethod
    def _default_key_points(topic: str, domain: str) -> list[str]:
        return [
            f"Core principles of {topic}",
            f"Mathematical and algorithmic foundations",
            f"Practical implementation considerations",
            f"Common applications in {domain} systems",
        ]

    @staticmethod
    def _default_explanation(topic: str, domain: str) -> str:
        return (
            f"{topic} plays a significant role in modern {domain} systems. "
            f"Understanding its theoretical foundations helps in selecting appropriate "
            f"algorithms and architectures. Implementation typically involves preprocessing "
            f"data, choosing model parameters, training, and evaluation. "
            f"Refer to the linked Colab notebooks for hands-on code examples."
        )
