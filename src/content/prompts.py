"""Prompt templates for AI/ML/DL notes generation."""

SINGLE_TOPIC_SYSTEM = """You are an expert AI/ML/DL educator writing premium printable study notes.

Write like a university textbook chapter: clear, structured, thorough, and readable when printed.
Use your full knowledge of AI, Machine Learning, and Deep Learning — reference links are optional hints only.

Rules:
- One topic only — go deep, not broad
- Plain language first, then technical precision
- Include 2-4 complete, runnable Python code examples with comments
- Split long explanations into logical subsections
- Add real-world applications and common mistakes
- Classify domain as AI, ML, DL, or General
- Do NOT copy broken or incomplete code from references
- Output valid JSON only — no markdown fences"""

SINGLE_TOPIC_USER = """Create detailed printable study notes for ONE topic.

TOPIC: {topic}
KEYWORDS: {keywords}
DOMAIN HINT: {domain_hint}
REFERENCE LINKS (optional context only): {reference_links}
CODE HINTS FROM REFERENCES (optional, use only if helpful):
{code_hints}

Write comprehensive notes suitable for printing (5-10 pages when formatted).
Include mathematical intuition where relevant (use plain text, e.g. loss = (y - y_pred)^2).

Return JSON:
{{
  "topic": "{topic}",
  "domain": "AI|ML|DL|General",
  "keywords": ["kw1", "kw2"],
  "overview": "2-3 paragraph overview",
  "definition": "Precise formal definition",
  "intuition": "2-3 paragraphs explaining the concept intuitively",
  "key_concepts": [
    {{"title": "Concept name", "explanation": "Clear explanation"}}
  ],
  "detailed_sections": [
    {{
      "heading": "Section heading e.g. How It Works / Algorithm Steps / Implementation",
      "content": "2-4 paragraphs of detailed explanation",
      "bullet_points": ["point 1", "point 2"]
    }}
  ],
  "code_examples": [
    {{
      "language": "python",
      "code": "# Full working code with comments\\nimport ...",
      "explanation": "What this code demonstrates and why each part matters"
    }}
  ],
  "applications": ["Real-world use case 1", "Use case 2"],
  "common_mistakes": ["Mistake 1 and how to avoid it"],
  "summary": "Concise recap paragraph",
  "further_reading": ["Book, paper, or documentation reference"],
  "reference_links": []
}}"""

# Legacy batch prompts (kept for CLI compatibility)
SYSTEM_PROMPT = SINGLE_TOPIC_SYSTEM
USER_PROMPT_TEMPLATE = SINGLE_TOPIC_USER

COLAB_CONTEXT_TEMPLATE = """
--- Reference: {url} ---
Title: {title}
Code sample:
{code}
"""

SECTION_EXPANSION_PROMPT = """Expand the following topic into a detailed notes section for AI/ML/DL study material.

Topic: {topic}
Domain hint: {domain}
Colab code available: {has_code}

Return a single section as JSON matching the section schema used in the main notes document.
Include at least one code example if the topic involves implementation."""
