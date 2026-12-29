#!/usr/bin/env python3
"""Reusable BookAnything PDF report generator.

Reads a JSON content file and writes an A4 PDF with a cover, contents list,
tables, code blocks and optional plots. If a section has ``"openapi": true``,
the endpoint table is generated from the OpenAPI YAML file at runtime.

Usage:
    python scripts/report/make_pdf.py \
        --input docs/reports/src/phase-00-setup.json \
        --output docs/reports/phase-00-setup.pdf \
        --openapi docs/openapi.yaml
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from functools import partial
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import yaml
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    XPreformatted,
)

BASE_DIR = Path(__file__).resolve().parent
ASSET_FONT_DIR = BASE_DIR / "assets" / "fonts"

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_X = 19 * mm
MARGIN_TOP = 22 * mm
MARGIN_BOTTOM = 20 * mm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X

NAVY = colors.HexColor("#14213D")
TEAL = colors.HexColor("#0F766E")
AMBER = colors.HexColor("#D97706")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
WHITE = colors.white

FONT_REGULAR = "DejaVuSans"
FONT_BOLD = "DejaVuSans-Bold"
FONT_ITALIC = "DejaVuSans-Oblique"
FONT_BOLD_ITALIC = "DejaVuSans-BoldOblique"
FONT_MONO = "DejaVuSansMono"

MONO_FONT_FALLBACK = "Courier"


def register_fonts() -> bool:
    """Registers DejaVu Sans from the matplotlib bundle (or local assets)."""
    global FONT_MONO
    candidates: list[Path] = []

    if (ASSET_FONT_DIR / "DejaVuSans.ttf").exists():
        candidates.append(ASSET_FONT_DIR)
    try:
        import matplotlib

        candidates.append(Path(matplotlib.__file__).resolve().parent / "mpl-data" / "fonts" / "ttf")
    except Exception:  # pragma: no cover - only when matplotlib is absent
        pass

    for folder in candidates:
        needed = {
            FONT_REGULAR: folder / "DejaVuSans.ttf",
            FONT_BOLD: folder / "DejaVuSans-Bold.ttf",
            FONT_ITALIC: folder / "DejaVuSans-Oblique.ttf",
            FONT_BOLD_ITALIC: folder / "DejaVuSans-BoldOblique.ttf",
        }
        if all(path.exists() for path in needed.values()):
            for name, path in needed.items():
                pdfmetrics.registerFont(TTFont(name, str(path)))
            pdfmetrics.registerFontFamily(
                FONT_REGULAR,
                normal=FONT_REGULAR,
                bold=FONT_BOLD,
                italic=FONT_ITALIC,
                boldItalic=FONT_BOLD_ITALIC,
            )
            mono_path = folder / "DejaVuSansMono.ttf"
            if mono_path.exists():
                FONT_MONO = "DejaVuSansMono"
                pdfmetrics.registerFont(TTFont(FONT_MONO, str(mono_path)))
            else:
                FONT_MONO = MONO_FONT_FALLBACK
            return True

    print(
        "Warning: DejaVu fonts not found. Falling back to Helvetica; "
        "non-Latin text may not render. Install matplotlib or place DejaVu TTF files in "
        "scripts/report/assets/fonts/.",
        file=sys.stderr,
    )
    return False


def inline_markup(text: str) -> str:
    """Escapes XML, then supports `code` and **bold** in report paragraphs."""
    safe = escape(str(text))
    safe = re.sub(
        r"`([^`]+)`",
        lambda match: (
            f'<font name="{FONT_MONO}" size="8.6" color="#0F766E">{match.group(1)}</font>'
        ),
        safe,
    )
    safe = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", safe)
    return safe


class ReportNumberedCanvas(canvas.Canvas):
    """Canvas that writes 'Page X of Y' footers and a running header."""

    def __init__(self, *args: Any, header_text: str = "", **kwargs: Any) -> None:
        self._saved_page_states: list[dict[str, Any]] = []
        self._header_text = header_text
        super().__init__(*args, **kwargs)

    def showPage(self) -> None:  # noqa: N802 - reportlab API
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            page_number = self._pageNumber
            self._draw_chrome(page_number, total_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def _draw_chrome(self, page_number: int, total_pages: int) -> None:
        if page_number == 1:
            return

        self.saveState()
        self.setStrokeColor(BORDER)
        self.setLineWidth(0.5)
        self.line(MARGIN_X, PAGE_HEIGHT - 15 * mm, PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 15 * mm)
        self.setFont(FONT_REGULAR, 7.5)
        self.setFillColor(MUTED)
        self.drawString(MARGIN_X, PAGE_HEIGHT - 13 * mm, self._header_text)
        self.drawRightString(PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 13 * mm, "BookAnything backend")

        self.line(MARGIN_X, 13 * mm, PAGE_WIDTH - MARGIN_X, 13 * mm)
        self.setFont(FONT_REGULAR, 7.5)
        self.drawString(
            MARGIN_X, 9 * mm, "Generated from repository contents and real test output."
        )
        self.drawRightString(PAGE_WIDTH - MARGIN_X, 9 * mm, f"Page {page_number} of {total_pages}")
        self.restoreState()


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName=FONT_BOLD,
            fontSize=27,
            leading=33,
            textColor=WHITE,
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["Normal"],
            fontName=FONT_REGULAR,
            fontSize=13.5,
            leading=19,
            textColor=colors.HexColor("#E2E8F0"),
            spaceAfter=8,
        ),
        "cover_phase": ParagraphStyle(
            "CoverPhase",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#99F6E4"),
        ),
        "cover_meta_label": ParagraphStyle(
            "CoverMetaLabel",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=8,
            leading=11,
            textColor=MUTED,
        ),
        "cover_meta_value": ParagraphStyle(
            "CoverMetaValue",
            parent=base["Normal"],
            fontName=FONT_REGULAR,
            fontSize=9.5,
            leading=13,
            textColor=NAVY,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=9.3,
            leading=13.8,
            textColor=SLATE,
            spaceAfter=5.5,
        ),
        "lead": ParagraphStyle(
            "Lead",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=10.2,
            leading=15.5,
            textColor=NAVY,
            spaceAfter=7,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=9.2,
            leading=13.4,
            textColor=SLATE,
            leftIndent=12,
            bulletIndent=2,
            spaceAfter=3,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=15,
            leading=19,
            textColor=NAVY,
            spaceBefore=8,
            spaceAfter=2,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName=FONT_BOLD,
            fontSize=10.8,
            leading=15,
            textColor=TEAL,
            spaceBefore=7,
            spaceAfter=3,
        ),
        "contents_title": ParagraphStyle(
            "ContentsTitle",
            parent=base["Heading2"],
            fontName=FONT_BOLD,
            fontSize=9,
            leading=12,
            textColor=MUTED,
            spaceAfter=4,
        ),
        "contents_item": ParagraphStyle(
            "ContentsItem",
            parent=base["Normal"],
            fontName=FONT_REGULAR,
            fontSize=9,
            leading=13.5,
            textColor=SLATE,
            leftIndent=14,
            firstLineIndent=-14,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=7.8,
            leading=10.5,
            textColor=WHITE,
        ),
        "table_cell": ParagraphStyle(
            "TableCell",
            parent=base["Normal"],
            fontName=FONT_REGULAR,
            fontSize=7.8,
            leading=10.5,
            textColor=SLATE,
        ),
        "table_code": ParagraphStyle(
            "TableCode",
            parent=base["Normal"],
            fontName=FONT_MONO,
            fontSize=7.2,
            leading=10,
            textColor=NAVY,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=7.8,
            leading=11,
            textColor=MUTED,
            spaceBefore=2,
            spaceAfter=7,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["Code"],
            fontName=FONT_MONO,
            fontSize=7.6,
            leading=11,
            textColor=colors.HexColor("#0F172A"),
            backColor=LIGHT_BG,
            borderColor=BORDER,
            borderWidth=0.5,
            borderPadding=6,
            leftIndent=0,
            spaceBefore=3,
            spaceAfter=8,
        ),
    }


def make_table(
    headers: list[str],
    rows: list[list[Any]],
    styles: dict[str, ParagraphStyle],
    col_widths: list[float] | None = None,
    code_columns: set[int] | None = None,
) -> Table:
    code_columns = code_columns or set()
    header_cells = [Paragraph(inline_markup(str(cell)), styles["table_header"]) for cell in headers]
    body_rows: list[list[Any]] = []
    for row in rows:
        cells: list[Any] = []
        for index, cell in enumerate(row):
            style_name = "table_code" if index in code_columns else "table_cell"
            cells.append(Paragraph(inline_markup(str(cell)), styles[style_name]))
        body_rows.append(cells)

    if col_widths and len(col_widths) == len(headers):
        total = sum(col_widths)
        widths = [CONTENT_WIDTH * width / total for width in col_widths]
    else:
        widths = [CONTENT_WIDTH / max(len(headers), 1)] * len(headers)

    table = Table([header_cells, *body_rows], colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands: list[Any] = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for row_index in range(1, len(body_rows) + 1):
        if row_index % 2 == 0:
            commands.append(("BACKGROUND", (0, row_index), (-1, row_index), LIGHT_BG))
    table.setStyle(TableStyle(commands))
    return table


def endpoints_from_openapi(openapi_path: Path) -> list[list[str]]:
    with openapi_path.open("r", encoding="utf-8") as handle:
        document = yaml.safe_load(handle) or {}

    method_order = ["get", "post", "put", "patch", "delete", "options", "head"]
    rows: list[tuple[str, str, list[str]]] = []
    for path, item in (document.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        for method, operation in item.items():
            method_lower = str(method).lower()
            if method_lower not in method_order or not isinstance(operation, dict):
                continue
            tags = ", ".join(str(tag) for tag in operation.get("tags", [])) or "General"
            rows.append((str(path), method_lower, [tags, operation]))

    rows.sort(key=lambda entry: (entry[2][0], entry[0], method_order.index(entry[1])))
    output: list[list[str]] = []
    for path, method, (tags, operation) in rows:
        output.append(
            [
                method.upper(),
                f"`{path}`",
                str(operation.get("operationId", "—")),
                str(operation.get("summary", "—")),
                tags,
            ]
        )
    return output


def _wrap_code_lines(lines: list[Any], style: ParagraphStyle) -> list[str]:
    """Hard-wraps long monospace lines so they never overflow the page width."""
    max_width = CONTENT_WIDTH - style.borderPadding * 2
    wrapped: list[str] = []
    for line in lines:
        remaining = str(line)
        if not remaining:
            wrapped.append("")
            continue
        while pdfmetrics.stringWidth(remaining, style.fontName, style.fontSize) > max_width:
            cut = len(remaining)
            while (
                cut > 1
                and pdfmetrics.stringWidth(remaining[:cut], style.fontName, style.fontSize)
                > max_width
            ):
                cut -= 1
            wrapped.append(remaining[:cut])
            remaining = "    " + remaining[cut:]
        wrapped.append(remaining)
    return wrapped


def code_flowable(lines: list[Any], style: ParagraphStyle) -> XPreformatted:
    wrapped = _wrap_code_lines(lines, style)
    return XPreformatted(escape("\n".join(wrapped)), style)


def add_section_flowables(
    story: list[Any],
    section: dict[str, Any],
    styles: dict[str, ParagraphStyle],
    openapi_path: Path | None,
) -> None:
    heading = [Paragraph(inline_markup(section["title"]), styles["h1"])]
    heading.append(HRFlowable(width="100%", thickness=0.8, color=TEAL, spaceBefore=1, spaceAfter=7))
    story.append(KeepTogether(heading))

    for paragraph in section.get("paragraphs", []):
        style = styles["lead"] if paragraph.startswith("!lead!") else styles["body"]
        text = paragraph[len("!lead!") :] if paragraph.startswith("!lead!") else paragraph
        story.append(Paragraph(inline_markup(text), style))

    for bullet in section.get("bullets", []):
        story.append(Paragraph(inline_markup(bullet), styles["bullet"], bulletText="•"))

    if section.get("openapi"):
        if openapi_path and openapi_path.exists():
            rows = endpoints_from_openapi(openapi_path)
            story.append(
                make_table(
                    ["Method", "Path", "Operation ID", "Summary", "Tags"],
                    rows,
                    styles,
                    col_widths=[0.9, 2.8, 1.7, 3.4, 1.3],
                    code_columns={0, 1},
                )
            )
            story.append(
                Paragraph(
                    inline_markup(
                        f"Generated from `{openapi_path.as_posix()}`. "
                        f"{len(rows)} operation(s) registered at the end of this phase."
                    ),
                    styles["caption"],
                )
            )
        else:
            story.append(
                Paragraph(
                    inline_markup("OpenAPI file was not available while generating this report."),
                    styles["body"],
                )
            )

    for table_spec in section.get("tables", []):
        if table_spec.get("caption"):
            story.append(Paragraph(inline_markup(table_spec["caption"]), styles["body"]))
        table = make_table(
            table_spec["headers"],
            table_spec["rows"],
            styles,
            table_spec.get("col_widths"),
            set(table_spec.get("code_columns", [])),
        )
        story.append(table)
        story.append(Spacer(1, 8))

    for code_block in section.get("code_blocks", []):
        flowables: list[Any] = []
        if code_block.get("caption"):
            flowables.append(Paragraph(inline_markup(code_block["caption"]), styles["body"]))
        flowables.append(code_flowable(code_block.get("lines", []), styles["code"]))
        story.append(KeepTogether(flowables))

    for image_spec in section.get("images", []):
        image_path = Path(image_spec["path"])
        if not image_path.is_absolute():
            image_path = Path.cwd() / image_path
        if not image_path.exists():
            story.append(
                Paragraph(
                    inline_markup(f"Plot not found: `{image_spec['path']}`"),
                    styles["body"],
                )
            )
            continue
        max_width = CONTENT_WIDTH
        max_height = 125 * mm
        image_width_px, image_height_px = ImageReader(str(image_path)).getSize()
        scale = min(1.0, max_width / image_width_px, max_height / image_height_px)
        story.append(
            Image(
                str(image_path),
                width=image_width_px * scale,
                height=image_height_px * scale,
                hAlign="LEFT",
            )
        )
        if image_spec.get("caption"):
            story.append(Paragraph(inline_markup(image_spec["caption"]), styles["caption"]))

    for subsection in section.get("subsections", []):
        first_flowables: list[Any] = [Paragraph(inline_markup(subsection["title"]), styles["h2"])]
        for paragraph in subsection.get("paragraphs", []):
            first_flowables.append(Paragraph(inline_markup(paragraph), styles["body"]))
        for bullet in subsection.get("bullets", []):
            first_flowables.append(
                Paragraph(inline_markup(bullet), styles["bullet"], bulletText="•")
            )
        sub_tables: list[Any] = []
        for table_spec in subsection.get("tables", []):
            if table_spec.get("caption"):
                first_flowables.append(
                    Paragraph(inline_markup(table_spec["caption"]), styles["body"])
                )
            table_flowable = make_table(
                table_spec["headers"],
                table_spec["rows"],
                styles,
                table_spec.get("col_widths"),
                set(table_spec.get("code_columns", [])),
            )
            sub_tables.append(KeepTogether([table_flowable, Spacer(1, 8)]))
        for code_block in subsection.get("code_blocks", []):
            block: list[Any] = []
            if code_block.get("caption"):
                block.append(Paragraph(inline_markup(code_block["caption"]), styles["body"]))
            block.append(code_flowable(code_block.get("lines", []), styles["code"]))
            sub_tables.append(KeepTogether(block))
        # Keep the subheading attached to the content that follows it.
        if len(first_flowables) == 1 and sub_tables:
            first_flowables.append(sub_tables.pop(0))
        story.append(KeepTogether(first_flowables))
        story.extend(sub_tables)


def draw_cover(canvas_obj: canvas.Canvas, doc: BaseDocTemplate) -> None:
    canvas_obj.saveState()
    band_height = 121 * mm
    canvas_obj.setFillColor(NAVY)
    canvas_obj.rect(0, PAGE_HEIGHT - band_height, PAGE_WIDTH, band_height, stroke=0, fill=1)
    canvas_obj.setFillColor(TEAL)
    canvas_obj.rect(0, PAGE_HEIGHT - band_height - 3.2 * mm, PAGE_WIDTH, 3.2 * mm, stroke=0, fill=1)
    canvas_obj.restoreState()


def make_story(
    content: dict[str, Any],
    styles: dict[str, ParagraphStyle],
    openapi_path: Path | None,
) -> list[Any]:
    story: list[Any] = []
    story.append(Spacer(1, 10 * mm))
    story.append(Paragraph(inline_markup(content["title"]), styles["cover_title"]))
    story.append(Paragraph(inline_markup(content["subtitle"]), styles["cover_subtitle"]))
    story.append(Paragraph(inline_markup(content.get("phase", "")), styles["cover_phase"]))

    # Pushes the cover metadata below the navy band.
    story.append(Spacer(1, 69 * mm))

    meta_rows = [
        ["Report date", str(content.get("date", "")), "Version", str(content.get("version", ""))],
        [
            "Prepared for",
            str(content.get("prepared_for", "Karan (owner)")),
            "Status",
            str(content.get("status", "")),
        ],
    ]
    meta_table = Table(
        [
            [
                Paragraph(
                    inline_markup(cell),
                    styles["cover_meta_label"] if index % 2 == 0 else styles["cover_meta_value"],
                )
                for index, cell in enumerate(row)
            ]
            for row in meta_rows
        ],
        colWidths=[24 * mm, 61 * mm, 18 * mm, CONTENT_WIDTH - 103 * mm],
        hAlign="LEFT",
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 0.6, BORDER),
                ("LINEBELOW", (0, -1), (-1, -1), 0.6, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 7 * mm))

    for paragraph in content.get("summary", []):
        text = paragraph[len("!lead!") :] if paragraph.startswith("!lead!") else paragraph
        story.append(Paragraph(inline_markup(text), styles["lead"]))
    story.append(PageBreak())

    contents = [section["title"] for section in content.get("sections", [])]
    if contents:
        story.append(Paragraph("CONTENTS", styles["contents_title"]))
        for title in contents:
            story.append(Paragraph(inline_markup(title), styles["contents_item"]))
        story.append(Spacer(1, 3 * mm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=4))

    for section in content.get("sections", []):
        add_section_flowables(story, section, styles, openapi_path)

    return story


def build_pdf(content: dict[str, Any], output_path: Path, openapi_path: Path | None) -> int:
    register_fonts()
    styles = build_styles()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    header_text = f"{content['title']} — {content.get('phase', '')}"

    doc = BaseDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title=f"{content['title']} — {content.get('phase', '')}",
        author=str(content.get("author", "BookAnything backend build")),
        subject=str(content.get("subtitle", "")),
    )
    frame = Frame(
        doc.leftMargin,
        doc.bottomMargin,
        doc.width,
        doc.height,
        id="main",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    doc.addPageTemplates(
        [
            PageTemplate(
                id="cover",
                frames=[frame],
                onPage=draw_cover,
                autoNextPageTemplate="content",
            ),
            PageTemplate(id="content", frames=[frame]),
        ]
    )

    story = make_story(content, styles, openapi_path)
    doc.build(
        story,
        canvasmaker=partial(ReportNumberedCanvas, header_text=header_text),
    )
    return int(doc.page)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a BookAnything PDF report from JSON.")
    parser.add_argument("--input", required=True, help="JSON report source file")
    parser.add_argument("--output", required=True, help="Output PDF path")
    parser.add_argument(
        "--openapi",
        default="docs/openapi.yaml",
        help='OpenAPI YAML path used by sections with "openapi": true',
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    content = json.loads(input_path.read_text(encoding="utf-8"))
    openapi_path = Path(args.openapi) if args.openapi else None
    if openapi_path is not None and not openapi_path.is_absolute():
        openapi_path = Path.cwd() / openapi_path

    output_path = Path(args.output)
    pages = build_pdf(content, output_path, openapi_path)
    size_kb = output_path.stat().st_size / 1024
    print(f"Wrote {output_path} ({pages} pages, {size_kb:.1f} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
