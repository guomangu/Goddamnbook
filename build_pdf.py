#!/usr/bin/env python3
"""Build print-ready 6x9 in PDFs, covers, PNG/JPG front covers, and EPUB 3 using Typst."""

from __future__ import annotations

import argparse
import glob
import html
import os
import re
import subprocess
import sys
import uuid
import zipfile
from dataclasses import dataclass, replace
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DIST_DIR = ROOT_DIR / "dist"
TYPST_BIN = os.environ.get("TYPST_BIN", "/home/gamo/.local/bin/typst")

DEFAULT_TITLE = "La dure vie des IA"
DEFAULT_PREFIX = "la-dure-vie-des-ia"
AUTHOR_NAME = "guuu ange"
COPYRIGHT_YEAR = "2026"


@dataclass(frozen=True)
class Edition:
    """Publication metadata for a specific platform edition."""

    slug: str
    label: str
    isbn: str
    imprint: str
    notice: str
    spine_in: float
    barcode_svg: str | None


EDITIONS: dict[str, Edition] = {
    "kdp": Edition(
        slug="kdp",
        label="Amazon KDP",
        isbn="979-8-147-99517-4",
        imprint="Independently published",
        notice="ISBN attribué via Kindle Direct Publishing (9798147995174).",
        spine_in=0.327,
        barcode_svg=None,
    ),
    "kdp-hardcover": Edition(
        slug="kdp-hardcover",
        label="Amazon KDP (Relié)",
        isbn="979-8-148-01839-1",
        imprint="Independently published",
        notice="ISBN attribué via Kindle Direct Publishing (9798148018391).",
        spine_in=0.673,
        barcode_svg=None,
    ),
    "lulu": Edition(
        slug="lulu",
        label="Lulu",
        isbn="978-0-557-51166-2",
        imprint="Lulu.com",
        notice="ISBN attribué via Lulu Press, Inc.",
        spine_in=0.387,
        barcode_svg="lulu-barcode.svg",
    ),
}


def escape_typst(text: str) -> str:
    """Escape characters that carry syntactic meaning in Typst markup."""
    replacements = (
        ("\\", "\\\\"),
        ("#", "\\#"),
        ("$", "\\$"),
        ("@", "\\@"),
        ("<", "\\<"),
        (">", "\\>"),
        ("*", "\\*"),
        ("_", "\\_"),
        ("`", "\\`"),
        ("[", "\\["),
        ("]", "\\]"),
    )
    for src, dst in replacements:
        text = text.replace(src, dst)
    text = text.replace("//", "\\/\\/")
    return text


def parse_markdown_file(path: Path) -> tuple[str | None, str | None, str | None, list[str]]:
    """Extract book title (H1), chapter title (H2), epigraph (>), and body paragraphs."""
    raw = path.read_text(encoding="utf-8").strip()
    blocks = re.split(r"\n\s*\n", raw)

    h1: str | None = None
    h2: str | None = None
    epigraph: str | None = None
    paragraphs: list[str] = []

    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue

        remaining: list[str] = []
        for line in lines:
            if line.startswith("# ") and h1 is None:
                h1 = line[2:].strip()
            elif line.startswith("## ") and h2 is None:
                h2 = line[3:].strip()
            else:
                remaining.append(line)

        if not remaining:
            continue

        if all(line.startswith(">") for line in remaining) and epigraph is None:
            epigraph = " ".join(line.lstrip(">").strip() for line in remaining)
        else:
            paragraphs.append(" ".join(remaining))

    return h1, h2, epigraph, paragraphs


def build_typst_source(source_dir: Path, book_title: str, edition: Edition) -> str:
    """Assemble the complete Typst document for the given source directory and edition."""
    note_path = source_dir / "00-note-d-intention.md"
    note_title, _, _, note_paragraphs = parse_markdown_file(note_path)

    chapter_paths = sorted(glob.glob(str(source_dir / "livre-*" / "chapitre-*.md")))
    if not chapter_paths:
        raise FileNotFoundError(f"No chapter files found under {source_dir}/livre-*/chapitre-*.md")

    parts: list[str] = [
        f"""#set document(
  title: "{book_title}",
  author: "{AUTHOR_NAME}",
)

#set text(
  font: "Libertinus Serif",
  size: 10.5pt,
  lang: "fr",
  region: "FR",
  hyphenate: true,
)

#set page(
  width: 6in,
  height: 9in,
  margin: (inside: 0.85in, outside: 0.65in, top: 0.85in, bottom: 0.85in),
  header: none,
  footer: none,
)

#set par(
  leading: 0.68em,
  spacing: 0.55em,
  justify: true,
  first-line-indent: (amount: 1.2em, all: false),
)

// Helper: clean recto pagebreak using Typst's native convergent pagebreak
#let to-recto() = {{
  pagebreak(weak: true, to: "odd")
}}

// --- 1. Faux-titre (page 1, recto) ---
#page(header: none, footer: none)[
  #v(32%)
  #align(center)[
    #text(size: 16pt, tracking: 0.08em, weight: "regular")[#smallcaps[{escape_typst(book_title)}]]
  ]
]

// --- 2. Verso blanc ---
#page(header: none, footer: none)[ ]

// --- 3. Page de titre (page 3, recto) ---
#page(header: none, footer: none)[
  #v(24%)
  #align(center)[
    #text(size: 10pt, tracking: 0.18em, fill: luma(90))[#smallcaps[{escape_typst(AUTHOR_NAME)}]]
    #v(1.6em)
    #text(size: 26pt, weight: "semibold", tracking: 0.02em)[{escape_typst(book_title)}]
    #v(1.4em)
    #line(length: 28%, stroke: 0.6pt + luma(140))
    #v(1fr)
    #text(size: 10pt, tracking: 0.08em, fill: luma(80))[#smallcaps[{escape_typst(edition.imprint)}]]
    #v(2em)
  ]
]

// --- 4. Page de copyright (page 4, verso) ---
#page(header: none, footer: none)[
  #v(1fr)
  #set par(first-line-indent: 0pt, justify: false, leading: 0.6em)
  #text(size: 8.8pt, fill: luma(60))[
    *#text[{escape_typst(book_title)}]* \\
    © {COPYRIGHT_YEAR} {escape_typst(AUTHOR_NAME)}. Tous droits réservés.

    #v(0.8em)
    Aucune partie de cet ouvrage ne peut être reproduite, stockée ou transmise sous quelque forme que ce soit sans l'autorisation écrite préalable de l'auteur, à l'exception de courtes citations à des fins de critique.

    #v(0.8em)
    ISBN : {escape_typst(edition.isbn)} \\
    Édition : {escape_typst(edition.imprint)} \\
    #emph[{escape_typst(edition.notice)}]

    #v(0.8em)
    Composé avec Typst en Libertinus Serif.
  ]
]

// --- 5. Liminaires (chiffres romains) ---
#set page(
  numbering: "i",
  footer: context {{
    let pg = here().page()
    let has-body = query(<nonempty>).any(m => m.location().page() == pg)
    if has-body {{
      align(center, text(size: 9pt, fill: luma(80))[#counter(page).display("i")])
    }}
  }},
)
#counter(page).update(1)
"""
    ]

    if note_title:
        parts.append(
            f"""
#to-recto()
#v(2.5em)
#text(size: 15pt, weight: "semibold")[{escape_typst(note_title)}#metadata(none)<nonempty>]
#v(1.4em)
"""
        )
        for p in note_paragraphs:
            parts.append(f"{escape_typst(p)}#metadata(none)<nonempty>\n\n")

    parts.append(
        """
#to-recto()
#v(1em)
#text(size: 15pt, weight: "semibold")[Table des matières#metadata(none)<nonempty>]
#v(0.8em)
#{
  set par(first-line-indent: 0pt, leading: 0.4em, spacing: 0.28em)
  set text(size: 9.2pt)
  show outline.entry.where(level: 1): it => {
    v(0.42em, weak: true)
    strong(it)
  }
  outline(title: none, indent: 1.1em, depth: 2)
}
"""
    )

    parts.append(
        f"""
#to-recto()
#counter(page).update(1)

#set page(
  numbering: "1",
  header: context {{
    let pg = here().page()
    let has-body = query(<nonempty>).any(m => m.location().page() == pg)
    let is-part = query(heading.where(level: 1)).any(h => h.location().page() == pg)
    let is-chap = query(heading.where(level: 2)).any(h => h.location().page() == pg)
    if (not has-body) or is-part or is-chap {{
      none
    }} else if calc.even(pg) {{
      align(left, text(size: 8.5pt, fill: luma(100), tracking: 0.06em)[#smallcaps[{escape_typst(book_title)}]])
    }} else {{
      let books = query(heading.where(level: 1).before(here()))
      let current = if books.len() > 0 {{ books.last().body }} else {{ [{escape_typst(book_title)}] }}
      align(right, text(size: 8.5pt, fill: luma(100), tracking: 0.04em)[#emph(current)])
    }}
  }},
  footer: context {{
    let pg = here().page()
    let has-body = query(<nonempty>).any(m => m.location().page() == pg)
    let is-part = query(heading.where(level: 1)).any(h => h.location().page() == pg)
    if (not has-body) or is-part {{
      none
    }} else {{
      align(center, text(size: 9pt, fill: luma(80))[#counter(page).display("1")])
    }}
  }},
)

#show heading.where(level: 1): it => {{
  to-recto()
  v(30%)
  align(center)[
    #text(size: 19pt, weight: "semibold", tracking: 0.04em)[#it.body]
    #v(1.2em)
    #line(length: 22%, stroke: 0.6pt + luma(140))
  ]
  pagebreak()
}}

#show heading.where(level: 2): it => {{
  pagebreak(weak: true)
  v(2.6em)
  align(left)[
    #text(size: 14pt, weight: "semibold")[#it.body#metadata(none)<nonempty>]
  ]
  v(1.4em)
}}
"""
    )

    current_book: str | None = None
    for ch_path_str in chapter_paths:
        ch_path = Path(ch_path_str)
        h1, h2, epigraph, paragraphs = parse_markdown_file(ch_path)

        if h1 and h1 != current_book:
            current_book = h1
            parts.append(f"= {escape_typst(h1)}\n\n")

        if h2:
            parts.append(f"== {escape_typst(h2)}\n\n")

        if epigraph:
            parts.append(
                f"""#block(
  inset: (left: 1.2em, right: 0.8em, top: 0.2em, bottom: 0.8em),
  stroke: (left: 1.2pt + luma(160)),
)[
  #set par(first-line-indent: 0pt, justify: true, leading: 0.6em)
  #text(size: 9.8pt, style: "italic", fill: luma(50))[{escape_typst(epigraph)}]
]
#v(0.8em)
"""
            )

        for p in paragraphs:
            parts.append(f"{escape_typst(p)}#metadata(none)<nonempty>\n\n")

    return "".join(parts)


def build_cover_source(source_dir: Path, book_title: str, edition: Edition) -> str:
    """Assemble a print-ready full-wrap cover PDF (6x9 trim + bleed/wrap)."""
    bleed = 0.7085 if edition.slug == "kdp-hardcover" else 0.125
    trim_w = 6.0
    trim_h = 9.0
    total_w = round(bleed + trim_w + edition.spine_in + trim_w + bleed, 3)
    total_h = round(bleed + trim_h + bleed, 3)

    note_path = source_dir / "00-note-d-intention.md"
    _, _, _, note_paragraphs = parse_markdown_file(note_path)
    blurb_p1 = escape_typst(note_paragraphs[0]) if len(note_paragraphs) > 0 else ""
    blurb_p2 = escape_typst(note_paragraphs[-1]) if len(note_paragraphs) > 1 else ""

    barcode_block = ""
    if edition.barcode_svg:
        barcode_block = f"""
  #place(
    bottom + right,
    box(fill: white, radius: 2pt)[
      #image("{edition.barcode_svg}", width: 1.85in)
    ]
  )"""

    return f"""#set document(
  title: "{book_title} — Couverture",
  author: "{AUTHOR_NAME}",
)

#set page(
  width: {total_w}in,
  height: {total_h}in,
  margin: 0pt,
  fill: rgb("#111622"),
)

#set text(
  font: "Libertinus Serif",
  fill: rgb("#F4EFE6"),
  lang: "fr",
  region: "FR",
)

// Back Cover
#place(
  top + left,
  dx: {bleed}in,
  dy: {bleed}in,
  box(width: {trim_w}in, height: {trim_h}in, inset: 0.75in)[
    #v(0.6in)
    #text(size: 9pt, tracking: 0.16em, fill: rgb("#D4B483"))[#smallcaps[{escape_typst(book_title)}]]
    #v(0.8em)
    #line(length: 2.2em, stroke: 0.8pt + rgb("#D4B483"))
    #v(1.2em)
    #set par(leading: 0.72em, justify: true, first-line-indent: 0pt)
    #text(size: 10.2pt, fill: rgb("#E6E0D5"))[
      {blurb_p1}

      #v(0.8em)
      {blurb_p2}
    ]
    {barcode_block}
  ]
)

// Spine
#place(
  top + left,
  dx: {bleed + trim_w}in,
  dy: {bleed}in,
  box(width: {edition.spine_in}in, height: {trim_h}in)[
    #align(center + horizon)[
      #rotate(90deg, reflow: true)[
        #text(size: 8.5pt, tracking: 0.08em, fill: rgb("#F4EFE6"))[
          #smallcaps[{escape_typst(AUTHOR_NAME)}]
          #h(1.6em)
          #text(fill: rgb("#D4B483"))[·]
          #h(1.6em)
          #strong[{escape_typst(book_title)}]
        ]
      ]
    ]
  ]
)

// Front Cover
#place(
  top + left,
  dx: {bleed + trim_w + edition.spine_in}in,
  dy: {bleed}in,
  box(width: {trim_w}in, height: {trim_h}in, inset: 0.75in)[
    #align(center)[
      #v(0.75in)
      #text(size: 10.5pt, tracking: 0.22em, fill: rgb("#D4B483"))[#smallcaps[{escape_typst(AUTHOR_NAME)}]]
      #v(1.1in)
      #box(width: 1.5in, height: 1.5in)[
        #place(center + horizon, circle(radius: 0.62in, stroke: 0.7pt + rgb("#D4B483").transparentize(35%)))
        #place(center + horizon, circle(radius: 0.40in, stroke: 0.5pt + rgb("#D4B483").transparentize(55%)))
        #place(center + horizon, circle(radius: 0.06in, fill: rgb("#D4B483")))
      ]
      #v(0.6in)
      #text(size: 28pt, weight: "semibold", tracking: 0.02em, fill: rgb("#F4EFE6"))[{escape_typst(book_title)}]
      #v(0.5em)
      #line(length: 26%, stroke: 0.8pt + rgb("#D4B483"))
      #v(1fr)
      #text(size: 8.5pt, tracking: 0.14em, fill: rgb("#A7A298"))[#smallcaps[{escape_typst(edition.imprint)}]]
      #v(0.35in)
    ]
  ]
)
"""


def _compile_typst(typ_path: Path, pdf_path: Path, label: str) -> None:
    cmd = [TYPST_BIN, "compile", str(typ_path), str(pdf_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(
            f"Typst compilation failed for {label}:\n{result.stderr}\n{result.stdout}"
        )
    if result.stderr.strip():
        print(f"[{label}] warnings:\n{result.stderr.strip()}", file=sys.stderr)


def get_pdf_page_count(pdf_path: Path) -> int:
    """Read total page count from compiled PDF bytes."""
    matches = re.findall(rb"/Type\s*/Pages[^>]*?/Count\s+(\d+)", pdf_path.read_bytes())
    return int(matches[-1]) if matches else 0


def compile_edition(
    source_dir: Path,
    book_title: str,
    prefix: str,
    edition_key: str,
    isbn_override: str | None = None,
    spine_override: float | None = None,
) -> tuple[Path, Path, int]:
    """Write Typst files and compile interior + cover PDFs for the requested edition."""
    edition = EDITIONS[edition_key]
    if isbn_override:
        digits = isbn_override.replace("-", "")
        edition = replace(
            edition,
            isbn=isbn_override,
            notice=f"ISBN attribué via Kindle Direct Publishing ({digits})."
            if "kdp" in edition_key
            else edition.notice,
        )

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    typ_path = DIST_DIR / f"{prefix}-{edition.slug}.typ"
    pdf_path = DIST_DIR / f"{prefix}-{edition.slug}.pdf"
    typ_path.write_text(build_typst_source(source_dir, book_title, edition), encoding="utf-8")
    _compile_typst(typ_path, pdf_path, f"{prefix}-{edition.slug}")

    pages = get_pdf_page_count(pdf_path)
    if spine_override is not None:
        edition = replace(edition, spine_in=spine_override)
    elif edition_key == "kdp" and pages > 0:
        edition = replace(edition, spine_in=round(pages * 0.002252, 3))

    cover_typ_path = DIST_DIR / f"{prefix}-{edition.slug}-cover.typ"
    cover_pdf_path = DIST_DIR / f"{prefix}-{edition.slug}-cover.pdf"
    cover_typ_path.write_text(build_cover_source(source_dir, book_title, edition), encoding="utf-8")
    _compile_typst(cover_typ_path, cover_pdf_path, f"{prefix}-{edition.slug}-cover")

    return pdf_path, cover_pdf_path, pages


def build_front_cover_images(book_title: str, prefix: str) -> tuple[Path, Path]:
    """Render 1602x2403 px PNG and JPG front covers for ebook platforms."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    typ_path = DIST_DIR / f"{prefix}-front-cover.typ"
    png_path = DIST_DIR / f"{prefix}-front-cover.png"
    jpg_path = DIST_DIR / f"{prefix}-front-cover.jpg"

    source = f"""#set page(
  width: 6in,
  height: 9in,
  margin: 0.75in,
  fill: rgb("#111622"),
)
#set text(font: "Libertinus Serif", fill: rgb("#F4EFE6"), lang: "fr", region: "FR")
#align(center)[
  #v(0.75in)
  #text(size: 10.5pt, tracking: 0.22em, fill: rgb("#D4B483"))[#smallcaps[{escape_typst(AUTHOR_NAME)}]]
  #v(1.1in)
  #box(width: 1.5in, height: 1.5in)[
    #place(center + horizon, circle(radius: 0.62in, stroke: 0.7pt + rgb("#D4B483").transparentize(35%)))
    #place(center + horizon, circle(radius: 0.40in, stroke: 0.5pt + rgb("#D4B483").transparentize(55%)))
    #place(center + horizon, circle(radius: 0.06in, fill: rgb("#D4B483")))
  ]
  #v(0.6in)
  #text(size: 28pt, weight: "semibold", tracking: 0.02em, fill: rgb("#F4EFE6"))[{escape_typst(book_title)}]
  #v(0.5em)
  #line(length: 26%, stroke: 0.8pt + rgb("#D4B483"))
]
"""
    typ_path.write_text(source, encoding="utf-8")
    cmd = [TYPST_BIN, "compile", "--format", "png", "--ppi", "267", str(typ_path), str(png_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Typst cover PNG failed:\n{result.stderr}\n{result.stdout}")

    from PIL import Image

    Image.open(png_path).convert("RGB").save(jpg_path, quality=95)
    return png_path, jpg_path


def build_epub(source_dir: Path, book_title: str, prefix: str) -> Path:
    """Package the book chapters into a clean EPUB 3 file."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    epub_path = DIST_DIR / f"{prefix}.epub"
    book_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{book_title}:{AUTHOR_NAME}"))

    note_path = source_dir / "00-note-d-intention.md"
    note_title, _, _, note_paragraphs = parse_markdown_file(note_path)
    chapter_paths = sorted(glob.glob(str(source_dir / "livre-*" / "chapitre-*.md")))

    css = (
        "body { font-family: Georgia, serif; line-height: 1.55; margin: 1.2em; }\n"
        "h1 { text-align: center; margin-top: 2em; page-break-before: always; }\n"
        "h2 { margin-top: 1.8em; margin-bottom: 1em; }\n"
        "blockquote { font-style: italic; border-left: 2px solid #888; padding-left: 1em; margin: 1em 0 1.4em 0; }\n"
        "p { text-align: justify; text-indent: 1.2em; margin: 0.4em 0; }\n"
    )

    xhtml_items: list[tuple[str, str, str]] = []

    def wrap_xhtml(title: str, body: str) -> str:
        return (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="fr" lang="fr">\n'
            f"<head><title>{html.escape(title)}</title>"
            '<link rel="stylesheet" type="text/css" href="style.css"/></head>\n'
            f"<body>{body}</body></html>\n"
        )

    title_body = (
        f'<div style="text-align:center;margin-top:25%;">'
        f'<p style="text-indent:0;text-align:center;letter-spacing:0.15em;">{html.escape(AUTHOR_NAME.upper())}</p>'
        f'<h1 style="page-break-before:auto;">{html.escape(book_title)}</h1>'
        f'<p style="text-indent:0;text-align:center;margin-top:3em;font-size:0.9em;">© {COPYRIGHT_YEAR} {html.escape(AUTHOR_NAME)}</p>'
        f"</div>"
    )
    xhtml_items.append(("title.xhtml", book_title, wrap_xhtml(book_title, title_body)))

    if note_title:
        note_body = f"<h2>{html.escape(note_title)}</h2>" + "".join(
            f"<p>{html.escape(p)}</p>" for p in note_paragraphs
        )
        xhtml_items.append(("note.xhtml", note_title, wrap_xhtml(note_title, note_body)))

    current_book: str | None = None
    for idx, ch_path_str in enumerate(chapter_paths, start=1):
        h1, h2, epigraph, paragraphs = parse_markdown_file(Path(ch_path_str))
        parts: list[str] = []
        if h1 and h1 != current_book:
            current_book = h1
            parts.append(f"<h1>{html.escape(h1)}</h1>")
        if h2:
            parts.append(f"<h2>{html.escape(h2)}</h2>")
        if epigraph:
            parts.append(f"<blockquote>{html.escape(epigraph)}</blockquote>")
        parts.extend(f"<p>{html.escape(p)}</p>" for p in paragraphs)
        label = f"{h1} — {h2}" if h1 and h2 else (h2 or h1 or f"Chapitre {idx}")
        xhtml_items.append((f"ch-{idx:02d}.xhtml", label, wrap_xhtml(label, "".join(parts))))

    nav_links = "".join(
        f'<li><a href="{fname}">{html.escape(label)}</a></li>'
        for fname, label, _ in xhtml_items
    )
    nav_xhtml = wrap_xhtml(
        "Table des matières",
        f'<nav epub:type="toc" xmlns:epub="http://www.idpf.org/2007/ops"><h2>Table des matières</h2><ol>{nav_links}</ol></nav>',
    )

    manifest_items = [
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
    ] + [
        f'<item id="item-{i}" href="{fname}" media-type="application/xhtml+xml"/>'
        for i, (fname, _, _) in enumerate(xhtml_items)
    ]
    spine_items = [f'<itemref idref="item-{i}"/>' for i in range(len(xhtml_items))]

    opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">\n'
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'    <dc:identifier id="uid">urn:uuid:{book_uuid}</dc:identifier>\n'
        f"    <dc:title>{html.escape(book_title)}</dc:title>\n"
        f"    <dc:creator>{html.escape(AUTHOR_NAME)}</dc:creator>\n"
        "    <dc:language>fr</dc:language>\n"
        "    <meta property=\"dcterms:modified\">2026-12-02T00:00:00Z</meta>\n"
        "  </metadata>\n"
        f'  <manifest>{"".join(manifest_items)}</manifest>\n'
        f'  <spine>{"".join(spine_items)}</spine>\n'
        "</package>\n"
    )

    container_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        "  <rootfiles>\n"
        '    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>\n'
        "  </rootfiles>\n"
        "</container>\n"
    )

    with zipfile.ZipFile(epub_path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", css, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        for fname, _, content in xhtml_items:
            zf.writestr(f"OEBPS/{fname}", content, compress_type=zipfile.ZIP_DEFLATED)

    return epub_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate print-ready book PDFs and EPUB via Typst.")
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=ROOT_DIR / DEFAULT_TITLE,
        help="Directory containing 00-note-d-intention.md and livre-*/chapitre-*.md",
    )
    parser.add_argument("--title", default=DEFAULT_TITLE, help="Book title")
    parser.add_argument("--prefix", default=DEFAULT_PREFIX, help="Output filename prefix")
    parser.add_argument("--isbn", default=None, help="Optional ISBN override for the selected edition")
    parser.add_argument("--spine-in", type=float, default=None, help="Optional spine width in inches")
    parser.add_argument(
        "--edition",
        choices=["all", "ebook", *EDITIONS.keys()],
        default="all",
        help="Edition to build (default: all).",
    )
    args = parser.parse_args()

    if args.edition in EDITIONS:
        out_pdf, out_cover, pages = compile_edition(
            args.source_dir, args.title, args.prefix, args.edition, args.isbn, args.spine_in
        )
        print(f"Generated {out_pdf} ({out_pdf.stat().st_size / 1024:.1f} KiB, {pages} pages)")
        print(f"Generated {out_cover} ({out_cover.stat().st_size / 1024:.1f} KiB)")
        return 0

    if args.edition == "ebook":
        png, jpg = build_front_cover_images(args.title, args.prefix)
        epub = build_epub(args.source_dir, args.title, args.prefix)
        print(f"Generated {png} ({png.stat().st_size / 1024:.1f} KiB)")
        print(f"Generated {jpg} ({jpg.stat().st_size / 1024:.1f} KiB)")
        print(f"Generated {epub} ({epub.stat().st_size / 1024:.1f} KiB)")
        return 0

    for key in EDITIONS:
        out_pdf, out_cover, pages = compile_edition(args.source_dir, args.title, args.prefix, key)
        print(f"Generated {out_pdf} ({out_pdf.stat().st_size / 1024:.1f} KiB, {pages} pages)")
        print(f"Generated {out_cover} ({out_cover.stat().st_size / 1024:.1f} KiB)")

    png, jpg = build_front_cover_images(args.title, args.prefix)
    epub = build_epub(args.source_dir, args.title, args.prefix)
    print(f"Generated {png} ({png.stat().st_size / 1024:.1f} KiB)")
    print(f"Generated {jpg} ({jpg.stat().st_size / 1024:.1f} KiB)")
    print(f"Generated {epub} ({epub.stat().st_size / 1024:.1f} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
