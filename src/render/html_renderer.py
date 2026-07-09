"""Render TopicNotes to beautiful printable HTML."""

from __future__ import annotations

import html
from datetime import datetime

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer, get_lexer_by_name
from pygments.util import ClassNotFound

from src.models.schemas import TopicNotes

DOMAIN_COLORS = {
    "AI": "#2563eb",
    "ML": "#059669",
    "DL": "#7c3aed",
    "General": "#d97706",
}


def _esc(text: str) -> str:
  return html.escape(_normalize_quotes(text or ""))


def _normalize_quotes(text: str) -> str:
  """Normalize typographic quotes and common punctuation to plain ASCII.

  This prevents curly/smart quotes and unusual unicode punctuation from
  rendering inconsistently in PDF output.
  """
  if not text:
    return text
  # Replace common typographic variants with ASCII equivalents
  replacements = {
    '\u2018': "'",
    '\u2019': "'",
    '\u201A': "'",
    '\u201B': "'",
    '\u201C': '"',
    '\u201D': '"',
    '\u201E': '"',
    '\u201F': '"',
    '\u2013': '-',
    '\u2014': '-',
    '\u2010': '-',
    '\u2011': '-',
    '\u00A0': ' ',
  }
  for k, v in replacements.items():
    text = text.replace(k, v)
  return text


def _highlight_code(code: str, language: str = "python") -> str:
  try:
    lexer = get_lexer_by_name(language)
  except ClassNotFound:
    lexer = PythonLexer()
  formatter = HtmlFormatter(
    style="friendly",
    noclasses=True,
    linenos="table",
    linenostart=1,
    wrapcode=True,
  )
  return highlight(code, lexer, formatter)


def _paragraphs(text: str) -> str:
    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
    return "".join(f"<p>{_esc(p)}</p>" for p in parts)


def render_topic_html(notes: TopicNotes) -> str:
    domain = notes.domain.value if hasattr(notes.domain, "value") else str(notes.domain)
    accent = DOMAIN_COLORS.get(domain, DOMAIN_COLORS["General"])
    date_str = datetime.now().strftime("%B %d, %Y")

    keywords_html = ""
    if notes.keywords:
        tags = "".join(f'<span class="tag">{_esc(k)}</span>' for k in notes.keywords)
        keywords_html = f'<div class="tags">{tags}</div>'

    key_concepts_html = ""
    if notes.key_concepts:
        items = "".join(
            f'<div class="concept-card">'
            f'<h4>{_esc(c.title)}</h4>'
            f'<p>{_esc(c.explanation)}</p></div>'
            for c in notes.key_concepts
        )
        key_concepts_html = f'<section><h2>Key Concepts</h2><div class="concept-grid">{items}</div></section>'

    sections_html = ""
    for sec in notes.detailed_sections:
        bullets = ""
        if sec.bullet_points:
            li = "".join(f"<li>{_esc(b)}</li>" for b in sec.bullet_points)
            bullets = f"<ul>{li}</ul>"
        sections_html += (
            f'<section class="detail-section">'
            f"<h2>{_esc(sec.heading)}</h2>"
            f"{_paragraphs(sec.content)}"
            f"{bullets}"
            f"</section>"
        )

    code_html = ""
    for i, ex in enumerate(notes.code_examples, 1):
        highlighted = _highlight_code(ex.code, ex.language)
        code_html += (
            f'<div class="code-block">'
            f'<div class="code-header">Example {i} — {_esc(ex.language)}</div>'
            f'<p class="code-desc">{_esc(ex.explanation)}</p>'
            f"{highlighted}"
            f"</div>"
        )

    applications_html = ""
    if notes.applications:
        li = "".join(f"<li>{_esc(a)}</li>" for a in notes.applications)
        applications_html = f'<section><h2>Real-World Applications</h2><ul class="check-list">{li}</ul></section>'

    mistakes_html = ""
    if notes.common_mistakes:
        li = "".join(f"<li>{_esc(m)}</li>" for m in notes.common_mistakes)
        mistakes_html = f'<section><h2>Common Mistakes</h2><ul class="warn-list">{li}</ul></section>'

    reading_html = ""
    if notes.further_reading:
        li = "".join(f"<li>{_esc(r)}</li>" for r in notes.further_reading)
        reading_html = f"<section><h2>Further Reading</h2><ul>{li}</ul></section>"

    links_html = ""
    if notes.reference_links:
        li = "".join(
            f'<li><a href="{_esc(l)}">{_esc(l)}</a></li>' for l in notes.reference_links
        )
        links_html = f'<section><h2>Reference Links</h2><ul class="links">{li}</ul></section>'

    pygments_css = HtmlFormatter(style="friendly").get_style_defs(".codehilite")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>{_esc(notes.topic)} — Study Notes</title>
<style>
{pygments_css}

@page {{
  size: A4;
  margin: 2cm;
}}

* {{ box-sizing: border-box; margin: 0; padding: 0; }}

body {{
  font-family: Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.5;
  color: #1a1a1a;
  background: #fff;
  max-width: 820px;
  margin: 0 auto;
  padding: 30px 36px;
}}

.cover {{
  text-align: center;
  padding: 40px 0 32px;
  border-bottom: 3px solid {accent};
  margin-bottom: 32px;
}}

.cover .domain {{
  display: inline;
  background: {accent};
  color: #fff;
  font-family: Helvetica, Arial, sans-serif;
  font-size: 8.5pt;
  font-weight: bold;
  padding: 4px 12px;
  border-radius: 14px;
  margin-bottom: 14px;
}}

.cover h1 {{
  font-family: Helvetica, Arial, sans-serif;
  font-size: 24pt;
  font-weight: 700;
  color: #111;
  margin-bottom: 8px;
  line-height: 1.2;
}}

.cover .meta {{
  font-family: Helvetica, Arial, sans-serif;
  font-size: 9.5pt;
  color: #55606a;
}}

.tags {{ margin-top: 12px; text-align: center; }}
.tag {{
  display: inline-block;
  background: #f1f5f9;
  color: #475569;
  font-family: Helvetica, Arial, sans-serif;
  font-size: 8.5pt;
  padding: 4px 10px;
  border-radius: 10px;
  margin: 3px 4px 3px 0;
}}

section {{ margin-bottom: 24px; page-break-inside: avoid; }}

h2 {{
  font-family: Helvetica, Arial, sans-serif;
  font-size: 14.5pt;
  font-weight: 700;
  color: {accent};
  border-left: 4px solid {accent};
  padding-left: 12px;
  margin-bottom: 12px;
  margin-top: 6px;
}}

h4 {{
  font-family: Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  font-weight: 600;
  color: #222;
  margin-bottom: 6px;
}}

p {{ margin-bottom: 10px; text-align: justify; }}

.definition-box {{
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-left: 4px solid {accent};
  padding: 16px 18px;
  border-radius: 6px;
  font-style: italic;
  margin-bottom: 24px;
}}

.concept-grid {{ display: block; }}
.concept-card {{
  background: #fafafa;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  padding: 14px 16px;
  margin-bottom: 10px;
}}

ul {{ margin: 8px 0 12px 24px; }}
li {{ margin-bottom: 6px; list-style-type: disc; }}

.code-block {{
  margin: 16px 0 24px;
  page-break-inside: avoid;
}}

.code-header {{
  font-family: Helvetica, Arial, sans-serif;
  font-size: 9pt;
  font-weight: 600;
  color: #475569;
  background: #e2e8f0;
  padding: 7px 12px;
  border-radius: 6px 6px 0 0;
}}

.code-desc {{
  font-family: Helvetica, Arial, sans-serif;
  font-size: 9.25pt;
  color: #555;
  background: #f8fafc;
  padding: 9px 12px;
  border-left: 1px solid #e2e8f0;
  border-right: 1px solid #e2e8f0;
  margin-bottom: 0 !important;
}}

.codehilite {{
  font-family: Courier, monospace;
  font-size: 8.5pt;
  line-height: 1.45;
  background: #fafafa;
  border: 1px solid #e2e8f0;
  border-radius: 0 0 6px 6px;
  overflow-x: auto;
  padding: 0;
}}

.codehilite pre {{ margin: 0; padding: 12px; white-space: pre; word-wrap: normal; }}

.summary-box {{
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 8px;
  padding: 20px 22px;
  margin-top: 8px;
}}

.links a {{ color: {accent}; word-break: break-all; text-decoration: none; }}

.footer {{
  text-align: center;
  font-family: Helvetica, Arial, sans-serif;
  font-size: 8pt;
  color: #999;
  margin-top: 32px;
  padding-top: 16px;
  border-top: 1px solid #e5e7eb;
}}
</style>
</head>
<body>

<div class="cover">
  <div class="domain">{_esc(domain)}</div>
  <h1>{_esc(notes.topic)}</h1>
  <div class="meta">AI / ML / DL Study Notes &nbsp;·&nbsp; {date_str}</div>
  {keywords_html}
</div>

<section>
  <h2>Overview</h2>
  {_paragraphs(notes.overview)}
</section>

<div class="definition-box">
  <strong>Definition:</strong> {_esc(notes.definition)}
</div>

<section>
  <h2>Intuition</h2>
  {_paragraphs(notes.intuition)}
</section>

{key_concepts_html}
{sections_html}
{code_html}
{applications_html}
{mistakes_html}

<section>
  <h2>Summary</h2>
  <div class="summary-box">{_paragraphs(notes.summary)}</div>
</section>

{reading_html}
{links_html}

<div class="footer">Generated by Notes Generation Agent · Artificial Intelligence &amp; Machine Learning</div>

</body>
</html>"""
