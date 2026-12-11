# Copyright 2026 OASIS Open
# SPDX-License-Identifier: Apache-2.0
# Authored by Michael Coletta, Technical Advisor to OASIS Open.
"""The rendering checks see what the text checks cannot.

OpenDocument v1.4 Errata 01 was published as OASIS Approved Errata on
11 December 2026 with no OASIS logo on the PDF cover, black cover labels and
a narrow left margin, and the audit said PASS. Its page 8 also prints "Error:
Reference source not found" seventeen times. That is not a fault: correction
2.7 quotes section 17.26 of Part 3 as the OASIS Standard published it, failed
references included. Undeclared, that text fails; declared, passage by
passage with its count and reason, it passes, and one error text more than
declared fails again. The published files are kept here as fixtures,
as downloaded from docs.oasis-open.org that day, beside the cover of the work's
OASIS Standard (OpenDocument v1.4 Part 1, 6 October 2025), which is the
exemplar.

The published Errata has a sound footer, one page size and the exemplar's own
fonts, so those three checks pass on it. Their failing cases are the exemplar
with one fault put in, so each check is shown to pass on the exemplar and fail
on the fault.
"""

from __future__ import annotations

import importlib.util
import hashlib
import json
import sys
import os
from pathlib import Path

import pytest

# CI sets REQUIRE_RENDER_CHECKS=1: there a missing PyMuPDF or Pillow is a
# failure, not a skip, so these tests cannot go quiet where the release is made.
if os.environ.get("REQUIRE_RENDER_CHECKS") == "1":
    import fitz
    import PIL  # noqa: F401
else:
    fitz = pytest.importorskip("fitz")
    pytest.importorskip("PIL")

REPO_ROOT = Path(__file__).resolve().parent.parent
FIX = Path(__file__).resolve().parent / "fixtures" / "render_checks"
ERRATA_PDF = FIX / "OpenDocument-v1.4-errata01-os-as-published-2026-12-11.pdf"
ERRATA_HTML = FIX / "OpenDocument-v1.4-errata01-os-as-published-2026-12-11.html"
OS_PDF = FIX / "OpenDocument-v1.4-os-part1-introduction.pdf"
OS_HTML = FIX / "OpenDocument-v1.4-os-part1-introduction.html"


def _load():
    spec = importlib.util.spec_from_file_location(
        "render_checks", REPO_ROOT / "render" / "render_checks.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["render_checks"] = module
    spec.loader.exec_module(module)
    return module


rc = _load()


QUOTED = FIX / "OpenDocument-v1.4-errata01-quoted-error-text.json"


def results(pdf, html=None, exemplar=None, quoted=None):
    report = rc.run_checks(str(pdf), str(html) if html else None,
                           str(exemplar) if exemplar else None,
                           quoted=str(quoted) if quoted else None)
    return report, {c["id"]: c for c in report["checks"]}


# The exemplar was made with LibreOffice; a made-up PDF says the same, so the
# comparisons with the exemplar apply to it.
SAME_TOOL = {"producer": "LibreOffice 7.1", "creator": "Writer"}


def with_fault(tmp_path, name, edit):
    """The exemplar with one fault put in. `edit` changes the open document."""
    doc = fitz.open(str(OS_PDF))
    edit(doc)
    out = tmp_path / name
    doc.save(str(out))
    assert out.read_bytes() != OS_PDF.read_bytes(), "the fault was not applied"
    return out


# ------------------------------------------------- the published Errata ----

def test_the_fixtures_are_the_published_files():
    assert ERRATA_PDF.stat().st_size == 151718
    assert fitz.open(str(ERRATA_PDF)).page_count == 9
    assert fitz.open(str(OS_PDF)).page_count == 8


def test_the_published_errata_fails_and_the_report_names_what_was_rendered():
    report, by = results(ERRATA_PDF, ERRATA_HTML, OS_PDF)
    assert report["verdict"] == "FAIL"
    assert report["failed"] == ["cover-logo", "broken-references", "cover-layout"]
    declared, _ = results(ERRATA_PDF, ERRATA_HTML, OS_PDF, QUOTED)
    assert declared["failed"] == ["cover-logo", "cover-layout"]
    rendered = report["rendered"]
    assert rendered["target_pdf"]["pages"] == 9 and len(rendered["target_pdf"]["sha256"]) == 64
    assert rendered["exemplar_pdf"]["source"].endswith("os-part1-introduction.pdf")
    # the stage each cover states, which is how an audit knows the exemplar is
    # an OASIS Standard
    assert rendered["exemplar_pdf"]["stage_on_cover"] == "OASIS Standard"
    assert rendered["target_pdf"]["stage_on_cover"] == "OASIS Approved Errata"
    assert "page 1" in rendered["what"]


def test_the_exemplar_passes_every_check():
    report, by = results(OS_PDF, OS_HTML, OS_PDF)
    assert {k: v["result"] for k, v in by.items()} == {
        "cover-logo": "PASS", "broken-references": "PASS", "page-size": "PASS",
        "footer": "PASS", "fonts": "PASS", "cover-layout": "PASS"}
    assert report["verdict"] == "PASS"


# ----------------------------------------------------------- cover-logo ----

def test_cover_logo_fails_on_the_published_errata_pdf():
    _, by = results(ERRATA_PDF, ERRATA_HTML, OS_PDF)
    logo = by["cover-logo"]
    assert logo["result"] == "FAIL"
    assert "Page 1 of the PDF does not show the OASIS logo" in logo["message"]
    # the HTML had the logo all along: only the PDF was missing it
    assert logo["observed"]["html"]["found"] is True
    assert "HTML" not in logo["message"]


def test_cover_logo_finds_the_vector_logo_on_the_exemplar():
    _, by = results(OS_PDF, OS_HTML)
    logo = by["cover-logo"]
    assert logo["result"] == "PASS"
    assert logo["observed"]["pdf_logo"] == "OASISLogo-v3.0.png"
    assert logo["observed"]["pdf_logo_kind"] == "artwork above the title"
    assert logo["observed"]["pdf_best_match"] >= 0.9
    # the exemplar's HTML carries the logo as an inline SVG, matched as a picture
    assert logo["observed"]["html"]["found"] is True


def test_cover_logo_finds_an_embedded_image_logo(tmp_path):
    doc = fitz.open(str(ERRATA_PDF))
    doc[0].insert_image(fitz.Rect(57, 30, 257, 71),
                        filename=str(REPO_ROOT / "assets" / "OASISLogo-v3.0.png"))
    out = tmp_path / "with-logo.pdf"
    doc.save(str(out))
    _, by = results(out)
    assert by["cover-logo"]["result"] == "PASS"
    assert by["cover-logo"]["observed"]["pdf_logo_kind"] == "embedded image"


def _logo_png(tmp_path, name, change=lambda im: im):
    """The official v3.0 logo on white, changed, as a file to put on a page."""
    from PIL import Image
    im = Image.open(REPO_ROOT / "assets" / "OASISLogo-v3.0.png").convert("RGBA")
    im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
    out = tmp_path / name
    change(im).save(out)
    return str(out)


HEAD_OF_PAGE = (57, 30, 257, 71)


def _errata_with_logo(tmp_path, name, logo, box=HEAD_OF_PAGE):
    return _errata_with(tmp_path, name,
                        lambda d: d[0].insert_image(fitz.Rect(*box), filename=logo))


def test_a_recoloured_logo_fails(tmp_path):
    """The official logo with its colour channels swapped (blue to red) has
    the logo's shape exactly, and is not the logo."""
    from PIL import Image
    same = _errata_with_logo(tmp_path, "same.pdf", _logo_png(tmp_path, "same.png"))
    _, by = results(same)
    assert by["cover-logo"]["result"] == "PASS"
    assert by["cover-logo"]["observed"]["pdf_colour_distance"] < 25

    def swap(im):
        r, g, b = im.split()
        return Image.merge("RGB", (b, r, g))
    red = _errata_with_logo(tmp_path, "red.pdf", _logo_png(tmp_path, "red.png", swap))
    _, by = results(red)
    logo = by["cover-logo"]
    assert logo["result"] == "FAIL"
    assert "the OASIS logo's shape in other colours" in logo["message"]
    assert logo["observed"]["pdf_best_match"] >= 0.95      # the shape did match
    assert logo["observed"]["pdf_colour_distance"] > rc.LOGO_MAX_COLOUR_DISTANCE
    grey = _errata_with_logo(tmp_path, "grey.pdf",
                             _logo_png(tmp_path, "grey.png", lambda im: im.convert("L")))
    _, by = results(grey)
    assert by["cover-logo"]["result"] == "FAIL"


def test_a_recoloured_logo_fails_on_the_html_cover(tmp_path):
    import base64
    from PIL import Image

    def swap(im):
        r, g, b = im.split()
        return Image.merge("RGB", (b, r, g))
    for name, change, found in (("same.png", lambda im: im, True), ("red.png", swap, False)):
        data = base64.b64encode(Path(_logo_png(tmp_path, name, change)).read_bytes()).decode()
        html = tmp_path / (name + ".html")
        html.write_text(f'<html><body><img src="data:image/png;base64,{data}"><h1>T</h1>'
                        f'<h2>1 Introduction</h2></body></html>')
        _, by = results(OS_PDF, html)
        assert by["cover-logo"]["observed"]["html"]["found"] is found
        assert (by["cover-logo"]["result"] == "PASS") is found


def test_the_logo_must_be_at_the_head_of_page_1(tmp_path):
    logo = _logo_png(tmp_path, "logo.png")
    foot = _errata_with_logo(tmp_path, "foot.pdf", logo, (57, 700, 257, 741))
    _, by = results(foot)
    assert by["cover-logo"]["result"] == "FAIL"
    assert "not at the head of page 1" in by["cover-logo"]["message"]


def test_a_superseded_logo_passes_with_a_warning(tmp_path):
    """OASISLogo-v2.0.jpg and OASISLogo.jpg were the logo once. Every one of
    the 47 live publications swept on 11 December 2026 (2024 to 2026) carries
    v3.0; OASIS Standards from before 2021 carry the older two, and an Errata
    is made to look like its standard. So: accepted, and said."""
    current = _errata_with_logo(tmp_path, "current.pdf",
                                str(REPO_ROOT / "assets" / rc.CURRENT_LOGO))
    report, by = results(current)
    assert by["cover-logo"]["result"] == "PASS" and by["cover-logo"]["warnings"] == []
    assert report["warnings"] == []
    for old in ("OASISLogo-v2.0.jpg", "OASISLogo.jpg"):
        assert old in rc.LOGO_FILES and old != rc.CURRENT_LOGO
        pdf = _errata_with_logo(tmp_path, old + ".pdf", str(REPO_ROOT / "assets" / old))
        report, by = results(pdf)
        assert by["cover-logo"]["result"] == "PASS"
        assert len(by["cover-logo"]["warnings"]) == 1
        assert by["cover-logo"]["warnings"][0].startswith(f"Superseded logo: page 1 of the PDF "
                                                          f"carries {old}")
        assert report["warnings"] == by["cover-logo"]["warnings"]


def test_cover_logo_is_not_satisfied_by_some_other_picture(tmp_path):
    from PIL import Image, ImageDraw
    other = Image.new("RGB", (300, 62), "white")
    draw = ImageDraw.Draw(other)
    for x in range(10, 290, 40):
        draw.ellipse((x, 10, x + 30, 50), fill=(20, 60, 200))
    other.save(tmp_path / "other.png")
    doc = fitz.open(str(ERRATA_PDF))
    doc[0].insert_image(fitz.Rect(57, 30, 257, 71), filename=str(tmp_path / "other.png"))
    out = tmp_path / "wrong-picture.pdf"
    doc.save(str(out))
    _, by = results(out)
    assert by["cover-logo"]["result"] == "FAIL"
    assert by["cover-logo"]["observed"]["pdf_page_1_candidates"] >= 1


def test_cover_logo_fails_when_the_html_cover_has_no_logo(tmp_path):
    html = ERRATA_HTML.read_text(encoding="utf-8")
    stripped = html.replace("https://docs.oasis-open.org/templates/OASISLogo-v3.0.png", "missing.png")
    assert stripped != html
    page = tmp_path / "no-logo.html"
    page.write_text(stripped, encoding="utf-8")
    _, by = results(OS_PDF, page)
    assert by["cover-logo"]["result"] == "FAIL"
    assert "The HTML's cover does not carry the OASIS logo" in by["cover-logo"]["message"]


def test_cover_logo_reads_a_base64_logo_with_encoded_line_breaks(tmp_path):
    # UBL 2.5's HTML carries the logo as base64 with %0A line breaks in it
    import base64
    b64 = base64.b64encode((REPO_ROOT / "assets" / "OASISLogo-v2.0.jpg").read_bytes()).decode()
    broken = "%0A" + "%0A".join(b64[i:i + 76] for i in range(0, len(b64), 76))
    page = tmp_path / "inline.html"
    page.write_text(f'<html><body><img src="data:image/jpeg;base64,{broken}"><h1>T</h1>'
                    f"<h2>1 Introduction</h2></body></html>", encoding="utf-8")
    _, by = results(OS_PDF, page)
    assert by["cover-logo"]["observed"]["html"]["found"] is True
    assert by["cover-logo"]["observed"]["html"]["logo"] == "OASISLogo-v2.0.jpg"


def test_an_open_projects_own_logo_is_accepted_only_when_named(tmp_path):
    from PIL import Image, ImageDraw
    project = Image.new("RGB", (400, 90), "white")
    draw = ImageDraw.Draw(project)
    draw.rectangle((5, 5, 120, 85), fill=(10, 90, 60))
    draw.polygon([(150, 80), (260, 10), (390, 80)], fill=(200, 60, 20))
    project.save(tmp_path / "project-logo.png")
    doc = fitz.open(str(ERRATA_PDF))
    doc[0].insert_image(fitz.Rect(57, 30, 257, 75), filename=str(tmp_path / "project-logo.png"))
    out = tmp_path / "project.pdf"
    doc.save(str(out))
    _, by = results(out)
    assert by["cover-logo"]["result"] == "FAIL"
    report = rc.run_checks(str(out), extra_logos=(str(tmp_path / "project-logo.png"),))
    logo = next(c for c in report["checks"] if c["id"] == "cover-logo")
    assert logo["result"] == "PASS"
    assert logo["observed"]["pdf_logo"] == "extra:project-logo.png"
    assert logo["observed"]["pdf_logo_match"] == "extra"
    assert "extra:project-logo.png" in report["logos"]
    extra = [f for f in report["logo_files"] if f["kind"] == "extra"]
    assert [f["sha256"] for f in extra] == [
        hashlib.sha256((tmp_path / "project-logo.png").read_bytes()).hexdigest()]
    assert report["arguments"]["logos"] == [{"path": extra[0]["path"],
                                             "sha256": extra[0]["sha256"]}]



def _other_picture(path):
    from PIL import Image, ImageDraw
    other = Image.new("RGB", (300, 62), "white")
    draw = ImageDraw.Draw(other)
    for x in range(10, 290, 40):
        draw.ellipse((x, 10, x + 30, 50), fill=(20, 60, 200))
    path.parent.mkdir(parents=True, exist_ok=True)
    other.save(path)
    return path


def test_a_logo_named_like_an_official_file_is_refused(tmp_path):
    """The review of 11 Dec 2026: some other picture saved as
    OASISLogo-v3.0.png and passed with --logo replaced the official file, and
    a cover with no OASIS logo passed, reported as matching OASISLogo-v3.0.png."""
    fake = _other_picture(tmp_path / "elsewhere" / "OASISLogo-v3.0.png")
    out = _errata_with_logo(tmp_path, "fake-logo.pdf", str(fake))
    with pytest.raises(ValueError, match="name of an official OASIS logo file"):
        rc.run_checks(str(out), extra_logos=(str(fake),))
    assert rc.main([str(out), "--logo", str(fake)]) != 0


def test_a_cover_matched_by_a_logo_given_with_logo_is_reported_as_extra(tmp_path):
    """A --logo picture can make cover-logo pass, and the report then says
    the match was to an extra file, with its SHA-256, never to an official
    one: an audit refuses that unless the record declares the Open Project logo."""
    other = _other_picture(tmp_path / "other.png")
    out = _errata_with_logo(tmp_path, "other-logo.pdf", str(other))
    report = rc.run_checks(str(out), extra_logos=(str(other),))
    logo = next(c for c in report["checks"] if c["id"] == "cover-logo")
    assert logo["observed"]["pdf_logo"] == "extra:other.png"
    assert logo["observed"]["pdf_logo_match"] == "extra"
    assert "OASISLogo-v3.0.png" not in logo["message"]
    official = {f["name"] for f in report["logo_files"] if f["kind"] == "official"}
    assert official == set(rc.LOGO_FILES)
    assert [f["sha256"] for f in report["logo_files"] if f["kind"] == "extra"] == [
        hashlib.sha256(other.read_bytes()).hexdigest()]


def test_the_official_logo_wins_over_the_same_picture_given_with_logo(tmp_path):
    copy = tmp_path / "copy-of-the-logo.png"
    copy.write_bytes((REPO_ROOT / "assets" / "OASISLogo-v3.0.png").read_bytes())
    out = _errata_with_logo(tmp_path, "real-logo.pdf",
                            str(REPO_ROOT / "assets" / "OASISLogo-v3.0.png"))
    report = rc.run_checks(str(out), extra_logos=(str(copy),))
    logo = next(c for c in report["checks"] if c["id"] == "cover-logo")
    assert logo["result"] == "PASS"
    assert logo["observed"]["pdf_logo_match"] == "official"
    assert logo["observed"]["pdf_logo"] == "OASISLogo-v3.0.png"


# ---------------------------------------------------- broken-references ----

def test_error_text_nobody_declared_fails_on_the_published_errata():
    _, by = results(ERRATA_PDF, ERRATA_HTML)
    broken = by["broken-references"]
    assert broken["result"] == "FAIL"
    places = {h["where"] for h in broken["observed"]["hits"]}
    assert {"PDF page 8", "HTML"} <= places
    assert broken["observed"]["broken_references"] == 34
    assert "--quoted" in broken["message"]


def test_the_erratas_declared_quotations_pass():
    """Correction 2.7 quotes the published wording, sixteen failed references
    in the quoted paragraph and one in the sentence describing them."""
    report, by = results(ERRATA_PDF, ERRATA_HTML, quoted=QUOTED)
    broken = by["broken-references"]
    assert broken["result"] == "PASS", broken["message"]
    assert broken["observed"]["error_texts"] == {"PDF": 17, "HTML": 17}
    assert [q["count"] for q in broken["observed"]["declared_quotations"]] == [16, 1]
    assert [q["count"] for q in report["declared_quotations"]] == [16, 1]
    assert "16 quoted because" in broken["message"]
    # the declaration excuses nothing else: the missing logo still fails
    assert by["cover-logo"]["result"] == "FAIL"


def _declaration(tmp_path, edit):
    data = json.loads(QUOTED.read_text(encoding="utf-8"))
    edit(data["quoted_error_text"])
    out = tmp_path / "quoted.json"
    out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert out.read_text(encoding="utf-8") != QUOTED.read_text(encoding="utf-8")
    return out


def test_one_error_text_more_than_declared_fails(tmp_path):
    """A real failed reference elsewhere in the same document is not covered
    by the quotation beside it."""
    doc = fitz.open(str(ERRATA_PDF))
    doc[4].insert_text((90, 300), "see section Error: Reference source not found", fontsize=10)
    pdf = tmp_path / "one-more.pdf"
    doc.save(str(pdf))
    _, by = results(pdf, quoted=QUOTED)
    broken = by["broken-references"]
    assert broken["result"] == "FAIL"
    assert "1 error text(s) in the PDF are outside every declared quotation" in broken["message"]


def test_one_more_inside_the_html_fails(tmp_path):
    html = tmp_path / "one-more.html"
    text = ERRATA_HTML.read_text(encoding="utf-8")
    html.write_text(text.replace("</body>", "<p>See Error: Reference source not found</p></body>"),
                    encoding="utf-8")
    assert html.read_text(encoding="utf-8") != text
    _, by = results(ERRATA_PDF, html, quoted=QUOTED)
    assert by["broken-references"]["result"] == "FAIL"
    assert "in the HTML are outside every declared quotation" in by["broken-references"]["message"]


def test_a_declaration_with_the_wrong_count_fails(tmp_path):
    quoted = _declaration(tmp_path, lambda q: q[0].update(count=15))
    _, by = results(ERRATA_PDF, ERRATA_HTML, quoted=quoted)
    assert by["broken-references"]["result"] == "FAIL"
    assert "says it holds 15 error text(s) and its passage holds 16" in by["broken-references"]["message"]


def test_a_declared_passage_that_is_not_in_the_document_fails(tmp_path):
    quoted = _declaration(tmp_path, lambda q: q[0].update(
        passage=q[0]["passage"].replace("draw:fill-color", "draw:fill-colour")))
    _, by = results(ERRATA_PDF, ERRATA_HTML, quoted=quoted)
    assert by["broken-references"]["result"] == "FAIL"
    assert "is in the PDF 0 time(s), not once" in by["broken-references"]["message"]


def test_declaring_only_part_of_the_error_text_fails(tmp_path):
    quoted = _declaration(tmp_path, lambda q: q.pop())
    _, by = results(ERRATA_PDF, ERRATA_HTML, quoted=quoted)
    assert by["broken-references"]["result"] == "FAIL"
    assert "outside every declared quotation" in by["broken-references"]["message"]


def test_a_declaration_on_a_document_with_no_such_passage_fails():
    """A declaration is not a switch: on a document that does not hold the
    passage, it fails the check instead of passing it."""
    _, by = results(OS_PDF, OS_HTML, quoted=QUOTED)
    assert by["broken-references"]["result"] == "FAIL"


@pytest.mark.parametrize("entry", [
    {"passage": "x Error: Reference source not found", "count": 1},
    {"passage": "x Error: Reference source not found", "count": 1, "reason": " "},
    {"passage": "", "count": 1, "reason": "quoted"},
    {"passage": "x Error: Reference source not found", "count": 0, "reason": "quoted"},
    {"passage": "x Error: Reference source not found", "count": True, "reason": "quoted"}])
def test_a_declaration_needs_its_passage_count_and_reason(tmp_path, entry):
    quoted = tmp_path / "quoted.json"
    quoted.write_text(json.dumps([entry]))
    with pytest.raises(ValueError):
        rc.run_checks(str(ERRATA_PDF), quoted=str(quoted))


def test_a_declaration_for_another_pdf_is_left_out(tmp_path):
    quoted = _declaration(tmp_path, lambda q: [e.update(file="some-other-part.pdf") for e in q])
    _, by = results(ERRATA_PDF, ERRATA_HTML, quoted=quoted)
    assert by["broken-references"]["result"] == "FAIL"
    assert by["broken-references"]["observed"]["declared_quotations"] == []


def test_broken_references_passes_on_the_exemplar():
    _, by = results(OS_PDF, OS_HTML)
    assert by["broken-references"]["result"] == "PASS"
    assert by["broken-references"]["observed"]["pages_read"] == 8


@pytest.mark.parametrize("text", [
    "Error! Reference source not found.", "Error! Bookmark not defined.",
    "Error: Reference source not found", "Error! No text of specified style in document.",
    # the review of 11 December 2026 planted these and each one passed
    "Error! No table of contents entries found.", "Error! No table of figures entries found.",
    "Error! Main Document Only.", "Error! Filename not specified.",
    "Error! Not a valid result for table.",
    "Fehler! Verweisquelle konnte nicht gefunden werden.", "Fehler! Textmarke nicht definiert.",
    "Fehler: Referenz nicht gefunden",
    "Erreur ! Source du renvoi introuvable.", "Erreur\u00a0! Signet non d\u00e9fini.",
    # what LaTeX and pandoc leave where a reference or a citation did not resolve
    "Section ?? below", "Figure ??.", "Table ??, and", "[?] for the details", "[?]."])
def test_broken_references_knows_each_error_text(tmp_path, text):
    out = with_fault(tmp_path, "broken.pdf",
                     lambda d: d[2].insert_text((90, 400), f"see section {text}", fontsize=10))
    _, by = results(out)
    assert by["broken-references"]["result"] == "FAIL"
    assert by["broken-references"]["observed"]["hits"][0]["where"] == "PDF page 3"


@pytest.mark.parametrize("text", [
    "value = first ?? second", "a ?? b : c", "What is a Section ??? Nobody knows.",
    "the pattern [?]+ matches", "items[?] and items[*]", "use [?(@.price < 10)] to filter",
    "Errors are reported in Section 4.", "Error: the reference source was not given",
    "Fehler werden in Abschnitt 4 beschrieben."])
def test_broken_references_does_not_take_ordinary_text_for_error_text(tmp_path, text):
    out = with_fault(tmp_path, "plain.pdf",
                     lambda d: d[2].insert_text((90, 400), f"see {text}", fontsize=10))
    _, by = results(out)
    assert by["broken-references"]["result"] == "PASS", by["broken-references"]["message"]


def _errata_with(tmp_path, name, edit):
    doc = fitz.open(str(ERRATA_PDF))
    edit(doc)
    out = tmp_path / name
    doc.save(str(out))
    return out


def test_error_text_in_the_footer_band_fails_with_a_declaration(tmp_path):
    """One error text at the foot of page 3 of the Errata (where a Word
    STYLEREF field in a footer prints it), outside both declared passages.
    The declared count is 17 and the page now holds 18."""
    out = _errata_with(tmp_path, "footer-error.pdf", lambda d: d[2].insert_text(
        (90, 800), "Error! Bookmark not defined.", fontsize=8))
    assert 800 > fitz.open(str(out))[2].rect.height * (1 - rc.FOOTER_BAND), "not in the footer band"
    _, undeclared = results(out, ERRATA_HTML)
    assert undeclared["broken-references"]["result"] == "FAIL"
    _, by = results(out, ERRATA_HTML, quoted=QUOTED)
    assert by["broken-references"]["result"] == "FAIL"
    assert "1 error text(s) in the PDF are outside the body of the page" in \
        by["broken-references"]["message"]
    assert by["broken-references"]["observed"]["error_texts"]["PDF"] == 18
    # the same text in the body is still caught the way it was
    body = _errata_with(tmp_path, "body-error.pdf", lambda d: d[2].insert_text(
        (90, 400), "Error! Bookmark not defined.", fontsize=8))
    _, by = results(body, ERRATA_HTML, quoted=QUOTED)
    assert by["broken-references"]["result"] == "FAIL"
    assert "outside every declared quotation" in by["broken-references"]["message"]


# ------------------------------------------- an exemplar from another tool ----

def _from_another_tool(tmp_path, edit=lambda d: None, made_by="Typst 0.15.0"):
    doc = fitz.open(str(OS_PDF))
    edit(doc)
    doc.set_metadata({"creator": made_by, "producer": ""})
    out = tmp_path / "another-tool.pdf"
    doc.save(str(out))
    return out


def test_an_exemplar_made_with_another_tool_is_not_compared_and_that_is_not_a_pass(tmp_path):
    """CSAF v2.1 is made with Typst and CSAF v2.0, its OASIS Standard, with
    wkhtmltopdf: the Standard's fonts, margins and page size say nothing about
    it. The comparisons are not made, and the verdict says so."""
    report, by = results(_from_another_tool(tmp_path), exemplar=OS_PDF)
    assert report["toolchain"] == {"target": "Typst", "exemplar": "LibreOffice", "same": False}
    assert by["fonts"]["result"] == by["cover-layout"]["result"] == "NOT_COMPARABLE"
    assert "made with LibreOffice and this PDF with Typst" in by["fonts"]["message"]
    assert by["page-size"]["result"] == "PASS"
    assert "Not compared with the exemplar's size" in by["page-size"]["message"]
    assert report["verdict"] == "NOT_COMPARABLE" and report["not_comparable"] == [
        "fonts", "cover-layout"]
    assert rc.main([str(_from_another_tool(tmp_path)), "--exemplar", str(OS_PDF)]) == 3


def test_the_same_tool_is_compared(tmp_path):
    report, _ = results(OS_PDF, exemplar=OS_PDF)
    assert report["toolchain"]["same"] is True and report["not_comparable"] == []


def test_a_missing_logo_fails_whatever_tool_made_the_exemplar(tmp_path):
    def no_logo(doc):
        page = doc[0]
        page.add_redact_annot(fitz.Rect(0, 0, page.rect.width, 130), fill=(1, 1, 1))
        page.apply_redactions(graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED)
    _, by = results(_from_another_tool(tmp_path, no_logo), exemplar=OS_PDF)
    assert by["cover-logo"]["result"] == "FAIL"
    assert by["cover-layout"]["result"] == "FAIL"
    assert "this cover has none" in by["cover-layout"]["message"]


def test_a_font_that_is_not_embedded_fails_whatever_tool_made_the_exemplar(tmp_path):
    out = _from_another_tool(tmp_path, lambda d: d[2].insert_text(
        (90, 400), "set in a font left out of the file", fontsize=10, fontname="helv"))
    _, by = results(out, exemplar=OS_PDF)
    assert by["fonts"]["result"] == "FAIL"
    assert "not embedded" in by["fonts"]["message"]


def test_a_pdf_that_does_not_say_what_made_it_is_never_the_same_tool(tmp_path):
    report, _ = results(_from_another_tool(tmp_path, made_by=""), exemplar=OS_PDF)
    assert report["toolchain"]["target"] == "unknown" and report["toolchain"]["same"] is False


def test_two_pdfs_that_do_not_say_what_made_them_are_not_the_same_tool(tmp_path):
    target = _from_another_tool(tmp_path, made_by="")
    exemplar = tmp_path / "exemplar-unknown.pdf"
    exemplar.write_bytes(target.read_bytes())
    report, by = results(target, exemplar=exemplar)
    assert report["toolchain"] == {"target": "unknown", "exemplar": "unknown", "same": False}
    assert by["fonts"]["result"] == "NOT_COMPARABLE"


def test_a_font_the_documents_own_stylesheet_names_is_not_a_stand_in(tmp_path):
    """The OASIS Markdown styles ask for LiberationSans by name (OData v4.02)."""
    _, bare = results(ERRATA_PDF)
    assert bare["fonts"]["result"] == "FAIL" and "stand-in" in bare["fonts"]["message"]
    page = tmp_path / "styled.html"
    page.write_text("<html><head><style>body { font-family: Roboto, LiberationSans, Arial; }"
                    "</style></head><body><h1>T</h1></body></html>")
    _, named = results(ERRATA_PDF, page)
    assert named["fonts"]["observed"]["stand_in_families"] == []
    assert named["fonts"]["observed"]["named_by_the_documents_stylesheet"] == ["liberationsans"]
    sheet = tmp_path / "linked.html"
    (tmp_path / "styles").mkdir()
    (tmp_path / "styles" / "spec.css").write_text("p { font-family: 'LiberationSans', sans-serif }")
    sheet.write_text('<html><head><link rel="stylesheet" href="styles/spec.css"></head>'
                     "<body><h1>T</h1></body></html>")
    _, linked = results(ERRATA_PDF, sheet)
    assert linked["fonts"]["observed"]["stand_in_families"] == []


def test_a_contents_entry_beside_the_footer_is_not_read_into_the_page_count(tmp_path):
    """KMIP Usage Guide v3.0: the band holds "Page 3 of 51 3.22 Key Format Type"."""
    def crowd(doc):
        r = doc[2].rect
        doc[2].insert_text((r.width - 150, r.height - 30), "3.22 Key Format Type", fontsize=8)
    out = with_fault(tmp_path, "contents.pdf", crowd)
    _, by = results(out)
    assert by["footer"]["result"] == "PASS", by["footer"]["message"]


# ------------------------------------------------------------ page-size ----

def test_page_size_passes_on_the_exemplar_and_the_errata():
    for pdf in (OS_PDF, ERRATA_PDF):
        _, by = results(pdf)
        assert by["page-size"]["result"] == "PASS"
        assert by["page-size"]["observed"]["sizes"] == {"A4": fitz.open(str(pdf)).page_count}


def test_page_size_fails_on_a_mixed_document(tmp_path):
    out = with_fault(tmp_path, "mixed.pdf", lambda d: d.new_page(width=612, height=792))
    _, by = results(out)
    assert by["page-size"]["result"] == "FAIL"
    assert "mixes page sizes" in by["page-size"]["message"]


def test_page_size_fails_on_a_size_that_is_neither_a4_nor_letter(tmp_path):
    def shrink(d):
        for page in d:
            page.set_mediabox(fitz.Rect(0, 0, 500, 700))
    out = with_fault(tmp_path, "odd.pdf", shrink)
    _, by = results(out)
    assert by["page-size"]["result"] == "FAIL"
    assert "neither A4 nor US Letter" in by["page-size"]["message"]


def test_page_size_fails_when_it_differs_from_the_exemplar(tmp_path):
    letter = tmp_path / "letter.pdf"
    doc = fitz.open()
    doc.new_page(width=612, height=792)
    doc.set_metadata(SAME_TOOL)
    doc.save(str(letter))
    _, by = results(letter, exemplar=OS_PDF)
    assert by["page-size"]["result"] == "FAIL"
    assert "the exemplar is A4" in by["page-size"]["message"]


# --------------------------------------------------------------- footer ----

def test_footer_passes_on_the_exemplar_and_the_errata():
    for pdf in (OS_PDF, ERRATA_PDF):
        _, by = results(pdf)
        assert by["footer"]["result"] == "PASS", by["footer"]["message"]


def _strip_footer(page):
    r = page.rect
    page.add_redact_annot(fitz.Rect(0, r.height * 0.9, r.width, r.height))
    page.apply_redactions()


def test_footer_fails_when_one_page_has_none(tmp_path):
    out = with_fault(tmp_path, "no-footer.pdf", lambda d: _strip_footer(d[3]))
    _, by = results(out)
    assert by["footer"]["result"] == "FAIL"
    assert by["footer"]["observed"]["pages_with_no_footer_text"] == [4]


def test_body_text_reaching_the_bottom_of_a_page_is_not_a_footer(tmp_path):
    """ACAL v1.0 csd02 has no footer on any page, and on many pages the body
    runs into the bottom of the page: those are pages with no footer."""
    def body_only(doc):
        _strip_footer(doc[2])
        r = doc[2].rect
        doc[2].insert_text((90, r.height - 40), "The profile defines its extensions.", fontsize=10)
    _, by = results(with_fault(tmp_path, "body-in-band.pdf", body_only))
    assert by["footer"]["result"] == "FAIL"
    assert by["footer"]["observed"]["pages_with_no_footer_text"] == [3]
    assert by["footer"]["observed"]["pages_without_copyright_line"] == []


def test_footer_fails_when_the_page_numbers_are_wrong(tmp_path):
    # one page removed: every later footer still says its old number, "of 8"
    out = with_fault(tmp_path, "renumbered.pdf", lambda d: d.delete_page(1))
    _, by = results(out)
    assert by["footer"]["result"] == "FAIL"
    assert by["footer"]["observed"]["pages_without_their_page_number"] == [1, 2, 3, 4, 5, 6, 7]


def test_footer_fails_when_the_copyright_line_is_missing(tmp_path):
    def swap(d):
        for page in d:
            _strip_footer(page)
            page.insert_text((90, page.rect.height - 40),
                             f"Page {page.number + 1} of {d.page_count}", fontsize=8)
    out = with_fault(tmp_path, "no-copyright.pdf", swap)
    _, by = results(out)
    assert by["footer"]["result"] == "FAIL"
    assert len(by["footer"]["observed"]["pages_without_copyright_line"]) == 8
    assert by["footer"]["observed"]["pages_without_their_page_number"] == []


def test_footer_reads_page_numbers_whose_digits_are_spaced_apart(tmp_path):
    # SARIF v2.2 csd01 prints "Page 7 0 of 214": that is page 70, not a fault
    def respace(d):
        for page in d:
            _strip_footer(page)
            n, total = " ".join(str(page.number + 1)), " ".join(str(d.page_count))
            page.insert_text((90, page.rect.height - 40),
                             f"Copyright (c) OASIS Open 2026. Page {n} of {total}", fontsize=8)
    extra = lambda d: [d.new_page(width=595.45, height=841.69) for _ in range(4)]  # noqa: E731
    out = with_fault(tmp_path, "spaced.pdf", lambda d: (extra(d), respace(d)))
    _, by = results(out)
    assert fitz.open(str(out)).page_count == 12
    assert by["footer"]["result"] == "PASS", by["footer"]["message"]


# ---------------------------------------------------------------- fonts ----

def test_fonts_pass_when_they_match_the_exemplar():
    _, by = results(OS_PDF, exemplar=OS_PDF)
    assert by["fonts"]["result"] == "PASS"
    _, by = results(ERRATA_PDF, exemplar=OS_PDF)
    # the published Errata is set in the published standard's own fonts
    assert by["fonts"]["result"] == "PASS"
    assert by["fonts"]["observed"]["stand_in_families"] == ["liberationsans"]
    assert "the published standard was made the same way" in by["fonts"]["message"]


def test_a_stand_in_font_fails_without_an_exemplar_that_has_it():
    _, by = results(ERRATA_PDF)
    assert by["fonts"]["result"] == "FAIL"
    assert "stand-in fonts (liberationsans)" in by["fonts"]["message"]


def test_fonts_fail_when_the_body_family_is_not_the_exemplars(tmp_path):
    plain = tmp_path / "times.pdf"
    doc = fitz.open()
    page = doc.new_page(width=595.28, height=841.89)
    page.insert_text((90, 150), "A Specification Version 1.0", fontsize=24, fontname="tiro")
    for i in range(30):
        page.insert_text((90, 200 + i * 14), "Body text set in another family entirely.",
                         fontsize=10, fontname="tiro")
    doc.set_metadata(SAME_TOOL)
    doc.save(str(plain))
    _, by = results(plain, exemplar=OS_PDF)
    assert by["fonts"]["result"] == "FAIL"
    assert "The body text is set in" in by["fonts"]["message"]
    assert "The title is set in" in by["fonts"]["message"]


def test_fonts_fail_on_a_font_that_is_not_embedded(tmp_path):
    out = with_fault(tmp_path, "loose.pdf", lambda d: d[2].insert_text(
        (90, 400), "A paragraph in a font that is not embedded.", fontsize=10, fontname="helv"))
    _, by = results(out, exemplar=OS_PDF)
    assert by["fonts"]["result"] == "FAIL"
    assert "not embedded" in by["fonts"]["message"]


def test_fonts_are_not_evaluated_without_an_exemplar(monkeypatch):
    # with nothing to object to and nothing to compare with, the answer is
    # "not compared", never PASS
    monkeypatch.setattr(rc, "STAND_IN_FAMILIES", ())
    _, by = results(OS_PDF)
    assert by["fonts"]["result"] == "NOT_EVALUATED"
    assert "no exemplar was given" in by["fonts"]["message"]


# --------------------------------------------------------- cover-layout ----

def test_cover_layout_fails_on_the_published_errata():
    _, by = results(ERRATA_PDF, exemplar=OS_PDF)
    layout = by["cover-layout"]
    assert layout["result"] == "FAIL"
    assert "this cover has none" in layout["message"]
    assert "are coloured #000000; the exemplar's are #2248e5" in layout["message"]
    assert "The left margin is 57 pt; the exemplar's is 90 pt" in layout["message"]


EXEMPLAR_LOGO = (89.8, 76.3, 404.6, 139.2)      # where the exemplar's logo is drawn


def _exemplar_with_logo_at(tmp_path, name, box):
    """The exemplar with its logo painted out and the official logo put at
    `box`: everything else on the cover is the exemplar's own."""
    def edit(doc):
        page = doc[0]
        page.draw_rect(fitz.Rect(*EXEMPLAR_LOGO) + (-3, -3, 3, 3), color=(1, 1, 1), fill=(1, 1, 1))
        # clear the page under the logo's new place, so that the cover's own
        # text does not show through the picture and change its colours
        page.draw_rect(fitz.Rect(*box) + (-3, -3, 3, 3), color=(1, 1, 1), fill=(1, 1, 1))
        page.insert_image(fitz.Rect(*box),
                          filename=str(REPO_ROOT / "assets" / "OASISLogo-v3.0.png"))
    return with_fault(tmp_path, name, edit)


def test_cover_layout_fails_when_the_logo_moves(tmp_path):
    """The logo's place is compared with the exemplar's. The same logo, the
    same size, lower on page 1 or across it, is not the exemplar's cover."""
    x0, y0, x1, y1 = EXEMPLAR_LOGO
    same = _exemplar_with_logo_at(tmp_path, "same.pdf", EXEMPLAR_LOGO)
    _, by = results(same, exemplar=OS_PDF)
    assert by["cover-logo"]["result"] == "PASS"
    assert by["cover-layout"]["result"] == "PASS", by["cover-layout"]["message"]
    # to the foot of page 1: not at the head, and not where the exemplar's is
    foot = _exemplar_with_logo_at(tmp_path, "foot.pdf", (x0, 690, x1, 690 + y1 - y0))
    _, by = results(foot, exemplar=OS_PDF)
    assert by["cover-logo"]["result"] == "FAIL"
    assert by["cover-layout"]["result"] == "FAIL"
    assert "The logo is not where the exemplar's is" in by["cover-layout"]["message"]
    # across the page at the same height, still at the head: cover-logo is
    # satisfied, and only the comparison with the exemplar sees the move
    right = _exemplar_with_logo_at(tmp_path, "right.pdf", (x0 + 150, y0, x1 + 150, y1))
    _, by = results(right, exemplar=OS_PDF)
    assert by["cover-logo"]["result"] == "PASS"
    assert by["cover-layout"]["result"] == "FAIL"
    assert "The logo is not where the exemplar's is" in by["cover-layout"]["message"]


def test_cover_layout_passes_on_the_exemplar_and_writes_the_pair(tmp_path):
    pair = tmp_path / "pair.png"
    report = rc.run_checks(str(OS_PDF), None, str(OS_PDF), pair_png=str(pair))
    layout = next(c for c in report["checks"] if c["id"] == "cover-layout")
    assert layout["result"] == "PASS"
    from PIL import Image
    assert Image.open(pair).width > 1100          # two A4 pages side by side


def test_cover_layout_fails_on_a_title_of_another_size_or_colour(tmp_path):
    def retitle(d):
        page = d[0]
        page.add_redact_annot(fitz.Rect(80, 140, 520, 226))
        page.apply_redactions()
        page.insert_text((90, 165), "Open Document Format", fontsize=30, color=(0, 0, 0))
    out = with_fault(tmp_path, "retitled.pdf", retitle)
    _, by = results(out, exemplar=OS_PDF)
    assert by["cover-layout"]["result"] == "FAIL"
    assert "The title is 30.0 pt; the exemplar's is 24.0 pt" in by["cover-layout"]["message"]
    assert "The title is coloured #000000" in by["cover-layout"]["message"]


def test_cover_layout_is_not_evaluated_without_an_exemplar():
    report = rc.run_checks(str(OS_PDF), str(OS_HTML), None, only=("cover-logo", "cover-layout"))
    by = {c["id"]: c for c in report["checks"]}
    assert by["cover-logo"]["result"] == "PASS"
    assert by["cover-layout"]["result"] == "NOT_EVALUATED"
    assert report["verdict"] == "NOT_EVALUATED"       # a missing comparison is not a pass


# ------------------------------------------------------------- the tool ----

def test_exit_codes(tmp_path, capsys, monkeypatch):
    out = tmp_path / "report.json"
    assert rc.main([str(ERRATA_PDF), "--html", str(ERRATA_HTML), "--exemplar", str(OS_PDF),
                    "--out", str(out)]) == 1
    assert json.loads(out.read_text(encoding="utf-8"))["verdict"] == "FAIL"
    assert rc.main([str(OS_PDF), "--html", str(OS_HTML), "--exemplar", str(OS_PDF)]) == 0
    assert rc.main([str(OS_PDF)]) == 1              # a stand-in font and no exemplar to excuse it
    monkeypatch.setattr(rc.Fonts, "measure", lambda self, ctx: (True, {}, "", "ok"))
    assert rc.main([str(OS_PDF)]) == 2              # nothing failed, the layout was not compared
    assert rc.main([str(tmp_path / "missing.pdf")]) == 5
    capsys.readouterr()


def test_a_check_that_crashes_is_not_a_pass(monkeypatch):
    monkeypatch.setattr(rc.PageSize, "measure", lambda self, ctx: 1 / 0)
    report, by = results(OS_PDF, OS_HTML, OS_PDF)
    assert by["page-size"]["result"] == "NOT_EVALUATED"
    assert report["verdict"] == "NOT_EVALUATED"


def test_the_official_logo_files_are_the_ones_oasis_serves():
    import hashlib
    served = {
        "OASISLogo-v3.0.png": "0ec1ed0a59dd141b42c447c7618f5d2eb310bb800d89b04604f4849b553c1362",
        "OASISLogo-v2.0.jpg": "fe9737d0cb4f905917054c7938fc3ccf4b83f0623df9cd5d62192dbaae26b510",
        "OASISLogo.jpg": "baacff793927d97e21aeaf76980a636c8eff7477804332b390df7a136272643a"}
    for name, sha in served.items():
        assert hashlib.sha256((REPO_ROOT / "assets" / name).read_bytes()).hexdigest() == sha
