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
    assert len(found) == 1 and found[0][0] == "WARN"
    assert found[0][1].startswith("NOT EVALUATED: the rendering checks did not run")
    assert "pdf-render" not in f.observed


def test_an_unreadable_pdf_is_reported(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    _, found = run(bad, None)
    assert found and found[0][1].startswith("NOT EVALUATED: the rendering checks could not read")
