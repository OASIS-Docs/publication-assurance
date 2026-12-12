#!/usr/bin/env python3
# Copyright 2026 OASIS Open
# SPDX-License-Identifier: Apache-2.0
# Authored by Michael Coletta, Technical Advisor to OASIS Open.
"""Rendering checks: what a published PDF and HTML look like, measured.

pub-check reads the text of a package. A cover with no OASIS logo, a PDF saved
with a stand-in font, a page of "Error! Reference source not found" and a
missing footer all have perfectly good text, so every text check stays green.
Both published stages of OpenDocument v1.4 Errata 01 (CSD01 on 19 November
2026, Approved Errata on 11 December 2026) had no logo on the PDF cover, and
both audits said PASS.

These checks open the PDF, render page 1, and measure:

  cover-logo         the head of page 1 of the PDF shows the OASIS logo (an
                     embedded image or vector artwork, compared in shape and
                     in colour with the official logo files from
                     docs.oasis-open.org/templates/); the HTML's cover carries
                     it too. A superseded logo file passes with a warning
  broken-references  no "Error! Reference source not found" or its relatives
                     (Word and LibreOffice in English, German and French;
                     LaTeX's "??"; "[?]" for a citation) anywhere in the PDF,
                     footers included, or the HTML, except inside a passage
                     declared with --quoted (an Errata quoting the published
                     wording it corrects): the passage, its count and the
                     reason are checked against the text, and one error text
                     outside a declared passage fails
  page-size          every page is A4 or US Letter, one size for the document,
                     and the same size as the exemplar
  footer             every page has the OASIS footer: the copyright line and
                     its own page number
  fonts              no font left unembedded; no stand-in font (Liberation,
                     DejaVu, Nimbus and the like) unless the exemplar embeds
                     the same one; body and title families match the exemplar
  cover-layout       page 1 beside the exemplar's page 1: the logo's place
                     and width, title size and colour, cover-label colour,
                     left margin

The exemplar is the previous OASIS Standard of the same work, never the TC's
own earlier stage: an earlier stage with the same fault agrees with the fault.
Without --exemplar the two comparisons report NOT EVALUATED, which is not a
pass.

    render_checks.py TARGET.pdf [--html TARGET.html] [--exemplar EXEMPLAR.pdf]
                     [--json] [--out report.json] [--pair-png pair.png] [--logo FILE]
                     [--quoted DECLARATION.json]

TARGET, --html and --exemplar each take a file or an https URL. A URL is
fetched fresh (a cache-busting query is added) and the report records the
address, its Last-Modified date and the SHA-256 of what was read, so a
post-publication report can show it measured the files readers get.

An exemplar made with another tool (the previous Standard came from Word and
this PDF from Typst, say) cannot tell what this one's fonts, cover and page
size should be. Those comparisons then report NOT COMPARABLE: not a pass. Name
an OASIS Standard made with the same tool, or have the audit record declare
the change of tool. The parts that need no exemplar still run: the logo, the
embedding of every font, the footer, the page size being A4 or US Letter.

Exit 0: every check passed. 1: a check failed. 2: a check could not be
evaluated (no exemplar, or a file that could not be read). 3: the exemplar was
made with another tool, so a comparison was not made. 5: bad invocation.

Needs PyMuPDF and Pillow. What it cannot see: whether the words are right
(verify/verify_pdf.py compares those); the footer's document identifier,
stage name and date; running headers; the layout of any page after the first;
PDF bookmarks, link targets, metadata and tagging (CHANGELOG.md, Known gaps).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unicodedata
import urllib.parse
import urllib.request
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

try:
    try:
        import pymupdf as fitz      # PyMuPDF 1.24 and later
    except ImportError:
        import fitz                 # the name older PyMuPDF installs under
    from PIL import Image
    DEPENDENCIES_MISSING = ""
except ImportError as _e:  # the caller reports NOT EVALUATED, never a pass
    fitz = Image = None
    DEPENDENCIES_MISSING = str(_e)

VERSION = "1.18.0"
PASS, FAIL, NOT_EVALUATED = "PASS", "FAIL", "NOT_EVALUATED"
# The exemplar was made with another tool (Word, LibreOffice, wkhtmltopdf,
# Chrome, Typst ...), so its fonts, cover measurements and page size say
# nothing about this PDF. Not a pass: the audit record must declare the
# change of tool, or name an exemplar made with the same one.
NOT_COMPARABLE = "NOT_COMPARABLE"
TOOLCHAINS = (("LibreOffice", r"libreoffice|openoffice"), ("Microsoft Word", r"microsoft|\bword\b"),
              ("wkhtmltopdf", r"wkhtmltopdf"), ("Typst", r"typst"),
              ("Chrome", r"skia|chrom"), ("LaTeX", r"tex\b|xdvipdfmx|dvips"),
              ("Prince", r"prince"), ("WeasyPrint", r"weasyprint"),
              ("Antenna House", r"antenna"), ("Apache FOP", r"\bfop\b"),
              ("Acrobat", r"acrobat|distiller"))

ASSETS = Path(__file__).resolve().parent.parent / "assets"
# The official logo files, as served from docs.oasis-open.org/templates/.
LOGO_FILES = ("OASISLogo-v3.0.png", "OASISLogo-v2.0.jpg", "OASISLogo.jpg")
CURRENT_LOGO = "OASISLogo-v3.0.png"
LOGO_URL_RE = re.compile(
    r"^https?://docs\.oasis-open\.org/templates/(OASISLogo(?:-v[23]\.0)?\.(?:png|jpg))$", re.I)

# How alike a candidate and an official logo must be (Pearson correlation of
# the two trimmed, 96 by 20 greyscale pictures) to count as the logo. The
# vector logo in OpenDocument v1.4 OS Part 1 scores above 0.9 and the JPEG in
# Part 4 above 0.9; a line of title text scores below 0.3.
LOGO_MIN_CORRELATION = 0.6
LOGO_GRID = (96, 20)
# The correlation is of greyscale pictures, so it cannot tell the logo from
# the same shape in other colours. The colour of a picture's ink (the mean of
# the darker half of its non-white pixels) must be within this distance, in
# 8-bit RGB, of the official file's. Measured on 11 Dec 2026: the logo on 45
# live covers is 7 to 15 from the official file; the official v3.0 logo with
# its colour channels swapped is 77, and in greyscale 59.
LOGO_MAX_COLOUR_DISTANCE = 40.0
LOGO_COLOUR_WIDTH = 240
# The logo sits at the head of the cover. Without an exemplar, its centre must
# be in the top part of page 1; with one, its place is compared with the
# exemplar's, as a share of the page (cover-layout).
LOGO_TOP_SHARE = 0.4
LOGO_PLACE_TOLERANCE = 0.08

# What a renderer prints where a reference, a field or a table of contents
# could not be made. Word and LibreOffice in English, German and French (a
# document made on a machine set to another language prints that language's
# text), then the stand-ins LaTeX and pandoc leave: "??" after a word that
# introduces a reference ("Section ??"), and "[?]" standing alone where a
# citation should be. Each entry is (text as read, the same with spaces gone).
_REFERENCE_WORDS = (r"(?:sections?|figures?|tables?|chapters?|appendix|appendices|annex(?:es)?|"
                    r"clauses?|equations?|listings?|examples?|pages?|§)")
_BROKEN_REFERENCE_PATTERNS = [(p, p.replace(r"\s+", "").replace(r"\s*", "")) for p in (
    r"Error!?:?\s+Reference\s+source\s+not\s+found",
    r"Error!?:?\s+Bookmark\s+not\s+defined",
    r"Error!?:?\s+No\s+text\s+of\s+specified\s+style",
    r"Error!?:?\s+Unknown\s+(?:document\s+property|switch|op\s+code)",
    r"Error!?:?\s+Not\s+a\s+valid\s+(?:bookmark|link|filename|result\s+for\s+table|"
    r"heading\s+level\s+range|embedded\s+object)",
    r"Error!?:?\s+Hyperlink\s+reference\s+not\s+valid",
    r"Error!?:?\s+No\s+(?:table\s+of\s+(?:contents|figures)|index)\s+entries\s+found",
    r"Error!?:?\s+Main\s+Document\s+Only",
    r"Error!?:?\s+File\s*name\s+not\s+specified",
    r"Error!?:?\s+No\s+(?:bookmark\s+name\s+given|sequence\s+specified|"
    r"property\s+name\s+supplied|topic\s+specified)",
    r"Error!?:?\s+(?:AutoText\s+entry|Document\s+Variable|Style)\s+not\s+defined",
    r"Error!?:?\s+Use\s+the\s+Home\s+tab\s+to\s+apply",
    r"Error!?:?\s+Cannot\s+open\s+file",
    r"Fehler[!:]\s+(?:Verweisquelle|Verweis|Referenz)\s+(?:konnte\s+)?nicht\s+gefunden",
    r"Fehler[!:]\s+Textmarke\s+nicht\s+definiert",
    r"Fehler[!:]\s+Kein\s+Text\s+mit\s+angegebener\s+Formatvorlage",
    r"Fehler[!:]\s+Keine\s+(?:Eintr\u00e4ge|g\u00fcltige\s+Verkn\u00fcpfung)",
    r"Fehler[!:]\s+Hyperlink-Referenz\s+ung\u00fcltig",
    r"Fehler[!:]\s+Nur\s+Hauptdokument",
    r"Fehler[!:]\s+Dateiname\s+nicht\s+angegeben",
    r"Erreur\s*[!:]\s+Source\s+d[ue]\s+(?:la\s+)?(?:renvoi|r\u00e9f\u00e9rence)\s+"
    r"(?:introuvable|non\s+trouv\u00e9e)",
    r"Erreur\s*[!:]\s+Signet\s+non\s+d\u00e9fini",
    r"Erreur\s*[!:]\s+R\u00e9f\u00e9rence\s+de\s+lien\s+hypertexte\s+non\s+valide",
    r"Erreur\s*[!:]\s+Aucune\s+entr\u00e9e\s+de\s+table",
    r"Erreur\s*[!:]\s+Document\s+principal\s+seulement",
    r"Erreur\s*[!:]\s+Nom\s+du\s+fichier\s+non\s+sp\u00e9cifi\u00e9",
    _REFERENCE_WORDS + r"\s+\?\?(?!\?)",
)] + [
    (r"(?:(?<=\s)|^)\[\?\](?=[\s.,;:)]|$)", r"\[\?\](?![\]*+?{(|\\\w])"),
]
BROKEN_REFERENCE_RES = [re.compile(p, re.I) for p, _ in _BROKEN_REFERENCE_PATTERNS]
# The same texts with the spaces gone, for text that has been squeezed.
BROKEN_REFERENCE_SQUEEZED_RES = [re.compile(p, re.I) for _, p in _BROKEN_REFERENCE_PATTERNS]
_PLAIN_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})

PAGE_SIZES = {"A4": (595.28, 841.89), "US Letter": (612.0, 792.0)}
PAGE_TOLERANCE_PT = 3.0

# Fonts a renderer puts in when the machine lacks the font the document asks
# for. One of these in a published PDF means it was made on the wrong machine,
# unless the exemplar was published the same way.
STAND_IN_FAMILIES = ("liberation", "dejavu", "nimbus", "freesans", "freeserif", "freemono",
                     "carlito", "caladea", "tinos", "arimo", "cousine", "droidsans",
                     "bitstreamvera", "lastresort")
SYMBOL_FAMILIES = ("opensymbol", "symbol", "wingdings", "zapfdingbats", "starsymbol")

COVER_LABEL_RE = re.compile(
    r"^\s*(This (?:stage|version)|Previous (?:stage|version)|Latest (?:stage|version)|"
    r"Technical Committee|Chairs?|Editors?|Project|Open Project)\s*:\s*$", re.I)

# The stage a cover states, on a line of its own under the title: what an
# audit reads to know an exemplar is an OASIS Standard.
COVER_STAGE_RE = re.compile(
    r"^\s*((?:Candidate\s+)?OASIS\s+Standard(?:\s+\d+)?(?:\s+incorporating\s+.{0,60})?|"
    r"OASIS\s+Approved\s+Errata(?:\s+\d+)?|Approved\s+Errata(?:\s+\d+)?|"
    r"(?:Committee|Project)\s+(?:Specification|Note)(?:\s+Draft)?(?:\s+\d+)?"
    r"(?:\s*/\s*Public\s+Review\s+Draft\s+\d+)?|Working\s+Draft(?:\s+\d+)?)\s*$", re.I)

FOOTER_BAND = 0.11          # the bottom share of a page the footer sits in
COPYRIGHT_RE = re.compile(r"(?:©|\(c\)|Copyright).{0,20}OASIS\s+Open", re.I | re.S)


# ---------------------------------------------------------------- inputs ----

class Source:
    """One input, a file or a URL, read once, with what a report must say
    about it: where it came from and the SHA-256 of what was read."""

    def __init__(self, ref: str) -> None:
        self.ref = ref
        self.is_url = bool(re.match(r"^https?://", ref))
        self.last_modified = ""
        if self.is_url:
            self.data = self._fetch(ref)
        else:
            self.data = Path(ref).read_bytes()
        self.sha256 = hashlib.sha256(self.data).hexdigest()

    def _fetch(self, url: str) -> bytes:
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https":
            raise ValueError(f"only https URLs are read: {url}")
        bust = f"rendercheck={hashlib.sha256(os.urandom(8)).hexdigest()[:10]}"
        query = f"{parts.query}&{bust}" if parts.query else bust
        fresh = urllib.parse.urlunsplit(parts._replace(query=query))
        req = urllib.request.Request(fresh, headers={
            "User-Agent": "Mozilla/5.0 (oasis-render-checks)", "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310 - https only
            self.last_modified = resp.headers.get("Last-Modified", "")
            return resp.read()

    def describe(self) -> dict:
        d = {"source": self.ref, "kind": "live URL" if self.is_url else "file",
             "sha256": self.sha256, "bytes": len(self.data)}
        if self.last_modified:
            d["last_modified"] = self.last_modified
        return d


def family(font_name: str) -> str:
    """ArialMT, BAAAAA+LiberationSans-Bold and Arial-ItalicMT are families
    arial, liberationsans and arial."""
    name = re.sub(r"^[A-Z]{6}\+", "", font_name)
    name = re.split(r"[-,]", name)[0]
    name = re.sub(r"(?:PS)?MT$|PS$", "", name)
    name = re.sub(r"(?i)(bold|italic|oblique|regular)+$", "", name)
    return re.sub(r"[\s_]", "", name).lower()


class Pdf:
    """A PDF and the measurements the checks share."""

    def __init__(self, source: Source) -> None:
        self.source = source
        self.doc = fitz.open(stream=source.data, filetype="pdf")
        self.page_count = self.doc.page_count
        self._spans: dict[int, list[dict]] = {}

    def spans(self, index: int) -> list[dict]:
        if index not in self._spans:
            out = []
            for block in self.doc[index].get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        if span["text"].strip():
                            out.append(span)
            self._spans[index] = out
        return self._spans[index]

    def toolchain(self) -> str:
        """The tool that made the PDF, from its own Creator and Producer."""
        meta = self.doc.metadata or {}
        made_by = f"{meta.get('creator') or ''} {meta.get('producer') or ''}".strip()
        for name, pattern in TOOLCHAINS:
            if re.search(pattern, made_by, re.I):
                return name
        return made_by or "unknown"

    def render(self, index: int, clip=None, dpi: int = 100):
        """Part of a page as a colour picture."""
        pix = self.doc[index].get_pixmap(dpi=dpi, clip=clip, colorspace=fitz.csRGB, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

    def render_rgb(self, index: int, dpi: int = 72):
        pix = self.doc[index].get_pixmap(dpi=dpi, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

    def size_class(self, index: int) -> str:
        r = self.doc[index].rect
        short, long_ = sorted((r.width, r.height))
        for name, (w, h) in PAGE_SIZES.items():
            if abs(short - w) <= PAGE_TOLERANCE_PT and abs(long_ - h) <= PAGE_TOLERANCE_PT:
                return name
        return f"{r.width:.0f} x {r.height:.0f} pt"

    def fonts(self) -> list[dict]:
        seen = {}
        for i in range(self.page_count):
            for xref, ext, kind, basefont, _name, _enc in self.doc.get_page_fonts(i):
                if kind == "Type3" or not basefont:
                    continue        # glyphs drawn in the file itself: nothing to embed
                seen[basefont] = {"name": basefont, "family": family(basefont),
                                  "embedded": bool(ext and ext != "n/a"), "type": kind}
        return sorted(seen.values(), key=lambda f: f["name"])

    def family_weights(self, pages: int = 12) -> dict[str, int]:
        """Characters set in each family over the first pages: which font the
        reader is actually reading."""
        weights: dict[str, int] = {}
        for i in range(min(pages, self.page_count)):
            for span in self.spans(i):
                fam = family(span["font"])
                weights[fam] = weights.get(fam, 0) + len(span["text"].strip())
        return weights

    def stage_on_cover(self) -> str:
        """The stage page 1 states on a line of its own ("OASIS Standard",
        "Committee Specification Draft 02"), or "" when it states none."""
        for line in self.doc[0].get_text().splitlines():
            m = COVER_STAGE_RE.match(line)
            if m:
                return re.sub(r"\s+", " ", m.group(1)).strip()
        return ""

    def cover(self) -> dict:
        """What page 1 is made of: title, cover labels, left margin, logo."""
        spans = self.spans(0)
        page = self.doc[0].rect
        out: dict = {"page_width": round(page.width, 1), "page_height": round(page.height, 1)}
        if spans:
            biggest = max(s["size"] for s in spans)
            title = next(s for s in spans if s["size"] == biggest)
            out["title"] = {"size": round(title["size"], 1), "colour": f"#{title['color']:06x}",
                            "family": family(title["font"]), "x": round(title["bbox"][0], 1),
                            "y": round(title["bbox"][1], 1), "text": title["text"].strip()}
            body = [s for s in spans if s["bbox"][3] < page.height * (1 - FOOTER_BAND)]
            out["left_margin"] = round(min(s["bbox"][0] for s in body), 1) if body else None
            labels = [s for s in spans if COVER_LABEL_RE.match(s["text"])]
            out["label_colours"] = sorted({f"#{s['color']:06x}" for s in labels})
            out["labels"] = sorted({s["text"].strip() for s in labels})
        return out


# ------------------------------------------------------------------ logo ----

def _trim(img):
    """Crop a picture to its ink."""
    mask = img.convert("L").point(lambda v: 255 if v < 235 else 0)
    box = mask.getbbox()
    return img.crop(box) if box else None


def _ink_colour(img) -> tuple[float, float, float] | None:
    """The colour of a picture's ink: the mean RGB of the darker half of its
    non-white pixels, so the pale edge of each stroke does not count."""
    rgb = img.convert("RGB")
    if rgb.width > LOGO_COLOUR_WIDTH:       # one scale for every picture measured
        rgb = rgb.resize((LOGO_COLOUR_WIDTH,
                          max(1, round(rgb.height * LOGO_COLOUR_WIDTH / rgb.width))),
                         Image.LANCZOS)
    grey = rgb.convert("L").tobytes()
    data = rgb.tobytes()
    ink = sorted((g, i) for i, g in enumerate(grey) if g < 235)
    if not ink:
        return None
    ink = ink[:max(1, len(ink) // 2)]
    return tuple(sum(data[i * 3 + c] for _, i in ink) / len(ink) for c in range(3))


def _colour_distance(a, b) -> float:
    if a is None or b is None:
        return 442.0            # as far apart as two colours can be
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _grid(img):
    return list(img.convert("L").resize(LOGO_GRID, Image.LANCZOS).tobytes())


def _correlation(a: list[int], b: list[int]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va == 0 or vb == 0:
        return 0.0
    return cov / (va * vb) ** 0.5


def _on_white(img):
    img = img.convert("RGBA")
    white = Image.new("RGBA", img.size, (255, 255, 255, 255))
    return Image.alpha_composite(white, img).convert("RGB")


EXTRA_PREFIX = "extra:"


def reference_logos(extra: tuple[str, ...] = ()) -> dict[str, dict]:
    """The official OASIS logo files, and any logo named with --logo: an Open
    Project's cover carries the project's own logo (NIEMOpen's, for one).
    The official files come first and are keyed by their own names; a --logo
    file is keyed "extra:<its name>", so it can never stand in for an official
    file, and one named like an official file is refused. Each entry records
    the file's path, SHA-256 and kind (official or extra), and the report
    lists them, so an audit can see which picture the cover matched."""
    refs = {}
    official = {n.lower() for n in LOGO_FILES}
    for path, kind in ([(ASSETS / name, "official") for name in LOGO_FILES]
                       + [(Path(p), "extra") for p in extra]):
        if kind == "extra" and path.name.lower() in official:
            raise ValueError(f"--logo {path} has the name of an official OASIS logo file; an "
                             f"Open Project's own logo must be named for the project")
        name = path.name if kind == "official" else EXTRA_PREFIX + path.name
        if not path.is_file():
            if kind == "extra":
                raise FileNotFoundError(f"--logo {path} is not a file")
            continue
        if name in refs:
            raise ValueError(f"--logo {path}: two logo files share the name {path.name}")
        data = path.read_bytes()
        trimmed = _trim(_on_white(Image.open(io.BytesIO(data))))
        refs[name] = {"sha256": hashlib.sha256(data).hexdigest(), "grid": _grid(trimmed),
                      "aspect": trimmed.width / trimmed.height, "colour": _ink_colour(trimmed),
                      "kind": kind, "path": str(path.resolve())}
    return refs


def logo_kind(name: str) -> str:
    """official, extra, or (none): which kind of reference a match was."""
    if not name:
        return "(none)"
    return "extra" if name.startswith(EXTRA_PREFIX) else "official"


def match_logo(img, refs: dict[str, dict]) -> tuple[str, float, float]:
    """The official logo a picture is most like: its name, how alike the two
    are in shape (greyscale correlation), and how far apart their ink colours
    are. The logo is both: the shape at LOGO_MIN_CORRELATION or more and the
    colour within LOGO_MAX_COLOUR_DISTANCE (is_logo)."""
    trimmed = _trim(img)
    if trimmed is None or trimmed.width < 12 or trimmed.height < 4:
        return "", 0.0, 442.0
    aspect = trimmed.width / trimmed.height
    grid = _grid(trimmed)
    colour = _ink_colour(trimmed)
    best = ("", 0.0, 442.0)
    for name, ref in refs.items():
        if not 0.6 <= aspect / ref["aspect"] <= 1.6:
            continue
        score = _correlation(grid, ref["grid"])
        distance = _colour_distance(colour, ref["colour"])
        # a match in shape and colour beats a better match in shape alone; the
        # official files come first, so an extra file only as good never wins
        if (is_logo(score, distance), score) > (is_logo(best[1], best[2]), best[1]):
            best = (name, score, distance)
    return best


def is_logo(score: float, distance: float) -> bool:
    return score >= LOGO_MIN_CORRELATION and distance <= LOGO_MAX_COLOUR_DISTANCE


def _ink_bands(img) -> list[tuple[int, int]]:
    """Runs of rows that carry ink, top to bottom. A row inked across more
    than half the page is a rule (the template draws one under the logo), and
    is painted out first so it is not measured as part of the artwork."""
    img = img.convert("L")
    w, h = img.size
    px = img.load()
    for y in range(h):
        if sum(1 for x in range(0, w, 2) if px[x, y] < 235) > w // 4:
            for x in range(w):
                px[x, y] = 255
    bands, start = [], None
    for y in range(h):
        inked = any(px[x, y] < 235 for x in range(0, w, 2))
        if inked and start is None:
            start = y
        elif not inked and start is not None:
            bands.append((start, y))
            start = None
    if start is not None:
        bands.append((start, h))
    return bands, img


def pdf_logo_candidates(pdf: Pdf) -> list[dict]:
    """Everything on page 1 that could be a logo: each embedded image, and the
    artwork above the first line of text (a vector logo is not an image)."""
    page = pdf.doc[0]
    out = []
    for info in page.get_image_info():
        box = fitz.Rect(info["bbox"]) & page.rect
        if box.is_empty or box.width < 20 or box.height < 6:
            continue
        out.append({"kind": "embedded image", "box": box, "picture": pdf.render(0, clip=box, dpi=150)})
    spans = pdf.spans(0)
    first_text = min((s["bbox"][1] for s in spans), default=page.rect.height * 0.3)
    if first_text > 20:
        head = fitz.Rect(0, 0, page.rect.width, first_text)
        picture = pdf.render(0, clip=head, dpi=150)
        scale = 72 / 150
        bands, without_rules = _ink_bands(picture)
        white = Image.new("RGB", picture.size, "white")
        # the colour picture, with the rules painted out as _ink_bands did
        picture = Image.composite(picture, white,
                                  without_rules.point(lambda v: 255 if v < 250 else 0))
        for top, bottom in bands:
            if bottom - top < 12:        # a rule, not artwork
                continue
            band = picture.crop((0, top, picture.width, bottom))
            mask = band.convert("L").point(lambda v: 255 if v < 235 else 0).getbbox()
            if not mask:
                continue
            box = fitz.Rect(mask[0] * scale, top * scale, mask[2] * scale, bottom * scale)
            out.append({"kind": "artwork above the title", "box": box, "picture": band})
    return out


class CoverImages(HTMLParser):
    """The <img> elements of an HTML document, in order, with where the first
    heading falls among them."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.images: list[dict] = []
        self.before_first_heading = True

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            a = dict(attrs)
            self.images.append({"src": a.get("src") or "", "alt": a.get("alt") or "",
                                "cover": self.before_first_heading})
        elif tag in ("h2", "h3"):
            self.before_first_heading = False


def _svg_without_gradients(data: bytes) -> bytes:
    """An SVG with each gradient fill replaced by the gradient's first
    colour. MuPDF paints a gradient-filled shape black, which is not the
    picture a browser shows (the mark of the logo in OpenDocument v1.4 OS's
    HTML is a blue gradient)."""
    text = data.decode("utf-8", "replace")
    first = {}
    for m in re.finditer(r"<(linear|radial)Gradient\b[^>]*\bid=[\"']([^\"']+)[\"'][^>]*>(.*?)"
                         r"</\1Gradient>", text, re.S | re.I):
        stop = re.search(r"stop-color\s*[:=]\s*[\"']?\s*(#[0-9a-f]{3,8}|[a-z]+|rgb\([^)]*\))",
                         m.group(3), re.I)
        if stop:
            first[m.group(2)] = stop.group(1)
    for ident, colour in first.items():
        text = re.sub(r"url\(\s*[\"']?#" + re.escape(ident) + r"[\"']?\s*\)", colour, text)
    return text.encode("utf-8")


def _picture_from_bytes(data: bytes, hint: str):
    if "svg" in hint.lower() or data.lstrip()[:5] in (b"<?xml", b"<svg "):
        doc = fitz.open(stream=_svg_without_gradients(data), filetype="svg")
        pix = doc[0].get_pixmap(dpi=150, colorspace=fitz.csRGB, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return _on_white(Image.open(io.BytesIO(data)))


def html_logo(html: Source, refs: dict[str, dict]) -> dict:
    """Whether the HTML's cover carries the logo, and how that was settled."""
    parser = CoverImages()
    parser.feed(html.data.decode("utf-8", "replace"))
    cover = [i for i in parser.images if i["cover"]] or parser.images[:3]
    tried = []
    for img in cover:
        src = img["src"]
        m = LOGO_URL_RE.match(src)
        if m:
            return {"found": True, "how": "the address of the official logo", "logo": m.group(1),
                    "src": src}
        data, hint = None, src[:40]
        try:
            if src.startswith("data:"):
                head, _, body = src.partition(",")
                # UBL 2.5's logo is base64 with URL-encoded line breaks in it
                data = (base64.b64decode(urllib.parse.unquote(body)) if ";base64" in head
                        else urllib.parse.unquote_to_bytes(body))
                hint = head
            elif src and not re.match(r"^[a-z]+:", src, re.I) and not html.is_url:
                local = Path(html.ref).parent / urllib.parse.unquote(src.split("?")[0])
                if local.is_file():
                    data = local.read_bytes()
            elif src and html.is_url:
                data = Source(urllib.parse.urljoin(html.ref, src)).data
        except Exception as e:  # noqa: BLE001 - an unreadable image is not the logo
            tried.append(f"{src[:60]} (unreadable: {e})")
            continue
        if data is None:
            tried.append(f"{src[:60]} (not read)")
            continue
        sha = hashlib.sha256(data).hexdigest()
        for name, ref in refs.items():
            if sha == ref["sha256"]:
                return {"found": True, "how": "the same file as the official logo", "logo": name,
                        "src": src[:80]}
        try:
            name, score, distance = match_logo(_picture_from_bytes(data, hint), refs)
        except Exception as e:  # noqa: BLE001
            tried.append(f"{src[:60]} (not a picture: {e})")
            continue
        if is_logo(score, distance):
            return {"found": True, "how": f"the picture matches the official logo ({score:.2f})",
                    "logo": name, "src": src[:80]}
        if score >= LOGO_MIN_CORRELATION:
            tried.append(f"{src[:60]} (the logo's shape at {score:.2f}, in other colours: "
                         f"{distance:.0f} from the official file's)")
        else:
            tried.append(f"{src[:60]} (best match {score:.2f})")
    return {"found": False, "images_on_cover": len(cover), "tried": tried}


def best_logo(pdf: Pdf, refs: dict[str, dict]) -> dict:
    """The picture on page 1 most like an official logo."""
    best = {"logo": "", "score": 0.0, "distance": 442.0, "kind": "", "box": None}
    candidates = pdf_logo_candidates(pdf)
    for cand in candidates:
        name, score, distance = match_logo(cand["picture"], refs)
        # the first of two equally good candidates is kept: an embedded image
        # before the same picture found again as artwork above the title
        if (is_logo(score, distance), round(score, 2)) > (
                is_logo(best["score"], best["distance"]), round(best["score"], 2)):
            best = {"logo": name, "score": score, "distance": distance, "kind": cand["kind"],
                    "box": [round(v, 1) for v in cand["box"]]}
    return {"best": best, "candidates": len(candidates)}


# ---------------------------------------------------------------- checks ----

class Check:
    """One rendering check. Subclasses set `id` and `needs_exemplar` and
    implement measure(), which returns (passed, observed, expected, message)."""

    id = ""
    needs_exemplar = False

    def run(self, ctx: "Context") -> dict:
        if self.needs_exemplar and ctx.exemplar is None:
            return self.result(NOT_EVALUATED, {}, "the exemplar's measurements",
                               "NOT EVALUATED: no exemplar was given. Name the previous OASIS "
                               "Standard of the same work with --exemplar.")
        self.warnings: list[str] = []
        try:
            passed, observed, expected, message = self.measure(ctx)
        except Exception as e:  # noqa: BLE001 - a check that crashed did not pass
            out = self.result(NOT_EVALUATED, {}, "",
                              f"NOT EVALUATED: the check failed to run: {e!r}")
            out["crashed"] = True
            return out
        result = NOT_COMPARABLE if passed == NOT_COMPARABLE else PASS if passed else FAIL
        out = self.result(result, observed, expected, message)
        out["warnings"] = list(self.warnings)
        return out

    def result(self, result, observed, expected, message) -> dict:
        return {"id": self.id, "result": result, "observed": observed, "expected": expected,
                "message": message, "warnings": [], "crashed": False}

    def measure(self, ctx: "Context"):
        raise NotImplementedError


class CoverLogo(Check):
    """The OASIS logo at the head of page 1, in its own shape and colours,
    and on the HTML cover. A superseded logo file (the two before
    OASISLogo-v3.0.png) is accepted with a warning: publications made before
    2021 carry them, and an Errata is made to look like the standard it
    corrects, so the old logo can be the right one."""

    id = "cover-logo"

    def measure(self, ctx):
        refs = ctx.logos
        found = best_logo(ctx.pdf, refs)
        best, candidates = found["best"], found["candidates"]
        page = ctx.pdf.doc[0].rect
        shaped = best["score"] >= LOGO_MIN_CORRELATION
        coloured = shaped and best["distance"] <= LOGO_MAX_COLOUR_DISTANCE
        centre = ((best["box"][1] + best["box"][3]) / 2 / page.height) if best["box"] else None
        placed = coloured and centre is not None and centre <= LOGO_TOP_SHARE
        pdf_found = placed
        observed = {"pdf_page_1_candidates": candidates,
                    "pdf_best_match": round(best["score"], 2),
                    "pdf_colour_distance": round(best["distance"], 1) if shaped else None,
                    "pdf_logo": best["logo"] if pdf_found else "(none)",
                    "pdf_logo_match": logo_kind(best["logo"]) if pdf_found else "(none)",
                    "pdf_logo_kind": best["kind"] if pdf_found else "(none)",
                    "pdf_logo_box_pt": best["box"] if pdf_found else None,
                    "pdf_logo_centre_down_the_page": round(centre, 2) if shaped and centre else None}
        problems = []
        if not shaped:
            problems.append(
                f"Page 1 of the PDF does not show the OASIS logo: {candidates} candidate "
                f"picture(s) on the page, best match {best['score']:.2f} against the official "
                f"logo files (a match is {LOGO_MIN_CORRELATION} or more).")
        elif not coloured:
            problems.append(
                f"Page 1 of the PDF shows the OASIS logo's shape in other colours: its ink is "
                f"{best['distance']:.0f} from {best['logo']}'s in RGB (the logo is within "
                f"{LOGO_MAX_COLOUR_DISTANCE:.0f}).")
        elif not placed:
            problems.append(
                f"The OASIS logo is not at the head of page 1: its centre is {centre:.0%} of the "
                f"way down the page (the head is the top {LOGO_TOP_SHARE:.0%}).")
        if pdf_found and best["logo"] in LOGO_FILES and best["logo"] != CURRENT_LOGO:
            self.warnings.append(
                f"Superseded logo: page 1 of the PDF carries {best['logo']}; the current logo "
                f"is {CURRENT_LOGO}. Right only where the document is made to match an "
                f"earlier publication that carries it.")
        if ctx.html is not None:
            h = html_logo(ctx.html, refs)
            h["match"] = logo_kind(h.get("logo", "")) if h["found"] else "(none)"
            observed["html"] = h
            if not h["found"]:
                problems.append(
                    f"The HTML's cover does not carry the OASIS logo: {h['images_on_cover']} "
                    f"image(s) before the first section heading, none the official logo.")
            elif h["logo"] in LOGO_FILES and h["logo"] != CURRENT_LOGO:
                self.warnings.append(
                    f"Superseded logo: the HTML cover carries {h['logo']}; the current logo "
                    f"is {CURRENT_LOGO}.")
        else:
            observed["html"] = "(no HTML given)"
        ctx.shared["logo_box"] = best["box"] if pdf_found else None
        expected = ("the OASIS logo at the head of page 1 of the PDF, in its own colours, and "
                    "on the HTML cover, matching " + ", ".join(refs)
                    + " from docs.oasis-open.org/templates/")
        if problems:
            return False, observed, expected, " ".join(problems)
        return True, observed, expected, (
            f"Page 1 of the PDF shows the OASIS logo ({best['kind']}, matches {best['logo']} "
            f"at {best['score']:.2f})"
            + ("; the HTML cover carries it." if ctx.html is not None else "."))


def _squeeze(text: str) -> str:
    """Text with every space and line break removed and typographic quotes
    made plain, so a passage reads the same however a renderer wrapped it."""
    text = unicodedata.normalize("NFKC", text).translate(_PLAIN_QUOTES)
    return re.sub(r"[\s­​]+", "", text)


def load_quotations(ref: str | None, pdf_name: str = "") -> list[dict]:
    """The declared quotations of error text: a JSON file that is a list, or
    an object (the audit record) with the list under "quoted_error_text".
    Each entry is {passage, count, reason}: the exact passage that quotes the
    error text, how many error texts it holds, and why it is quoted. An entry
    may add "file", the name of the one PDF it is about (a package of several
    parts); an entry for another PDF is left out."""
    if not ref:
        return []
    data = json.loads(Path(ref).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("quoted_error_text")
    if not isinstance(data, list) or not data:
        raise ValueError(f"{ref} declares no quoted_error_text")
    out = []
    for n, q in enumerate(data):
        if not (isinstance(q, dict) and isinstance(q.get("passage"), str)
                and q["passage"].strip() and isinstance(q.get("count"), int)
                and not isinstance(q.get("count"), bool) and q["count"] > 0
                and isinstance(q.get("reason"), str) and q["reason"].strip()):
            raise ValueError(f"{ref}: quoted_error_text[{n}] must be "
                             "{passage, count (1 or more), reason}")
        if "file" in q and not (isinstance(q["file"], str) and q["file"].lower().endswith(".pdf")):
            raise ValueError(f"{ref}: quoted_error_text[{n}].file must name a PDF")
        if q.get("file") and pdf_name and q["file"] != pdf_name:
            continue
        out.append({"passage": q["passage"], "count": q["count"], "reason": q["reason"].strip(),
                    **({"file": q["file"]} if q.get("file") else {})})
    return out


class BrokenReferences(Check):
    """No failed cross-reference printed as error text. A document that
    QUOTES such text on purpose (an Errata showing the published wording it
    corrects) declares each quoting passage, with its count and the reason.
    The declaration is checked against the text: the passage must be there
    exactly once, hold exactly the count declared, and every error text in the
    document must sit inside a declared passage. Anything else fails."""

    id = "broken-references"

    @staticmethod
    def _error_spans(squeezed: str) -> list[tuple[int, int]]:
        spans = []
        for rx in BROKEN_REFERENCE_SQUEEZED_RES:
            spans += [m.span() for m in rx.finditer(squeezed)]
        return sorted(spans)

    def _undeclared(self, label: str, text: str, quotations: list[dict],
                    problems: list[str]) -> int:
        """Error texts in `text` outside every declared passage; declaration
        faults are added to `problems`. Returns the number of error texts."""
        squeezed = _squeeze(text)
        errors = self._error_spans(squeezed)
        covered: list[tuple[int, int]] = []
        for n, q in enumerate(quotations):
            passage = _squeeze(q["passage"])
            inside = len(self._error_spans(passage))
            if inside != q["count"]:
                problems.append(f"declared quotation {n + 1} says it holds {q['count']} error "
                                f"text(s) and its passage holds {inside}")
                continue
            found = [m.start() for m in re.finditer(re.escape(passage), squeezed)]
            if len(found) != 1:
                problems.append(f"declared quotation {n + 1} is in the {label} {len(found)} "
                                f"time(s), not once")
                continue
            covered.append((found[0], found[0] + len(passage)))
        outside = [e for e in errors
                   if not any(a <= e[0] and e[1] <= b for a, b in covered)]
        if outside and quotations:
            problems.append(f"{len(outside)} error text(s) in the {label} are outside every "
                            f"declared quotation")
        return len(errors)

    def measure(self, ctx):
        quotations = ctx.quotations
        hits, pdf_pages, whole_pages = [], [], []
        for i in range(ctx.pdf.page_count):
            page = ctx.pdf.doc[i]
            text = re.sub(r"\s+", " ", page.get_text())
            for rx in BROKEN_REFERENCE_RES:
                for m in rx.finditer(text):
                    hits.append({"where": f"PDF page {i + 1}", "text": m.group(0)})
            r = page.rect      # the body, without the footer, so a passage can cross pages
            pdf_pages.append(page.get_text(
                clip=fitz.Rect(r.x0, r.y0, r.x1, r.y1 - r.height * FOOTER_BAND)))
            whole_pages.append(page.get_text())
        html_text = None
        if ctx.html is not None:
            html_text = re.sub(r"<(script|style)\b.*?</\1>", " ",
                               ctx.html.data.decode("utf-8", "replace"), flags=re.S | re.I)
            html_text = unescape(re.sub(r"<[^>]+>", " ", html_text))
            flat = re.sub(r"\s+", " ", html_text)
            for rx in BROKEN_REFERENCE_RES:
                for m in rx.finditer(flat):
                    hits.append({"where": "HTML", "text": m.group(0)})
        observed = {"pages_read": ctx.pdf.page_count, "html_read": ctx.html is not None,
                    "broken_references": len(hits), "hits": hits[:50],
                    "declared_quotations": [
                        {"count": q["count"], "reason": q["reason"],
                         "passage_sha256": hashlib.sha256(q["passage"].encode()).hexdigest()}
                        for q in quotations]}
        expected = ("no failed cross-reference text in the PDF or the HTML, except inside a "
                    "declared quotation")
        places = sorted({h["where"] for h in hits}, key=lambda s: (len(s), s))
        if not quotations:
            if hits:
                return False, observed, expected, (
                    f"{len(hits)} failed cross-reference(s) printed as error text, for example "
                    f"\"{hits[0]['text']}\" ({', '.join(places[:8])}). If the document quotes "
                    f"this text on purpose, declare each quoting passage (--quoted).")
            return True, observed, expected, (
                f"No failed cross-reference text in {ctx.pdf.page_count} PDF page(s)"
                + (" or the HTML." if ctx.html is not None else "."))
        problems: list[str] = []
        declared = sum(q["count"] for q in quotations)
        counts = {"PDF": self._undeclared("PDF", "\n".join(pdf_pages), quotations, problems)}
        # A declared passage is looked for in the body of the pages, so that it
        # can run from one page to the next. Error text anywhere else on a
        # page (the footer band: a Word STYLEREF field in a footer prints
        # exactly this) is in no declared passage, and is counted here.
        everywhere = sum(len(self._error_spans(_squeeze(t))) for t in whole_pages)
        elsewhere = everywhere - counts["PDF"]
        if elsewhere > 0:
            problems.append(f"{elsewhere} error text(s) in the PDF are outside the body of the "
                            f"page (in a footer), and so outside every declared quotation")
            counts["PDF"] = everywhere
        if html_text is not None:
            counts["HTML"] = self._undeclared("HTML", html_text, quotations, problems)
        observed["error_texts"] = counts
        for label, n in counts.items():
            if n != declared and not problems:
                problems.append(f"the {label} holds {n} error text(s) and {declared} are declared")
        if problems:
            return False, observed, expected, (
                "The declared quotations do not account for the error text in the document: "
                + "; ".join(dict.fromkeys(problems)) + ".")
        return True, observed, expected, (
            f"{declared} error text(s) in the PDF"
            + (" and in the HTML" if html_text is not None else "")
            + f", every one inside {len(quotations)} declared quotation(s): "
            + "; ".join(f"{q['count']} quoted because {q['reason']}" for q in quotations) + ".")


class PageSize(Check):
    id = "page-size"

    def measure(self, ctx):
        classes: dict[str, list[int]] = {}
        for i in range(ctx.pdf.page_count):
            classes.setdefault(ctx.pdf.size_class(i), []).append(i + 1)
        observed = {"sizes": {k: len(v) for k, v in classes.items()}}
        expected = "every page A4 or US Letter, one size throughout"
        odd = [k for k in classes if k not in PAGE_SIZES]
        if odd:
            return False, observed, expected, (
                f"{sum(len(classes[k]) for k in odd)} page(s) are neither A4 nor US Letter: "
                f"{', '.join(f'{k} (first on page {classes[k][0]})' for k in odd)}.")
        if len(classes) > 1:
            return False, observed, expected, (
                "The PDF mixes page sizes: "
                + ", ".join(f"{len(v)} {k} (first on page {v[0]})" for k, v in classes.items()) + ".")
        size = next(iter(classes))
        if ctx.exemplar is not None:
            ex = ctx.exemplar.size_class(0)
            observed["exemplar"] = ex
            if not ctx.comparable:
                observed["exemplar_not_compared"] = ctx.toolchain_note
                return True, observed, expected, (
                    f"All {ctx.pdf.page_count} page(s) are {size}. Not compared with the "
                    f"exemplar's size ({ex}): {ctx.toolchain_note}.")
            expected += f", and the exemplar's size ({ex})"
            if ex in PAGE_SIZES and ex != size:
                return False, observed, expected, f"The PDF is {size}; the exemplar is {ex}."
        return True, observed, expected, f"All {ctx.pdf.page_count} page(s) are {size}."


class Footer(Check):
    id = "footer"

    def measure(self, ctx):
        pdf = ctx.pdf
        no_text, no_copyright, no_number = [], [], []
        for i in range(pdf.page_count):
            page = pdf.doc[i]
            r = page.rect
            band = fitz.Rect(r.x0, r.y1 - r.height * FOOTER_BAND, r.x1, r.y1)
            text = re.sub(r"\s+", " ", page.get_text(clip=band)).strip()
            if not text:
                no_text.append(i + 1)
                continue
            numbers = {int(n) for n in re.findall(r"(?<![\d.])\d{1,4}(?![\d.])", text)}
            if not COPYRIGHT_RE.search(text) and not re.search(r"Page\s+\d", text, re.I):
                no_text.append(i + 1)       # body text reaching the band is not a footer
                continue
            if not COPYRIGHT_RE.search(text):
                no_copyright.append(i + 1)
            # "Page 3 of 51" as written; and, because some renderers space the
            # digits apart ("Page 7 0 of 214", SARIF v2.2 csd01), the same with
            # the spaces inside the numbers taken out. The plain reading comes
            # first: on a contents page the band also holds an entry's own
            # number ("Page 3 of 51 3.22 Key Format Type", KMIP UG v3.0).
            plain = re.search(r"Page\s+(\d+)\s+of\s+(\d+)", text, re.I)
            spaced = re.search(r"Page\s+(\d(?:\s?\d)*)\s+of\s+(\d(?:\s?\d)*)", text, re.I)
            if plain or spaced:
                readings = [tuple(int(re.sub(r"\s", "", g)) for g in m.groups())
                            for m in (plain, spaced) if m]
                if (i + 1, pdf.page_count) not in readings:
                    no_number.append(i + 1)
            elif (i + 1) not in numbers:
                no_number.append(i + 1)
        observed = {"pages": pdf.page_count, "pages_with_no_footer_text": no_text,
                    "pages_without_copyright_line": no_copyright,
                    "pages_without_their_page_number": no_number}
        expected = ("on every page, in the bottom of the page: the OASIS copyright line and the "
                    "page's own number (\"Page x of y\" with y the page count)")
        problems = []
        for pages, what in ((no_text, "have no footer at all"),
                            (no_copyright, "have a footer without the OASIS copyright line"),
                            (no_number, "have a footer without their own page number")):
            if pages:
                shown = ", ".join(str(p) for p in pages[:12]) + (" ..." if len(pages) > 12 else "")
                problems.append(f"{len(pages)} of {pdf.page_count} page(s) {what} (page {shown}).")
        if problems:
            return False, observed, expected, " ".join(problems)
        return True, observed, expected, (
            f"All {pdf.page_count} page(s) carry the copyright line and their page number.")


def declared_families(html: Source) -> set[str]:
    """The font families the HTML's own styles name: its style blocks and
    attributes, the stylesheets it links beside itself, and a shared OASIS
    stylesheet it links on docs.oasis-open.org (AMQP's csd01 documents do)."""
    text = unescape(html.data.decode("utf-8", "replace"))
    for href in re.findall(r"<link\b[^>]*\bhref\s*=\s*[\"']([^\"']+\.css)[\"']", text, re.I):
        shared = href.lower().startswith("https://docs.oasis-open.org/")
        if re.match(r"^[a-z]+:|^//", href, re.I) and not shared:
            continue    # the stylesheets published with the document, and OASIS's shared ones
        try:
            if html.is_url or shared:
                sheet = Source(urllib.parse.urljoin(html.ref, href)).data
            else:
                sheet = (Path(html.ref).parent / urllib.parse.unquote(href)).read_bytes()
            text += "\n" + sheet.decode("utf-8", "replace")
        except Exception:  # noqa: BLE001, S112 - a stylesheet that is not there names no font
            continue
    out = set()
    for decl in re.findall(r"font-family\s*:\s*([^;}{<]+)", text, re.I):
        for name in decl.split(","):
            name = name.strip().strip("\"'").strip()
            if name:
                out.add(family(name))
    return out


class Fonts(Check):
    id = "fonts"

    def measure(self, ctx):
        fonts = ctx.pdf.fonts()
        weights = ctx.pdf.family_weights()
        families = sorted({f["family"] for f in fonts})
        not_embedded = sorted(f["name"] for f in fonts if not f["embedded"])
        stand_ins = sorted({f["family"] for f in fonts
                            if any(f["family"].startswith(s) for s in STAND_IN_FAMILIES)})
        # A family the document's own stylesheet names is the document's font,
        # not a stand-in: the OASIS Markdown styles ask for LiberationSans.
        declared = declared_families(ctx.html) if ctx.html is not None else set()
        own = [s for s in stand_ins if s in declared]
        stand_ins = [s for s in stand_ins if s not in declared]
        text_weights = {k: v for k, v in weights.items()
                        if not any(k.startswith(s) for s in SYMBOL_FAMILIES)}
        body = max(text_weights, key=text_weights.get) if text_weights else ""
        title = ctx.pdf.cover().get("title", {}).get("family", "")
        observed = {"embedded_fonts": [f["name"] for f in fonts], "families": families,
                    "body_family": body, "title_family": title, "not_embedded": not_embedded,
                    "stand_in_families": stand_ins, "named_by_the_documents_stylesheet": own}
        expected = "every font embedded; no stand-in font the document's stylesheet does not name"
        problems = []
        if ctx.exemplar is not None:
            ex_loose = {f["family"] for f in ctx.exemplar.fonts() if not f["embedded"]}
            not_embedded = [n for n in not_embedded if family(n) not in ex_loose]
            observed["not_embedded_and_embedded_in_exemplar"] = not_embedded
        if not_embedded:
            problems.append("Fonts used but not embedded, so each reader's machine picks its own: "
                            + ", ".join(not_embedded) + ".")
        if ctx.exemplar is None:
            if stand_ins:
                problems.append(
                    "The PDF embeds stand-in fonts (" + ", ".join(stand_ins) + "): it was made on "
                    "a machine without the document's own fonts. No exemplar was given to show "
                    "that the published standard was made the same way.")
            if problems:
                return False, observed, expected, " ".join(problems)
            return None, observed, expected, ""      # handled by run(): needs the exemplar
        ex_fonts = ctx.exemplar.fonts()
        if not ctx.comparable:
            new_stand_ins = [s for s in stand_ins if s not in {f["family"] for f in ex_fonts}]
            if new_stand_ins:
                problems.append("The PDF embeds stand-in fonts neither its stylesheet nor the "
                                "exemplar has: " + ", ".join(new_stand_ins) + ".")
            observed["exemplar_not_compared"] = ctx.toolchain_note
            if problems:
                return False, observed, expected, " ".join(problems)
            return NOT_COMPARABLE, observed, expected, (
                f"NOT COMPARABLE: every font is embedded and none is a stand-in, but the body "
                f"({body}) and title ({title}) families were not compared with the exemplar's: "
                f"{ctx.toolchain_note}.")
        ex_weights = {k: v for k, v in ctx.exemplar.family_weights().items()
                      if not any(k.startswith(s) for s in SYMBOL_FAMILIES)}
        ex_families = {f["family"] for f in ex_fonts}
        ex_body = max(ex_weights, key=ex_weights.get) if ex_weights else ""
        ex_title = ctx.exemplar.cover().get("title", {}).get("family", "")
        observed["exemplar"] = {"families": sorted(ex_families), "body_family": ex_body,
                                "title_family": ex_title}
        expected = ("every font embedded; body and title in the exemplar's families "
                    f"({ex_body}; {ex_title}); no stand-in font the exemplar does not embed")
        if body != ex_body:
            problems.append(f"The body text is set in {body}; the exemplar's is {ex_body}.")
        if title != ex_title:
            problems.append(f"The title is set in {title}; the exemplar's is {ex_title}.")
        new_stand_ins = [s for s in stand_ins if s not in ex_families]
        if new_stand_ins:
            problems.append("The PDF embeds stand-in fonts the exemplar does not: "
                            + ", ".join(new_stand_ins) + ".")
        if problems:
            return False, observed, expected, " ".join(problems)
        note = ""
        if stand_ins:
            note = (" Both embed " + ", ".join(stand_ins) + ", a stand-in for the font the "
                    "source asks for: the published standard was made the same way.")
        return True, observed, expected, (
            f"Body ({body}) and title ({title}) families match the exemplar, and every font is "
            f"embedded." + note)

    def run(self, ctx):
        out = super().run(ctx)
        if out["result"] == FAIL and out["message"] == "":
            out["result"] = NOT_EVALUATED
            out["message"] = ("NOT EVALUATED: every font is embedded and none is a stand-in, but "
                              "no exemplar was given to compare the families with.")
        return out


class CoverLayout(Check):
    id = "cover-layout"
    needs_exemplar = True

    def measure(self, ctx):
        mine, theirs = ctx.pdf.cover(), ctx.exemplar.cover()
        refs = ctx.logos

        def logo_box(pdf):
            best = best_logo(pdf, refs)["best"]
            return best["box"] if is_logo(best["score"], best["distance"]) else None

        mine["logo_box"], theirs["logo_box"] = logo_box(ctx.pdf), logo_box(ctx.exemplar)
        observed = {"target": mine, "exemplar": theirs}
        expected = ("page 1 laid out as the exemplar's: logo in the same place, title in the same "
                    "size and colour, cover labels in the same colour, the same left margin")
        problems = []
        width = theirs["page_width"]
        if theirs["logo_box"] and not mine["logo_box"]:
            problems.append("The exemplar's cover has the OASIS logo above the title; this cover "
                            "has none.")
        elif theirs["logo_box"] and mine["logo_box"]:
            dw = abs((mine["logo_box"][2] - mine["logo_box"][0])
                     - (theirs["logo_box"][2] - theirs["logo_box"][0]))
            if dw > width * 0.15:
                problems.append(
                    f"The logo is {mine['logo_box'][2] - mine['logo_box'][0]:.0f} pt wide; the "
                    f"exemplar's is {theirs['logo_box'][2] - theirs['logo_box'][0]:.0f} pt.")

            def place(cover):
                b = cover["logo_box"]
                return (b[0] / cover["page_width"], (b[1] + b[3]) / 2 / cover["page_height"])
            (mx, my), (tx, ty) = place(mine), place(theirs)
            if abs(my - ty) > LOGO_PLACE_TOLERANCE or abs(mx - tx) > LOGO_PLACE_TOLERANCE:
                problems.append(
                    f"The logo is not where the exemplar's is: its left edge is {mx:.0%} of the "
                    f"way across page 1 and its centre {my:.0%} of the way down; the exemplar's "
                    f"are {tx:.0%} and {ty:.0%}.")
        if not ctx.comparable:
            observed["exemplar_not_compared"] = ctx.toolchain_note
            self._pair(ctx, observed)
            if problems:
                return False, observed, expected, " ".join(problems)
            return NOT_COMPARABLE, observed, expected, (
                "NOT COMPARABLE: the cover carries the logo, but its title, cover labels and "
                f"margin were not compared with the exemplar's: {ctx.toolchain_note}.")
        t, e = mine.get("title"), theirs.get("title")
        if t and e:
            if abs(t["size"] - e["size"]) > 1.0:
                problems.append(f"The title is {t['size']} pt; the exemplar's is {e['size']} pt.")
            if t["colour"] != e["colour"]:
                problems.append(f"The title is coloured {t['colour']}; the exemplar's is "
                                f"{e['colour']}.")
        elif e and not t:
            problems.append("Page 1 has no text; the exemplar's has a title.")
        if mine.get("label_colours") and theirs.get("label_colours") \
                and mine["label_colours"] != theirs["label_colours"]:
            problems.append(
                f"The cover labels ({', '.join(mine['labels'][:3])}) are coloured "
                f"{', '.join(mine['label_colours'])}; the exemplar's are "
                f"{', '.join(theirs['label_colours'])}.")
        if mine.get("left_margin") is not None and theirs.get("left_margin") is not None:
            if abs(mine["left_margin"] - theirs["left_margin"]) > width * 0.03:
                problems.append(f"The left margin is {mine['left_margin']:.0f} pt; the exemplar's "
                                f"is {theirs['left_margin']:.0f} pt.")
        self._pair(ctx, observed)
        if problems:
            return False, observed, expected, " ".join(problems)
        return True, observed, expected, "Page 1 is laid out as the exemplar's page 1."

    @staticmethod
    def _pair(ctx, observed) -> None:
        """Page 1 beside the exemplar's page 1, for a person to look at."""
        if not ctx.pair_png:
            return
        a, b = ctx.pdf.render_rgb(0), ctx.exemplar.render_rgb(0)
        pair = Image.new("RGB", (a.width + b.width + 30, max(a.height, b.height) + 20), "white")
        pair.paste(a, (10, 10))
        pair.paste(b, (a.width + 20, 10))
        pair.save(ctx.pair_png)
        observed["pair_png"] = str(ctx.pair_png)


CHECKS: tuple[type[Check], ...] = (CoverLogo, BrokenReferences, PageSize, Footer, Fonts, CoverLayout)


class Context:
    def __init__(self, pdf: Pdf, html: Source | None, exemplar: Pdf | None,
                 pair_png: str | None = None, extra_logos: tuple[str, ...] = (),
                 quotations: list[dict] | None = None) -> None:
        self.pdf, self.html, self.exemplar, self.pair_png = pdf, html, exemplar, pair_png
        self.quotations = quotations or []
        self.toolchain = {"target": pdf.toolchain(),
                          "exemplar": exemplar.toolchain() if exemplar else None}
        self.comparable = exemplar is not None and (
            self.toolchain["target"] == self.toolchain["exemplar"] != "unknown")
        self.toolchain["same"] = self.comparable if exemplar else None
        self.toolchain_note = (
            f"the exemplar was made with {self.toolchain['exemplar']} and this PDF with "
            f"{self.toolchain['target']}")
        self.logos = reference_logos(extra_logos)
        self.shared: dict = {}


def run_checks(pdf_ref: str, html_ref: str | None = None, exemplar_ref: str | None = None,
               pair_png: str | None = None, only: tuple[str, ...] | None = None,
               extra_logos: tuple[str, ...] = (), quoted: str | None = None,
               quotations: list[dict] | None = None) -> dict:
    """Run the rendering checks and return the report. `quoted` names the
    file that declares the document's quotations of error text; `quotations`
    gives them directly (an audit re-running a report passes the record's).
    The report records the arguments it was run with, so the run can be
    repeated on the same bytes and its results compared."""
    if DEPENDENCIES_MISSING:
        raise RuntimeError(f"PyMuPDF and Pillow are required: {DEPENDENCIES_MISSING}")
    pdf = Pdf(Source(pdf_ref))
    html = Source(html_ref) if html_ref else None
    exemplar = Pdf(Source(exemplar_ref)) if exemplar_ref else None
    if quotations is None:
        quotations = load_quotations(
            quoted, urllib.parse.urlsplit(pdf_ref).path.rsplit("/", 1)[-1]
            if re.match(r"^https?://", pdf_ref) else Path(pdf_ref).name)
    ctx = Context(pdf, html, exemplar, pair_png, tuple(extra_logos), quotations)
    if not ctx.logos:
        raise RuntimeError(f"no official logo files under {ASSETS}")
    results = [c().run(ctx) for c in CHECKS if only is None or c.id in only]
    failed = [r["id"] for r in results if r["result"] == FAIL]
    warnings = [w for r in results for w in r.get("warnings") or []]
    missing = [r["id"] for r in results if r["result"] == NOT_EVALUATED]
    apart = [r["id"] for r in results if r["result"] == NOT_COMPARABLE]
    verdict = FAIL if failed else NOT_EVALUATED if missing else NOT_COMPARABLE if apart else PASS
    return {
        "tool": "render_checks.py (OASIS-Docs/publication-assurance)", "version": VERSION,
        "logos": sorted(ctx.logos),
        "logo_files": [{"name": n, "kind": r["kind"], "sha256": r["sha256"], "path": r["path"]}
                       for n, r in ctx.logos.items()],
        "arguments": {"pdf": pdf_ref, "html": html_ref, "exemplar": exemplar_ref,
                      "logos": [{"path": r["path"], "sha256": r["sha256"]}
                                for r in ctx.logos.values() if r["kind"] == "extra"]},
        "declared_quotations": quotations,
        "toolchain": ctx.toolchain,
        "rendered": {"target_pdf": {**pdf.source.describe(), "pages": pdf.page_count,
                                    "stage_on_cover": pdf.stage_on_cover()},
                     "target_html": html.describe() if html else None,
                     "exemplar_pdf": ({**exemplar.source.describe(), "pages": exemplar.page_count,
                                       "stage_on_cover": exemplar.stage_on_cover()}
                                      if exemplar else None),
                     "what": "page 1 of the target PDF rendered at 150 dpi and compared with the "
                             "official logo files" + (" and with page 1 of the exemplar"
                                                      if exemplar else "")
                             + "; every page's size, fonts, footer text and body text read"},
        "checks": results, "failed": failed, "warnings": warnings, "not_evaluated": missing,
        "not_comparable": apart, "verdict": verdict}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf", help="the PDF to check: a file or an https URL")
    ap.add_argument("--html", help="the HTML published beside it: a file or an https URL")
    ap.add_argument("--exemplar", help="the previous OASIS Standard's PDF of the same work: a "
                                       "file or an https URL")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--out", help="also write the JSON report here")
    ap.add_argument("--pair-png", help="write page 1 beside the exemplar's page 1 here")
    ap.add_argument("--logo", action="append", default=[],
                    help="an Open Project's own logo file, accepted on the cover beside the "
                         "OASIS logo files (repeatable)")
    ap.add_argument("--quoted",
                    help="a JSON file declaring each passage that quotes failed-reference "
                         "error text on purpose: a list of {passage, count, reason}, or the "
                         "audit record holding it as quoted_error_text")
    args = ap.parse_args(argv)
    try:
        report = run_checks(args.pdf, args.html, args.exemplar, args.pair_png,
                            extra_logos=tuple(args.logo), quoted=args.quoted)
    except Exception as e:  # noqa: BLE001
        print(f"render checks could not run: {e}", file=sys.stderr)
        return 5
    text = json.dumps(report, indent=1, ensure_ascii=False)
    if args.out:
        fd, tmp = tempfile.mkstemp(dir=str(Path(args.out).resolve().parent))
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        os.replace(tmp, args.out)
    if args.json:
        print(text)
    else:
        for r in report["checks"]:
            print(f"{r['result']:<14} {r['id']:<18} {r['message']}")
            for w in r.get("warnings") or []:
                print(f"{'WARNING':<14} {r['id']:<18} {w}")
        print(f"verdict: {report['verdict']}")
    return {PASS: 0, FAIL: 1, NOT_EVALUATED: 2, NOT_COMPARABLE: 3}[report["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
