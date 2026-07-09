"""Generate rich single-topic notes using Google Gemini."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Optional

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from src.content.prompts import SINGLE_TOPIC_SYSTEM, SINGLE_TOPIC_USER
from src.models.schemas import ColabReference, Domain, TopicNotes

DEFAULT_MODEL = "gemini-2.5-flash"
FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash-lite",
    "gemini-1.5-flash",
    "gemini-2.0-flash",
]


def _extract_json(text: str) -> dict:
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if fence_match:
        text = fence_match.group(1)
    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        text = text[start:end]
    return json.loads(text)


def _code_hints_from_refs(refs: list[ColabReference], max_snippets: int = 3) -> str:
    hints: list[str] = []
    for ref in refs:
        if ref.fetch_error:
            continue
        for code in ref.extracted_code[:2]:
            hints.append(f"# From {ref.title or ref.url}\n{code[:1200]}")
            if len(hints) >= max_snippets:
                break
        if len(hints) >= max_snippets:
            break
    return "\n\n---\n\n".join(hints) if hints else "None provided."


class TopicNotesGenerator:
    """Generates one rich topic document via Google Gemini."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = DEFAULT_MODEL,
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        self.client = genai.Client(api_key=self.api_key) if self.api_key else None

    @property
    def is_available(self) -> bool:
        return bool(self.api_key and self.client)

    def _call_gemini(self, prompt: str) -> str:
        models = [self.model] + [m for m in FALLBACK_MODELS if m != self.model]
        last_error: Exception | None = None

        for model in models:
            for attempt in range(2):
                try:
                    response = self.client.models.generate_content(
                        model=model,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.6,
                            response_mime_type="application/json",
                        ),
                    )
                    if response.text:
                        self.model = model
                        return response.text
                except ClientError as exc:
                    last_error = exc
                    if exc.code == 429 and attempt == 0:
                        time.sleep(12)
                        continue
                    if exc.code in (429, 404):
                        break
                    raise
                except Exception as exc:
                    last_error = exc
                    break

        if last_error:
            if isinstance(last_error, ClientError) and last_error.code == 429:
                raise RuntimeError(
                    "Gemini API quota exceeded. Wait a minute and retry, "
                    "or check billing at https://ai.google.dev/"
                ) from last_error
            raise RuntimeError(f"Gemini API error: {last_error}") from last_error

        raise RuntimeError("Gemini returned an empty response.")

    def generate(
        self,
        topic: str,
        keywords: list[str],
        reference_links: list[str],
        colab_refs: list[ColabReference],
        domain_hint: Optional[Domain] = None,
    ) -> TopicNotes:
        if not self.is_available:
            raise RuntimeError(
                "Gemini API key is required. Set GEMINI_API_KEY in your .env file."
            )

        user_prompt = SINGLE_TOPIC_USER.format(
            topic=topic,
            keywords=", ".join(keywords) if keywords else "none",
            domain_hint=domain_hint.value if domain_hint else "auto-detect",
            reference_links="\n".join(reference_links) if reference_links else "none",
            code_hints=_code_hints_from_refs(colab_refs),
        )

        raw = self._call_gemini(f"{SINGLE_TOPIC_SYSTEM}\n\n{user_prompt}")
        data = _extract_json(raw)
        data["reference_links"] = list(
            set(data.get("reference_links", []) + reference_links)
        )
        if keywords:
            data["keywords"] = list(set(data.get("keywords", []) + keywords))

        return TopicNotes.model_validate(data)
