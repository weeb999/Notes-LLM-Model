"""Convert HTML to PDF bytes in memory."""

from __future__ import annotations

import io
import re

from xhtml2pdf import pisa


def _sanitize_for_pdf(html: str) -> str:
    """Strip CSS/features that break xhtml2pdf rendering."""
    html = re.sub(r"border-radius:\s*[^;]+;", "", html)
    html = re.sub(r"display:\s*inline-block;", "", html)
    html = re.sub(r"box-sizing:\s*border-box;", "", html)
    html = re.sub(r"word-break:\s*break-all;", "", html)
    html = re.sub(r"overflow-x:\s*auto;", "", html)
    html = re.sub(r"page-break-inside:\s*avoid;", "", html)
    return html


def html_to_pdf_bytes(html: str) -> bytes:
    """Render HTML string to PDF bytes without writing to disk."""
    html = _sanitize_for_pdf(html)
    buffer = io.BytesIO()
    result = pisa.CreatePDF(html, dest=buffer, encoding="utf-8")

    if result.err:
        raise RuntimeError(f"PDF generation failed with {result.err} error(s)")

    return buffer.getvalue()
