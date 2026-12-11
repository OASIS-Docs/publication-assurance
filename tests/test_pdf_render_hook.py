# Copyright 2026 OASIS Open
# SPDX-License-Identifier: Apache-2.0
# Authored by Michael Coletta, Technical Advisor to OASIS Open.
"""pub-check reports the rendering checks, and says so when they did not run.

The published OpenDocument v1.4 Errata 01 (11 December 2026) had no logo on
its PDF cover, and pub-check v1.17.2 reported 0 blockers on it. The same files
are the failing case here. The Errata also quotes "Error: Reference source not
found" on purpose (the published wording it corrects): undeclared that is a
blocker, and declared with --quoted it is not.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from conftest import oasis_pub_check

# CI sets REQUIRE_RENDER_CHECKS=1: there a missing PyMuPDF or Pillow is a
# failure, not a skip, so these tests cannot go quiet where the release is made.
if os.environ.get("REQUIRE_RENDER_CHECKS") == "1":
    import fitz
    import PIL  # noqa: F401
else:
    fitz = pytest.importorskip("fitz")
    pytest.importorskip("PIL")

FIX = Path(__file__).resolve().parent / "fixtures" / "render_checks"
ERRATA_PDF = FIX / "OpenDocument-v1.4-errata01-os-as-published-2026-12-11.pdf"
ERRATA_HTML = FIX / "OpenDocument-v1.4-errata01-os-as-published-2026-12-11.html"
OS_PDF = FIX / "OpenDocument-v1.4-os-part1-introduction.pdf"
OS_HTML = FIX / "OpenDocument-v1.4-os-part1-introduction.html"


QUOTED = FIX / "OpenDocument-v1.4-errata01-quoted-error-text.json"


def run(pdf, html, quoted=None, monkeypatch=None):
    if monkeypatch is not None:
        monkeypatch.setattr(oasis_pub_check, "QUOTED_ERROR_TEXT", str(quoted) if quoted else None)
    f = oasis_pub_check.Findings()
    oasis_pub_check.check_pdf_render(str(pdf), str(html) if html else None, f)
    return f, [(x["severity"], x["message"]) for x in f.items if x["check"] == "pdf-render"]


def test_the_published_errata_has_two_blockers():
    f, found = run(ERRATA_PDF, ERRATA_HTML)
    blockers = [m for s, m in found if s == "BLOCKER"]
    assert len(blockers) == 2
    assert blockers[0].startswith("Cover logo: Page 1 of the PDF does not show the OASIS logo")
    assert blockers[1].startswith("Failed cross-references: ")
    assert "Error: Reference source not found" in blockers[1]
    assert [m for s, m in found if s == "WARN"][0].startswith("PDF fonts: The PDF embeds stand-in")
    assert f.observed["pdf-render"]["cover_logo"] == "FAIL"
    assert f.observed["pdf-render"]["footer"] == "PASS"
    assert f.observed["pdf-render"]["pdf_pages"] == "9"


def test_the_declared_quotation_is_not_a_blocker_and_the_logo_still_is(monkeypatch):
    f, found = run(ERRATA_PDF, ERRATA_HTML, QUOTED, monkeypatch)
    blockers = [m for s, m in found if s == "BLOCKER"]
    assert len(blockers) == 1 and blockers[0].startswith("Cover logo: ")
    assert f.observed["pdf-render"]["broken_references"] == "PASS"


def test_the_oasis_standard_has_none():
    f, found = run(OS_PDF, OS_HTML)
    assert [m for s, m in found if s == "BLOCKER"] == []
    assert f.observed["pdf-render"]["cover_logo"] == "PASS"
    assert f.observed["pdf-render"]["broken_references"] == "PASS"


def test_checks_that_did_not_run_are_reported_not_passed(monkeypatch):
    monkeypatch.setattr(oasis_pub_check, "_load_render_checks",
                        lambda: (None, "PyMuPDF and Pillow are not installed"))
    f, found = run(ERRATA_PDF, ERRATA_HTML)
    assert len(found) == 1 and found[0][0] == "BLOCKER"
    assert found[0][1].startswith("NOT EVALUATED: the rendering checks did not run")
    assert "pdf-render" not in f.observed


def test_an_unreadable_pdf_is_reported(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    _, found = run(bad, None)
    assert found and found[0][1].startswith("NOT EVALUATED: the rendering checks could not read")


# ------------------------------- a check that did not run is never a pass ----
# The adversarial review of 11 December 2026 found the Validation Report
# reading PASS for the cover logo, the cross-references, the page size, the
# footer and the fonts on the published Errata (which has no logo) whenever
# PyMuPDF was missing, and PASS for the logo when the logo check crashed.

import sys  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pub-check"))
import validation_report  # noqa: E402

RENDER_ROWS = {
    "logo": "Page 1 of the PDF, and the HTML cover, show the OASIS logo",
    "references": "No failed cross-reference is printed as error text",
    "size": "Every PDF page is A4 or US Letter, one size throughout",
    "footer": "Every PDF page carries the OASIS footer",
    "fonts": "Every font is embedded and none is a stand-in",
    "run": "The rendering checks run on the PDF",
    "open": "The rendering checks can open the PDF",
    "complete": "Each rendering check completes",
}


def report_rows(f):
    """The Validation Report's rows for pdf-render, built from pub-check's
    own findings as the --json report carries them."""
    data = {"findings": f.items, "observed": {**f.observed,
                                              "filenames": {"formats_present": "html, pdf"}},
            "conditions": oasis_pub_check.conditions_inventory()}
    rows = {r["condition"]: r for r in validation_report.condition_rows(data)
            if r["check"] == "pdf-render"}
    assert set(RENDER_ROWS.values()) == set(rows), "the pdf-render conditions changed"
    record = validation_report.build_record(data, "t", None, "2026-12-11")
    return {k: rows[v] for k, v in RENDER_ROWS.items()}, record


def test_validation_report_rows_when_the_checks_ran():
    f, _ = run(ERRATA_PDF, ERRATA_HTML)
    rows, record = report_rows(f)
    assert rows["logo"]["result"] == "BLOCKER" and rows["references"]["result"] == "BLOCKER"
    assert [rows[k]["result"] for k in ("size", "footer", "run", "open", "complete")] == ["PASS"] * 5
    assert record["publication_ready"] is False


def test_validation_report_rows_are_not_pass_when_the_checks_did_not_run(monkeypatch):
    monkeypatch.setattr(oasis_pub_check, "_load_render_checks",
                        lambda: (None, "PyMuPDF and Pillow are not installed"))
    f, found = run(ERRATA_PDF, ERRATA_HTML)
    assert [s for s, _ in found] == ["BLOCKER"] and f.blockers == 1
    rows, record = report_rows(f)
    assert rows["run"]["result"] == "BLOCKER"
    for key, row in rows.items():
        assert row["result"] != "PASS", f"{row['condition']} reads PASS and was never measured"
        if key != "run":
            assert row["result"] == "NA" and row["observed"].startswith("NOT EVALUATED")
    assert record["publication_ready"] is False
    by_class = {c["check"]: c for c in record["classes"]}
    assert by_class["pdf-render"]["result"].startswith("BLOCKER")


def test_validation_report_rows_are_not_pass_when_the_pdf_cannot_be_read(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    f, found = run(bad, None)
    assert [s for s, _ in found] == ["BLOCKER"]
    rows, record = report_rows(f)
    assert rows["open"]["result"] == "BLOCKER"
    assert all(row["result"] != "PASS" for row in rows.values())
    assert record["publication_ready"] is False


@pytest.mark.parametrize("check, key", [
    ("CoverLogo", "logo"), ("BrokenReferences", "references"), ("PageSize", "size"),
    ("Footer", "footer"), ("Fonts", "fonts")])
def test_validation_report_row_is_not_pass_when_its_one_check_crashes(monkeypatch, check, key):
    rc, why = oasis_pub_check._load_render_checks()
    assert rc is not None, why

    def crash(self, ctx):
        raise RuntimeError("planted crash")
    monkeypatch.setattr(getattr(rc, check), "measure", crash)
    monkeypatch.setattr(oasis_pub_check, "_load_render_checks", lambda: (rc, ""))
    f, found = run(OS_PDF, OS_HTML)
    blockers = [m for s, m in found if s == "BLOCKER"]
    assert len(blockers) == 1 and blockers[0].startswith("NOT EVALUATED: the ")
    assert "planted crash" in blockers[0]
    rows, record = report_rows(f)
    assert rows["complete"]["result"] == "BLOCKER"
    assert rows[key]["result"] == "NA" and rows[key]["observed"].startswith("NOT EVALUATED")
    others = [k for k in ("logo", "references", "size", "footer", "fonts") if k != key]
    assert [rows[k]["result"] for k in others] == ["PASS"] * 4
    assert record["publication_ready"] is False


def test_fonts_measured_without_an_exemplar_read_pass_and_say_what_was_not_compared():
    f, found = run(OS_PDF, OS_HTML)
    assert found == []
    assert f.observed["pdf-render"]["fonts"].startswith("PASS (embedded, no stand-in")
    rows, record = report_rows(f)
    assert rows["fonts"]["result"] == "PASS"
    assert record["publication_ready"] is True


def test_a_superseded_logo_is_a_warning_in_pub_check(tmp_path):
    doc = fitz.open(str(ERRATA_PDF))
    doc[0].insert_image(fitz.Rect(57, 30, 257, 71),
                        filename=str(FIX.parent.parent.parent / "assets" / "OASISLogo-v2.0.jpg"))
    out = tmp_path / "old-logo.pdf"
    doc.save(str(out))
    f, found = run(out, None)
    assert [m for s, m in found if s == "BLOCKER" and m.startswith("Cover logo")] == []
    assert [m for s, m in found if s == "BLOCKER"][0].startswith("Failed cross-references")
    warned = [m for s, m in found if s == "WARN" and m.startswith("Cover logo: Superseded logo: ")]
    assert len(warned) == 1 and "OASISLogo-v2.0.jpg" in warned[0]
    rows, _ = report_rows(f)
    assert rows["logo"]["result"] == "WARN"


def test_the_action_and_the_reusable_workflow_fail_when_pymupdf_does_not_install():
    """The action's install step used to end in `|| echo`, so a runner
    without PyMuPDF ran pub-check with the rendering checks silently off."""
    root = Path(__file__).resolve().parent.parent
    for rel in ("action.yml", ".github/workflows/pub-check.yml",
                ".github/workflows/make-manifest.yml"):
        text = (root / rel).read_text()
        lines = [ln for ln in text.splitlines() if "pip install" in ln and "pymupdf" in ln]
        assert lines, f"{rel} does not install PyMuPDF"
        assert all("||" not in ln for ln in lines), f"{rel} lets the install fail"
        assert 'python3 -c "import pymupdf, PIL"' in text, f"{rel} does not prove the import"
