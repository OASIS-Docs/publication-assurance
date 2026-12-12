<!--
Copyright 2026 OASIS Open
SPDX-License-Identifier: Apache-2.0
Authored by Michael Coletta, Technical Advisor to OASIS Open.
-->

# render: a Markdown specification rendered, staged and checked

`render.sh` turns one OASIS Markdown specification into the package OASIS
would publish, laid out at its `docs.oasis-open.org` path, and runs the
publication checks on it. A TC can see the verdict TC Administration will see
while the document is still the TC's to change. The workflow that runs it with
every other step is described in the
[convert and verify guide](../docs/CONVERT-AND-VERIFY.md); for a Markdown
edition of a DocBook source, see the
[Markdown edition guide](../docs/MARKDOWN-EDITION.md).

| File | Role |
|---|---|
| `render.sh` | Stage, render (HTML, then PDF), number the contents, check |
| `footer.py` | Reads the stage path and the PDF footer (name, track, copyright line, date) from the document |
| `print_pdf.mjs` | HTML to PDF in headless Chrome on the pipeline's A4 geometry, with that footer |
| `compare.mjs` | The published and rendered HTML side by side at named anchors |
| `review_pairs.py` | Published and rendered PDF pages paired for a reviewer, with a planted fault; then the review graded |

Requirements:
- pandoc 3.x;
- Python 3.10 or later with `beautifulsoup4`;
- poppler (`pdfinfo`, `pdftotext`);
- Node.js 18 or later with `npm` (`render.sh` installs `puppeteer-core` next
  to itself on first run);
- `rsync`, which stages the files;
- Chrome or Chromium (set `CHROME` if it is not found).

```bash
render/render.sh MD_DIR SCHEMAS_DIR OUT_ROOT     # SCHEMAS_DIR "-" when there are none
```

- **Stage.** The stage path is read from the document's "This stage" URL. The
  `.md`, everything beside it and the schemas are copied to
  `OUT_ROOT/<path>/`.
- **HTML.** The pipeline's step 1 (`.github/src/step_1_markdown_to_html_converter_V3_0.py`)
  makes the HTML.
- **PDF.** Step 2's print styles (`fix_html_for_pdf.py`: type scale, code
  wrapping, figure caps) are applied, then Chrome prints. The footer is the
  one published OASIS PDFs carry: the document name and "Standards Track Work
  Product" (or "Non-Standards Track" for a Committee or Project Note) on the
  left, the copyright line in the centre, the document's date and "Page x of
  y" on the right. Nothing in the footer comes from the day of the render.
- **Contents.** Chrome cannot number a table of contents as it prints.
  `.github/src/pipeline/toc_pages.py` (shared with step 2) reads each
  heading's page from the PDF and writes it in, and the PDF is printed again
  until no number moves. Numbering can push a
  heading onto the next page, so this can take several prints. After four
  passes with numbers still moving, the script prints the PDF with its
  contents unnumbered and says so on stderr, so that no unchecked page
  number is printed.
- **Check.** The script runs `pub-check/oasis_pub_check.py` on the staged
  package. With `PUBCHECK=0` it stops after staging; CI then runs the checks
  through the action.

Exit status:

| Exit | Meaning |
|---|---|
| 0 | The package is publishable (warnings do not fail it), or `PUBCHECK=0` and staging finished |
| 1 | The checks found blockers, or step 1 (Markdown to HTML) failed. Step 1's log is printed above the line "Step 1 (Markdown to HTML) failed" |
| 2 | `MD_DIR` does not hold exactly one specification `.md`; `footer.py` could not find the "This stage" URL, the date line or the copyright line in the document; or no Chrome or Chromium was found |

Any other command that fails stops the script with that command's own
status.

`render.sh` prints with Chrome, which GitHub's runners and most desktops
already have. The pipeline's own PDF step prints with wkhtmltopdf. Both
print the same published footer and numbered contents; until proposal 012
(v1.9.0) the wkhtmltopdf step printed the file name with `.html`, the day of
the render, no track line, and a running title header.

## compare.mjs

```bash
CHROME=/path/to/chrome node render/compare.mjs PUBLISHED RENDERED OUT_DIR cover,toc,core_entry
```

For each anchor, both pages are scrolled to the element and the viewport is
captured as `<n>-<anchor>-published.png` and `<n>-<anchor>-rendered.png`.
`cover` is the top of the page, and `toc` finds either contents list. With
no anchor list the default is `cover,toc`. An anchor missing on either side
exits 1: the editions differ in structure there. Fewer than three arguments
exits 2 with the usage line. The pictures are for a person to read. The
[verifier](../verify/README.md) checks the words.

## review_pairs.py

```bash
python3 render/review_pairs.py make RENDERED.pdf PUBLISHED.pdf OUT_DIR --key KEY.json [--sample 30] [--seed N] [--dpi 100] [--plant KIND]
python3 render/review_pairs.py grade KEY.json REVIEW.json [RERUN.json...]
```

Requires poppler and Pillow. `make` pairs each rendered page it samples
(every page with a figure or image, the cover, the contents, and `--sample`
random pages) with the published page sharing most of its words, aligned in
document order, and writes each pair as one image (published left) with the
reviewer's brief, `PROMPT.md`. One more pair holds a planted fault: a real
page with its footer erased, a band of text erased or, on a contents page, its
page numbers erased on the right. `--plant` chooses the fault: `footer`, `right-column`
(on a contents page, its page numbers) or `text-lines` (a band of text);
without it the kind is chosen at random. `--dpi` sets the resolution of the
page images (default 100). `KEY.json` records the planted pair and fault;
keep it where the reviewer cannot read it (`make` refuses a key inside
`OUT_DIR`).

The brief asks for lines copied from both sides before any judgement, and
every kind of element on each side. `grade` counts as evidence only a
distinct line of eight or more letters and digits that is not on most pages
(a bracket, "1" or a footer proves nothing), needs three of those per side
(fewer on a page with fewer), and rejects a pair when fewer than four in five
of its copied lines are on its pages. It accepts the review only when the
planted fault is named for what it is ("page numbers", "footer", "missing"),
and not by a word the reviewer writes about most pairs. It prints every other
difference for a person to rule on. Pass a re-run of the rejected pairs after
the first review: later answers replace earlier ones.

Why the grading is strict: on the DMLex pairs a Haiku reviewer copied lines
that are not on the page for 21 of 36 pairs, and its "difference" on the
planted pair described text that is not on the page. A grader that counted any
difference as a catch passed it.

## render_checks.py

The text checks read a package's words. A cover with no OASIS logo, a page of
the wrong size and a missing footer all have sound text, so the text checks
pass them. OpenDocument v1.4 Errata 01 was published in both of its stages
(CSD01 on 19 November 2026, Approved Errata on 11 December 2026) with no logo
on the PDF cover, and both audits said PASS. `render_checks.py` opens the PDF,
renders page 1 and measures what a reader sees.

```bash
python3 render/render_checks.py TARGET.pdf --html TARGET.html \
        --exemplar PREVIOUS-OASIS-STANDARD.pdf \
        --out report.json --pair-png cover-pair.png
# exit 0: every check passed | 1: a check failed | 2: a check was not evaluated
#      3: the exemplar was made with another tool | 5: bad invocation
```

Only exit 0 is a pass. A check that crashed, PyMuPDF or Pillow missing, and a
PDF that cannot be opened are exit 2 or 5, and pub-check reports each as a
BLOCKER that says NOT EVALUATED.

`TARGET`, `--html` and `--exemplar` each take a file or an `https` address. An
address is fetched fresh, and the report records it with its Last-Modified
date and the SHA-256 of what was read, so a report made after publication
shows it measured the files readers get.

| Check | What fails it |
|---|---|
| `cover-logo` | Page 1 of the PDF, or the HTML cover, does not show the OASIS logo: compared as a picture with the logo files served from docs.oasis-open.org/templates/, in shape and in colour, and on the PDF it must be at the head of the page (its centre in the top 40 per cent). An Open Project's own logo is accepted when named with `--logo FILE`; the report then says the cover matched an extra logo (`pdf_logo_match: extra`, with the file's SHA-256 in `logo_files`), a `--logo` file named like an official logo file is refused, and an audit record must declare the Open Project logo before it can pass. A superseded logo file passes with a warning (below) |
| `broken-references` | Text a renderer prints where a reference, a field or a table of contents could not be made, anywhere in the PDF (footers included) or the HTML, outside a declared quotation (below). Word and LibreOffice in English, German and French ("Error! Reference source not found", "Error! Bookmark not defined", "Error! No table of contents entries found", "Fehler! Verweisquelle konnte nicht gefunden werden", "Erreur ! Source du renvoi introuvable" and their relatives); LaTeX's "??" after Section, Figure, Table and the like; "[?]" standing alone where a citation should be |
| `page-size` | A page that is neither A4 nor US Letter, mixed sizes, or a size that differs from the exemplar's |
| `footer` | A page with no copyright line, or without its own page number |
| `fonts` | A font that is not embedded; a stand-in font (Liberation, DejaVu and the like) the exemplar does not also embed; a body or title family that differs from the exemplar's |
| `cover-layout` | Page 1 beside the exemplar's page 1: no logo where the exemplar has one, the logo in another place (left edge or centre more than 8 per cent of the page away) or of another width, another title size or colour, another cover-label colour, another left margin |

The exemplar is the previous OASIS Standard of the same work, never the TC's
own earlier stage: an earlier stage with the same fault agrees with the fault.
Without `--exemplar`, `fonts` and `cover-layout` report NOT EVALUATED, which is
not a pass.

An exemplar made with another tool cannot say what this PDF's fonts, cover and
page size should be: CSAF v2.0, the OASIS Standard, came from wkhtmltopdf and
CSAF v2.1 comes from Typst. The tool reads each PDF's own Creator and Producer.
When they name different tools, `fonts` and `cover-layout` report NOT
COMPARABLE and the page size is not held to the exemplar's; that is not a pass
either (exit 3). Name an OASIS Standard made with the same tool, or have the
publication's audit record declare the change of tool. What needs no exemplar
still runs and still fails: the logo, a font that is not embedded, the footer,
a page that is neither A4 nor US Letter.

The logo is matched in two measures. Shape: the picture and the official file,
each trimmed to its ink and reduced to 96 by 20 greyscale cells, must correlate
at 0.6 or more. Colour: the ink colour of the picture (the mean of the darker
half of its non-white pixels) must be within 40, in 8-bit RGB, of the official
file's. On 11 December 2026 the logo on 45 live covers measured 7 to 15; the
official logo with its colour channels swapped measured 77 and in greyscale 59.

`OASISLogo-v3.0.png` is the current logo. Its two predecessors
(`OASISLogo-v2.0.jpg`, `OASISLogo.jpg`) are accepted with a warning, printed as
a `WARNING` line and listed under `warnings` in the report; pub-check reports
it as a WARN. All 47 live publications swept that day (2024 to 2026) carry the
current logo, and OASIS Standards from before 2021 carry the older two. An
Errata is made to look like the standard it corrects, so on one of those the
old logo is right, which is why this is a warning and not a failure.

A stand-in font is a family such as Liberation or DejaVu that a renderer puts
in when the machine lacks the font the document asks for. A family the
document's own stylesheet names is not a stand-in: the OASIS Markdown styles
ask for LiberationSans.

### Error text a document quotes on purpose

An Errata that corrects failed references shows the published wording, error
text included. ODF v1.4 Errata 01 does: correction 2.7 quotes section 17.26 of
Part 3 as the OASIS Standard printed it, sixteen failed references and all.
That is content, not a fault, and it is allowed only when it is declared:

```json
{"quoted_error_text": [
  {"passage": "The <style:background-fill> element has the following attributes: draw:fill Error: Reference source not found, ...",
   "count": 16,
   "reason": "correction 2.7 quotes section 17.26 of Part 3 as the OASIS Standard published it"}
]}
```

```bash
python3 render/render_checks.py TARGET.pdf --html TARGET.html --exemplar OS.pdf --quoted declaration.json
python3 pub-check/oasis_pub_check.py STAGE-DIR --quoted declaration.json
```

The file is a list of such entries, or any JSON object holding the list as
`quoted_error_text` (the publication's audit record is one). The check holds
the declaration against the document: each passage must be in the PDF, and in
the HTML, exactly once (spaces and line breaks aside); it must hold exactly
`count` error texts; and every error text in the document must sit inside a
declared passage. A passage is looked for in the body of the pages, so that it
can run from one page to the next; error text in the foot of a page (the
bottom 11 per cent, where a footer field prints it) is in no declared passage
and fails the check. A passage that is not there, a wrong count, or one error
text outside the declared passages fails the check. An entry may add `"file"`,
the name of the one PDF it is about, for a package of several parts. Copy the
passage out of the document with a script; do not retype it. The declaration
for that Errata is the fixture
`tests/fixtures/render_checks/OpenDocument-v1.4-errata01-quoted-error-text.json`.

pub-check runs the first five checks on every PDF it reads (check class
`pdf-render`). When PyMuPDF and Pillow are not installed, when the PDF cannot
be opened, or when one check crashes, it reports a BLOCKER that says NOT
EVALUATED, and the Validation Report shows each condition that was not
measured as NA, never PASS. The two comparisons with an exemplar are run from
this tool, which is given the exemplar.

What it cannot see: whether the words are right (`verify/verify_pdf.py`
compares those); the footer's document identifier, stage name and date;
running headers; the layout of any page after the first; PDF bookmarks, link
targets, metadata and tagging. These are listed under "Known gaps" in the
[changelog](../CHANGELOG.md).

## Tests

`tests/test_render.py` renders the DMLex v1.0 OS Markdown edition and checks:
- the footer on page 3 against the document;
- the rendered PDF against the live published PDF with `verify_pdf.py`,
  which must find all 171 contents entries numbered;
- the checks' verdict on the PDF: no blocker about the PDF, and the title
  printed once on the cover;
- every contents number against the page its heading is printed on, and the
  pages found by heading text against the PDF's named destinations (step 2's
  method, since wkhtmltopdf writes no named destinations);
- `compare.mjs` against the published page, including a missing anchor and
  an anchor that exists but is invisible;
- a small Committee Note whose "This stage" URL is written as a link, staged
  at that URL's path, with its one contents entry numbered.

Without Chrome, pandoc and Node.js these tests skip; CI sets
`REQUIRE_CHROME=1`, which makes a missing tool a failure instead. Four more
tests run `footer.py` alone: the footer read from the DMLex document, a
Committee Note marked Non-Standards Track, a document without its date
refused, and a copyright year range with a retired Committee Note stage.
