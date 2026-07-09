"""Build formatted PDF notes from structured content."""

from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Optional

from pygments import highlight
from pygments.formatters import ImageFormatter
from pygments.lexers import PythonLexer, get_lexer_by_name
from pygments.util import ClassNotFound
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

from src.models.schemas import NotesDocument
from src.pdf.diagrams import save_diagrams_for_document

DOMAIN_COLORS_HEX = {
    "AI": colors.HexColor("#4A90D9"),
    "ML": colors.HexColor("#50C878"),
    "DL": colors.HexColor("#9B59B6"),
    "General": colors.HexColor("#E67E22"),
}


class NotesPDFBuilder:
    """Generates professional PDF study notes."""

    def __init__(
        self,
        page_size=A4,
        margin_cm: float = 2.0,
        include_toc: bool = True,
        include_page_numbers: bool = True,
    ):
        self.page_size = page_size
        self.margin = margin_cm * cm
        self.include_toc = include_toc
        self.include_page_numbers = include_page_numbers
        self.styles = self._build_styles()

    def _build_styles(self) -> dict:
        base = getSampleStyleSheet()
        return {
            "title": ParagraphStyle(
                "NotesTitle",
                parent=base["Title"],
                fontSize=24,
                spaceAfter=20,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#1a1a2e"),
            ),
            "subtitle": ParagraphStyle(
                "NotesSubtitle",
                parent=base["Normal"],
                fontSize=12,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#555"),
            ),
            "heading1": ParagraphStyle(
                "H1",
                parent=base["Heading1"],
                fontSize=16,
                spaceBefore=20,
                spaceAfter=10,
                textColor=colors.HexColor("#1a1a2e"),
            ),
            "heading2": ParagraphStyle(
                "H2",
                parent=base["Heading2"],
                fontSize=13,
                spaceBefore=14,
                spaceAfter=8,
                textColor=colors.HexColor("#2d3436"),
            ),
            "body": ParagraphStyle(
                "Body",
                parent=base["Normal"],
                fontSize=11,
                leading=16,
                alignment=TA_JUSTIFY,
                spaceAfter=8,
            ),
            "bullet": ParagraphStyle(
                "Bullet",
                parent=base["Normal"],
                fontSize=10,
                leading=14,
                leftIndent=20,
                spaceAfter=4,
            ),
            "code_caption": ParagraphStyle(
                "CodeCaption",
                parent=base["Normal"],
                fontSize=9,
                textColor=colors.HexColor("#666"),
                spaceAfter=6,
                fontName="Helvetica-Oblique",
            ),
            "link": ParagraphStyle(
                "Link",
                parent=base["Normal"],
                fontSize=9,
                textColor=colors.HexColor("#2563eb"),
                spaceAfter=4,
            ),
            "domain_badge": ParagraphStyle(
                "DomainBadge",
                parent=base["Normal"],
                fontSize=9,
                textColor=colors.white,
            ),
            "footer": ParagraphStyle(
                "Footer",
                parent=base["Normal"],
                fontSize=8,
                textColor=colors.HexColor("#999"),
                alignment=TA_CENTER,
            ),
        }

    def build(
        self,
        document: NotesDocument,
        output_path: str | Path,
        diagram_paths: Optional[dict[str, Path]] = None,
    ) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if diagram_paths is None:
            temp_dir = output_path.parent / "_diagrams"
            diagram_paths = save_diagrams_for_document(document.sections, temp_dir)

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=self.page_size,
            leftMargin=self.margin,
            rightMargin=self.margin,
            topMargin=self.margin,
            bottomMargin=self.margin,
            title=document.title,
            author="Notes Generation Agent",
        )

        story = self._build_story(document, diagram_paths)

        doc.build(
            story,
            onFirstPage=self._page_header_footer,
            onLaterPages=self._page_header_footer,
        )

        return output_path

    def _page_header_footer(self, canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#999"))
        if self.include_page_numbers:
            canvas.drawCentredString(
                self.page_size[0] / 2, 1.2 * cm,
                f"Page {doc.page}",
            )
        canvas.drawString(
            self.margin, self.page_size[1] - 1.2 * cm,
            "AI / ML / DL Study Notes",
        )
        canvas.restoreState()

    def _build_story(self, document: NotesDocument, diagram_paths: dict[str, Path]) -> list:
        story: list = []
        s = self.styles

        story.append(Spacer(1, 2 * cm))
        story.append(Paragraph(self._escape(document.title), s["title"]))
        story.append(Paragraph(
            f"{document.subject}<br/>Generated: {datetime.now().strftime('%B %d, %Y')}",
            s["subtitle"],
        ))

        if document.keywords:
            kw_text = "Keywords: " + ", ".join(self._escape(k) for k in document.keywords)
            story.append(Paragraph(kw_text, s["body"]))
            story.append(Spacer(1, 0.5 * cm))

        story.append(PageBreak())

        if self.include_toc:
            story.append(Paragraph("Table of Contents", s["heading1"]))
            story.append(Spacer(1, 0.3 * cm))
            for i, section in enumerate(document.sections, 1):
                domain = section.domain.value if hasattr(section.domain, "value") else str(section.domain)
                story.append(Paragraph(
                    f"{i}. {self._escape(section.title)} "
                    f'<font color="#888">[{domain}]</font>',
                    s["bullet"],
                ))
            story.append(Spacer(1, 0.3 * cm))
            story.append(Paragraph("Summary & References", s["bullet"]))
            story.append(PageBreak())

        if document.introduction:
            story.append(Paragraph("Introduction", s["heading1"]))
            story.append(Paragraph(self._escape(document.introduction), s["body"]))
            story.append(Spacer(1, 0.5 * cm))

        for section in document.sections:
            story.extend(self._build_section(section, diagram_paths))

        story.append(PageBreak())
        story.append(Paragraph("Summary", s["heading1"]))
        story.append(Paragraph(self._escape(document.summary), s["body"]))
        story.append(Spacer(1, 0.5 * cm))

        if document.colab_links:
            story.append(Paragraph("Colab Notebook References", s["heading2"]))
            for link in document.colab_links:
                story.append(Paragraph(
                    f'• <link href="{link}">{self._escape(link)}</link>',
                    s["link"],
                ))
            story.append(Spacer(1, 0.3 * cm))

        if document.references:
            story.append(Paragraph("References", s["heading2"]))
            for ref in document.references:
                story.append(Paragraph(f"• {self._escape(ref)}", s["bullet"]))

        return story

    def _build_section(self, section, diagram_paths: dict[str, Path]) -> list:
        story: list = []
        s = self.styles
        domain = section.domain.value if hasattr(section.domain, "value") else str(section.domain)

        story.append(Paragraph(self._escape(section.title), s["heading1"]))
        story.append(self._domain_badge(domain))
        story.append(Spacer(1, 0.2 * cm))

        if section.definition:
            story.append(Paragraph("Definition", s["heading2"]))
            story.append(Paragraph(
                f'<i>{self._escape(section.definition)}</i>',
                s["body"],
            ))

        if section.key_points:
            story.append(Paragraph("Key Points", s["heading2"]))
            for point in section.key_points:
                story.append(Paragraph(f"• {self._escape(point)}", s["bullet"]))

        if section.detailed_explanation:
            story.append(Paragraph("Detailed Explanation", s["heading2"]))
            story.append(Paragraph(self._escape(section.detailed_explanation), s["body"]))

        if section.examples:
            story.append(Paragraph("Examples", s["heading2"]))
            for example in section.examples:
                story.append(Paragraph(f"• {self._escape(example)}", s["bullet"]))

        for code_ex in section.code_examples:
            story.extend(self._build_code_block(code_ex))

        for diagram in section.diagrams:
            key = f"{section.title}::{diagram.title}"
            if key in diagram_paths and diagram_paths[key].exists():
                story.append(Paragraph(f"Figure: {self._escape(diagram.title)}", s["heading2"]))
                img = Image(str(diagram_paths[key]), width=14 * cm, height=8 * cm)
                story.append(img)
                story.append(Paragraph(self._escape(diagram.description), s["code_caption"]))
                story.append(Spacer(1, 0.3 * cm))

        if section.colab_references:
            story.append(Paragraph("Related Colab Links", s["heading2"]))
            for link in section.colab_references:
                story.append(Paragraph(
                    f'• <link href="{link}">{self._escape(link)}</link>',
                    s["link"],
                ))

        if section.related_topics:
            story.append(Paragraph(
                "Related Topics: " + ", ".join(self._escape(t) for t in section.related_topics),
                s["body"],
            ))

        story.append(Spacer(1, 0.5 * cm))
        return story

    def _build_code_block(self, code_ex) -> list:
        story: list = []
        s = self.styles

        if code_ex.explanation:
            story.append(Paragraph(self._escape(code_ex.explanation), s["code_caption"]))

        code_img = self._render_code_as_image(code_ex.code, code_ex.language)
        if code_img:
            story.append(code_img)
        else:
            story.append(Paragraph(
                f'<font face="Courier" size="8">{self._escape(code_ex.code)}</font>',
                s["body"],
            ))

        if code_ex.source_colab:
            story.append(Paragraph(
                f'Source: <link href="{code_ex.source_colab}">Colab Notebook</link>',
                s["link"],
            ))

        story.append(Spacer(1, 0.3 * cm))
        return story

    def _render_code_as_image(self, code: str, language: str = "python") -> Optional[Image]:
        try:
            lexer = get_lexer_by_name(language)
        except ClassNotFound:
            lexer = PythonLexer()

        try:
            formatter = ImageFormatter(
                font_name="Consolas",
                font_size=14,
                line_numbers=True,
                line_number_bg="#eee",
                line_number_fg="#888",
                style="monokai",
                image_pad=10,
            )
            png_data = highlight(code, lexer, formatter)
            buf = io.BytesIO(png_data)
            img = Image(buf)
            max_width = 14 * cm
            aspect = img.imageHeight / img.imageWidth if img.imageWidth else 1
            img.drawWidth = max_width
            img.drawHeight = max_width * aspect
            return img
        except Exception:
            return None

    def _domain_badge(self, domain: str) -> Table:
        color = DOMAIN_COLORS_HEX.get(domain, DOMAIN_COLORS_HEX["General"])
        data = [[Paragraph(f"  {domain}  ", self.styles["domain_badge"])]]
        table = Table(data, colWidths=[1.5 * cm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), color),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ROUNDEDCORNERS", [4, 4, 4, 4]),
        ]))
        return table

    @staticmethod
    def _escape(text: str) -> str:
        if not text:
            return ""
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )
