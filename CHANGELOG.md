<!--
Copyright (c) OASIS Open 2026. All Rights Reserved.

This document may be copied, published, and distributed to others without
restriction, provided it is reproduced verbatim and this notice is retained.
Author: Michael Coletta, Technical Advisor to OASIS Open.
-->

# Changelog

Every release of the acceptance criteria gets an entry here, newest first,
referencing the GitHub issue(s) that drove it and the exact criteria that
changed, so the audit trail between versions is readable in one place.
The advertised check counts are asserted from the code by `--list-checks`,
never hand-counted.

Versioning follows the publisher-toolkit convention:

- **MAJOR**: a breaking contract change (exit-code semantics, `--json`
  shape, retired nide rule ids).
- **MINOR**: a new check, check class, or nide rule (the checks got stricter).
- **PATCH**: a fix inside an existing check, or documentation/diagram
  corrections (no new criteria).

Each version is anchored by a git tag on this repository.

## Unreleased

Nothing yet.

## v1.18.0 - 2026-12-12

MINOR: a new check class, `pdf-render`, and the tool behind it,
`render/render_checks.py` (#108). 194 conditions in 63 classes (was 186 in 62).

Both published stages of OpenDocument v1.4 Errata 01 (CSD01 on 19 November
2026, Approved Errata on 11 December 2026) had no OASIS logo on the PDF cover,
black cover labels and a narrow left margin, and both audits said PASS: every
check read the package's text, and the text was sound.

- `render/render_checks.py` opens a PDF, renders page 1 and measures six
  things: `cover-logo` (the OASIS logo on page 1 of the PDF and on the HTML
  cover, compared as a picture with the official logo files), `broken-references`
  (no "Error! Reference source not found" or its relatives), `page-size`,
  `footer` (the copyright line and the page's own number on every page),
  `fonts` and `cover-layout` (page 1 beside the page 1 of an exemplar: the
  previous OASIS Standard of the same work, never the TC's own earlier stage).
  It reads files or https addresses, and its JSON report records the address,
  date and SHA-256 of what it read. A check that could not run says NOT
  EVALUATED, which is not a pass. An exemplar made with another tool (CSAF
  v2.0 from wkhtmltopdf, CSAF v2.1 from Typst) is not compared for fonts and
  cover layout: those report NOT COMPARABLE, also not a pass, until an
  exemplar from the same tool is named or the audit record declares the
  change. A font family the document's own stylesheet names is not a stand-in.
- `pdf-render` (8 conditions): pub-check runs the five checks that need no
  exemplar on every PDF. A missing logo, error text, a wrong page size and a
  missing footer are BLOCKERs; a stand-in font is a WARN to settle against the
  exemplar. Without PyMuPDF and Pillow the class reports NOT EVALUATED, and
  that is a BLOCKER: a package whose PDF nobody looked at does not read as
  publishable anywhere. The same holds for a PDF that cannot be opened and for
  one rendering check that crashes. In the Validation Report every condition
  that was not measured reads NA with "NOT EVALUATED", never PASS. The action,
  the reusable workflow and the manifest workflow install both packages and
  fail if they do not install.
- Error text a document quotes on purpose is declared, not waved through. That
  Errata quotes the failed references of the OASIS Standard it corrects
  (seventeen error texts on page 8). `--quoted FILE` (both tools) names each
  quoting passage with its count and reason; the check requires each passage
  to be in the PDF and the HTML exactly once, to hold exactly that count, and
  every error text in the document to sit inside one. Undeclared error text,
  or one more than declared, is still a blocker.
- Fixtures: the Errata as published on 11 December 2026 and the cover of the
  OpenDocument v1.4 OASIS Standard, Part 1. CI installs PyMuPDF and fails,
  where it used to skip, if the rendering tests cannot run.

Changes after the adversarial review of 11 December 2026, which returned FAIL
on the first build of these checks (pull request #108):

- A rendering check that did not run is a BLOCKER, and its Validation Report
  rows read NA, not PASS (above). Before, PyMuPDF missing gave 0 blockers and
  PASS for the logo, the cross-references, the page size, the footer and the
  fonts on a PDF with no logo.
- `broken-references` with `--quoted`: error text in the foot of a page (the
  bottom 11 per cent, where a Word STYLEREF field in a footer prints it) is
  counted and is outside every declared passage. Before, the declared path
  read only the body of each page, and one "Error! Bookmark not defined." at
  the foot of the Errata's page 3 passed as "17 error texts, every one
  declared" while 18 were found.
- `cover-logo` compares colour as well as shape. The official v3.0 logo with
  its colour channels swapped, or in greyscale, has the logo's shape and is
  not the logo. The measure is the ink colour of the picture against the
  official file's; the logo on 45 live covers is 7 to 15 away in RGB, the
  swapped logo 77, and the limit is 40. An SVG logo's gradients are painted
  with their first colour before it is measured, because MuPDF paints them
  black.
- `cover-logo` requires the logo at the head of page 1 (its centre in the top
  40 per cent of the page), and `cover-layout` compares the logo's place with
  the exemplar's (left edge and centre, as shares of the page, within 8 per
  cent). Before, the logo at the foot of page 1 passed both.
- A superseded logo file (`OASISLogo-v2.0.jpg`, `OASISLogo.jpg`) on the cover
  is a warning, in the tool's report (`warnings`) and as a pub-check WARN. A
  warning, not a blocker: all 47 live publications swept (2024 to 2026) carry
  `OASISLogo-v3.0.png`, so a new publication with an old logo is worth saying;
  but OASIS Standards from before 2021 carry the older two (MQTT v5.0, SARIF
  v2.1.0, OpenC2 v1.0, XLIFF v2.1), and an Errata is made to look like the
  standard it corrects, so the old logo can be the right one.
- `broken-references` knows more error texts: Word's "No table of contents
  entries found", "No table of figures entries found", "Main Document Only",
  "Filename not specified", "Not a valid result for table" and others of the
  family; Word's and LibreOffice's German and French forms ("Fehler!
  Verweisquelle konnte nicht gefunden werden.", "Erreur ! Source du renvoi
  introuvable." and their relatives); LaTeX's "??" after Section, Figure,
  Table and the like; and "[?]" standing alone where a citation should be.
  "a ?? b" in code, "[?]+" in a pattern and "items[?]" are not taken for
  error text.
- The Gate change review reads the review's stated verdict: a section saying
  `Verdict: FAIL` (or anything but PASS) is refused whatever tests it names.
  `render/*.py` is now a gated path beside `pub-check/*.py`.

Changes after the second adversarial review of 11 December 2026, which
returned FAIL on the fixes above:

- `--logo` can no longer stand in for the OASIS logo. A logo given with
  `--logo` is keyed `extra:<its name>`, one named like an official logo file
  (`OASISLogo-v3.0.png`) is refused, and on a tie the official file wins. The
  report lists every reference logo with its kind (official or extra), path
  and SHA-256 (`logo_files`), says which kind the cover matched
  (`pdf_logo_match`, and `match` for the HTML), and records the arguments it
  was run with (`arguments`). Before, some other picture saved as
  `OASISLogo-v3.0.png` and given with `--logo` replaced the official file, and
  a cover with no OASIS logo passed all six checks.
- The Gate change review requires exactly one `Verdict:` line in the review
  section, and that verdict PASS. Before, a section with its FAIL line deleted
  passed on its test ids alone.
- In the audit record tool (`oasis-deploy/audit_report.py`, outside this
  repository): validate runs the rendering checks again on the package's own
  PDF and HTML at `package.commit` and refuses PASS unless every result
  matches the report; a cover matched by a `--logo` file needs the record to
  declare the Open Project logo by reason and SHA-256; the exemplar must be an
  OASIS Standard read from docs.oasis-open.org (a local copy is tied to its
  address and its bytes compared); a package HTML must have had its cover
  checked; and the rule applies to every record not committed before
  11 December 2026.

### Known gaps

The reviews named these, and they are not built.

- Error text a document quotes on purpose is declared with a reason, and
  nothing checks the reason. A genuine failed reference declared as a
  quotation passes; only a person reading the declaration in the audit record
  catches it.

A rendering check does not yet look at:

- the footer's document identifier, stage name and date (a footer left at
  csd01 on a cs01 passes);
- running headers;
- any page after the first for layout: a blank page, text running off the
  page, a missing picture, a table wider than the page;
- PDF bookmarks, internal link targets and the title in the metadata;
- tagging (accessibility structure);
- the title, stage and date on the cover against the HTML;
- error text inside an HTML attribute (a tooltip);
- the Liberation Sans warning on Word-made publications whose template names
  that font (SARIF v2.1.0, TAXII v2.1): it fires as a WARN and is settled
  against the exemplar.

## v1.17.2 - 2026-11-06

PATCH: two fixes inside existing checks, for errata file names and the
mixed-case names ODF uses (#106). No new criteria.

- `stage-token`: an Errata package's Latest-stage URL may carry its own
  errataNN in the filename when it sits at the package's own
  `[WP]/vN.N/errataNN/` and is named `[WP]-vN.N-errataNN` (optionally with a
  `-partN-name` or `-complete` tail). Naming Directives v1.7 Section 4 makes
  `/errata01/` a required directory, so errataNN there names the Errata, not
  a stage; OData published that way (`odata/odata/v4.0/errata03/odata-v4.0-errata03.html`).
  Any other stage token, another Errata number, version or Work Product, or a
  bare stage word such as `-os` still blocks.
- `case`: a filename whose only upper case is a WP-abbrev spelled exactly like
  the package's Work Product directory (`OpenDocument/v1.4/.../OpenDocument-v1.4-errata01-csd01.odt`)
  is no longer refused. The Naming Directives permit mixed case and camel
  case; the version, errata and stage tokens and the extension must still be
  lower case. In a flat ZIP the directory is built from the filename, so there
  only the shape and lower-case rules apply.

## v1.17.1 - 2026-11-05

PATCH: two fixes inside existing checks, on top of v1.17.0. No new criteria.

- A package whose name ends in `.ZIP`, `.Zip` or any other case of the
  extension is now unpacked and checked exactly like a `.zip` one, instead of
  being refused as "not a directory" (#98).
- An empty ZIP is now refused with a plain message and exit 2, instead of a
  traceback and exit 1, and the "Delivery items do not share one basename"
  finding names a package's extension as it was given, so `x.ZIP` is no
  longer shown as `x.zip` (#101). A ZIP entry `./` is no longer refused as
  escaping the extraction folder, and a refused ZIP no longer leaves its
  temporary extraction behind.

## v1.17.0 - 2026-11-04

MINOR: eight new rules in `pub-check/rules/oasis.rules.yaml`, which nide reads,
taking the file from 18 rules to 26. They carry the cover-page, keyword and IPR
notice areas of the TC Handbook's editorial quality verification checklist,
and the markdown half of `link-mismatch`, to authoring time:

- `OASIS-COVER-THIS-STAGE`, `OASIS-COVER-PREVIOUS-STAGE` and
  `OASIS-COVER-LATEST-STAGE` (BLOCKER): the three required URI blocks, with the
  expressions pub-check's `template` check already blocks on. A first stage
  keeps its Previous heading and writes N/A under it, so all three can block.
- `OASIS-TITLE-VERSION` (WARN): some heading carries a `Version <number>`
  identifier. Agreement with the package version stays in pub-check.
- `OASIS-COVER-STAGE` (WARN): the cover names the stage, in the TC and Open
  Project forms.
- `OASIS-NOTICES` (WARN): a heading containing "Notices".
- `OASIS-KEYWORDS-SECTION` (WARN): where RFC 2119 key words are used, a Key
  Words or Terminology section declares them.
- `OASIS-LINK-TEXT-MISMATCH` (WARN): a link that shows a URL links to that URL,
  the same pairs pub-check's `link-mismatch` reads in the markdown.

The rules were run with nide 2026.11.1 over the nide sources of CSAF v2.1,
DPS prov-meta, MQTT-SN, OpenEoX Core and SARIF v2.2, and over 75 published
Markdown specifications (CSAF, DPS, NIEMOpen, OData, AMQP, SARIF, TOSCA); the
cover-heading patterns were also matched against 327 Word- and LaTeX-native
covers (KMIP, PKCS#11, VirtIO, LegalDocML, ECF). No rule fired on a correct
document. `references-resolve` was left out: nide registers only heading
labels, so every `[RFC2119](#RFC2119)` citation that `OASIS-RFC-2119-CITED`
requires would be reported unresolved. Two further candidates from the
mapping brief were also left out because nide cannot address the title or a
single heading's label: the title not beginning with "OASIS", and the
non-normative label on an Examples heading.

PATCH: `vml-fallback` counts only VML pictures, a `v:imagedata` with a `src`.
Word's horizontal-line shapes carry a `v:imagedata` with no `src` and no
picture, so they need no fallback image. On the AKN Core v2.0 OS Part 2 Word
HTML (3 Nov 2026) eight of them made the check block a cover logo that had its
fallback; it now counts one picture and one fallback.

PATCH: `--emit-manifest` on a Multi-Part Option 1 stage directory wrote a bare
`manifest.txt` with no title, Release URI or Manifest URI, because the stage
directory holds no document of its own. It now names the file for the package
(`<stem>-<stage>-manifest.txt`, as the zip) and reads the title and URIs from the
first part (OData Version 4.02 CS01, 30 Oct 2026).

PATCH: `--emit-manifest` on a ZIP target is refused (#95). A ZIP is checked in
a temporary extraction that is deleted when the run ends, so both manifests
were written there, reported as written, and lost. The run now stops with exit
2 and a message on stderr, prints no report and writes nothing. The refusal
also covers `.ZIP` and other spellings of the extension, which are not opened
as packages either. Unpack the package and pass its directory. A workflow that
passed a ZIP with `--emit-manifest` now fails with exit 2 where it used to
pass; it was never getting manifests. Two neighbouring faults went with it: a
missing `.zip` target, which raised a traceback with exit 1 (the blockers
exit), now exits 2 with a message, and a stage directory whose name ends in
`.zip` is checked as a directory instead of being opened as an archive.

PATCH: two fixes inside existing checks for Multi-Part Work Products laid out
as Naming Directives v1.7 s6.1 Option 1 (each part in its own
`[partNumber]-[partName]/` folder under the stage directory). Prompted by OData
Version 4.02 CS01, Oct 2026. Single-document packages are unchanged: on seven
CSAF and CSAF CVRF stages in examples/ the findings and observed values are
identical before and after.

- **A Multi-Part Option 1 stage directory is checked part by part.** Its stage
  directory holds no document of its own, so the checker reported "No
  delivery items found" and checked nothing. It now checks each part folder's
  documents (`<stem>-<stage>-partN-name.md/.html/.pdf`) as documents of the
  stage, so stage and version come from the stage directory and the parts'
  Latest-stage URLs (`.../v4.02/odata-v4.02-part1-protocol.html`) are accepted.
  Each part's findings carry its folder name ("part2-url-conventions: Editor
  TODO left in ..."); the package-wide checks (names, hygiene, manifest,
  schemas) run once against the stage directory. A part folder whose files
  are named for another stage is checked too, and the filenames check
  reports it, rather than the part being skipped.
- **A Multi-Part Option 1 zip reads its stage from the zip name.** A zip whose
  members start with the part folders was checked with the first part folder
  as its stage ("Stage 'part1-protocol' is not a recognized stage token"). The
  stage directory is now the folder that holds the parts, named from the
  zip's `<stem>-<stage>.zip`.

PATCH: documentation and CI. The rendering workflows run on ubuntu-24.04 and
install fonts-liberation2 by name, so a runner image change cannot swap the
PDF fonts (#89). The documentation was polished and a wiki is generated from
the repository markdown (#90). The diagram PNGs were re-rendered at 186
checks, with the script that renders them, `assets/render_pngs.py` (#93).

## v1.16.1 - 2026-11-03

PATCH: one fix, on top of v1.16.0 only. `--emit-manifest` with `--json`
printed its two `wrote <path>` lines on stdout ahead of the JSON report, so the
action's report readers failed with "Expecting value" and publisher-toolkit
step 4.0 (Generate manifests) failed on every run (CSAF v2.1 csd04, SARIF v2.2
csd01, NIEM NDR v6.0 psd02). The go-live workflow's "Generate missing
manifests" step made the same call. With `--json` those lines now go to
stderr; plain-text output is unchanged. No check, condition or finding
changed. Pinned by three tests in tests/test_manifest_emitter.py (#83).

## v1.16.0 - 2026-10-22

MINOR: a new check class (version-refs), one condition fewer (fence-collapse's
portability note is now INFO), and fixes inside content-labels, pdf-sync and
the rule citations. 186 conditions across 62 classes (was 187 across 61).
Prompted by CSAF TC editor feedback on the CSAF v2.1 csd04 validation report,
22 Oct 2026. No check in this release asks a TC to change anything in csd04;
on the csd04 package the checker now reports 2 warnings and 6 notes where it
reported 6 warnings and 9 notes (content-labels notes: 1, was 5).

- **New class `version-refs`; front-matter no longer scans the whole
  document.** The front-matter check compared the version in every
  docs.oasis-open.org URL anywhere in the Markdown with the package's version,
  so a citation of another specification in Informative References (CSAF CVRF
  v1.2 in CSAF v2.1) was reported as a stale link under the front-matter
  heading. That scan is now its own class, `version-refs`, and:
  - compares only this work product's own URLs (Naming Directives v1.7 6.1:
    `/[tc-shortname]/[WP-abbrev]/[version-id]/`), so `csaf/csaf-cvrf/v1.2/`
    is not compared with `csaf/csaf/v2.1/`; the scheme is ignored, so a stale
    `http://` link to this work product still warns;
  - treats a URL that appears only inside a References section as a
    deliberate citation: it is recorded as the observation
    `other_versions_cited_in_references`, not warned on. A References section
    is a heading whose whole title, after its number or annex letter, is
    "References", "Normative References", "Informative References" or
    "Bibliography", with its subsections; a body section that only mentions
    references ("Document Property - References", five in CSAF v2.1) is not;
  - names the Markdown line and section of the first other-version link it
    reports, and no longer calls the link "external";
  - no longer reads a closing `*` or `]` as part of a URL.
  The Previous stage and Related work exemption is unchanged (a URL listed
  there is excused wherever else it appears in the Markdown). Plain-language
  text, the crosswalk and CHECKS.md follow. Tests:
  `tests/test_front_matter_urls.py`.
- **fence-collapse: the portability note is INFO, and says what the OASIS
  pipeline does.** When the published HTML shows every flagged fence as code,
  the finding was a WARN saying pandoc's default reader, "the OASIS pipeline's
  step 1", collapses those fences. Step 1 rewrites these fences before pandoc
  reads them (publisher-toolkit `lib/preprocess_md.py`, since v0.2.0): on CSAF
  v2.1 csd04 it renders 726 code blocks and collapses none. The note is now
  INFO, says no action is needed, says the text after the language name is
  valid CommonMark and GitHub Markdown, and says the OASIS pipeline's step 1
  rewrites the fences before pandoc reads them. A fence the HTML does not show
  as code, or a package with no HTML, is still a BLOCKER. A language name
  followed only by pandoc attributes (`` ```yaml {.numberLines} ``), which
  pandoc's markdown reader reads as a fence, is no longer flagged at all.
- **fence-collapse: a remedy every reader renders.** Both messages
  recommended the curly-attribute fence `` ```{.lang title="..."} ``, which
  suits pandoc only: gfm and commonmark read `{.lang` as the language name, and
  GitHub highlights it as the wrong language. The remedy is now the note as an
  HTML comment on its own line above a plain `` ```lang `` fence, which
  pandoc's markdown, gfm and commonmark readers and GitHub all render as code.
  Tests: `tests/test_fence_collapse.py`.
- **content-labels: the OASIS template's appendix sentence is a label.** The
  template (master 1.05) requires "(This appendix does not form an integral
  part of this Specification and is informational.)" under each appendix, and
  "(This annex forms an integral part of this Specification.)" marks an annex.
  The check did not read either (the parentheses, the word "informational",
  and an annex sentence with no marker word), nor an opening such as "This
  appendix provides informative guidance", so four labelled CSAF appendices
  were each reported unlabelled. The advisory no longer advises the word
  "Non-normative", which no OASIS rule requires; it names the template
  sentence that fits the heading (the annex sentence under an Annex, the
  appendix sentence under an Appendix) and quotes Conformance Requirements
  for Specifications v1.0, 7.3.
  Tests: `tests/test_content_labels_template_sentence.py`.
- **pdf-sync: another version cited in Related work or Previous stage is
  expected.** The PDF check warned on every other version of the
  specification on pages 1 to 3, including the one the cover lists under
  "This specification replaces or supersedes:". It now excuses the lines of
  the Previous stage and Related work blocks, found by the Related work
  heading or by the template's first sentence in any of its wordings ("This
  document ...", "This specification ...", "supercedes"). A block with no
  closing front-matter label within 40 lines excuses nothing, and the same
  URL printed elsewhere on those pages still warns; a PDF rendered from an
  older draft is still caught by the separate this-stage URL BLOCKER. A URL
  that pdftotext wraps after "https://" is now rejoined before the scan.
  Tests: `tests/test_pdf_sync_related_work.py`.
- **Rule citations name the published document.** Check messages and the
  condition registry cited snapshot files under `pub-check/corpus/` ("per
  handbook-Conformance.txt", "naming-directives.txt Section 4"), which a
  reader of a validation report cannot look up. The CLI output (text and
  `--json`, findings and the `conditions` inventory) now names each document
  as published ("the TC Handbook page 'Conformance Clauses'", "the OASIS
  Naming Directives v1.7"), derived from each snapshot's own title via
  `corpus/MANIFEST.json`. Before, 29 registry rows and four classes' messages
  printed corpus file names; now none do. Test:
  `tests/test_rule_citations_public.py`.
- **Step 1 and verify_md read a fence's info string as GitHub does.** This
  repository's own step 1 (`.github/src/pipeline/html_converter.py`) and
  `verify/verify_md.py` read Markdown with pandoc's markdown reader and nothing
  before it, so a fence opened as `` ```yaml <!--json-path(...)--> ``
  collapsed to inline code there. The new `pipeline/fence_info.py` cuts such
  an info string to its language name before pandoc, as publisher-toolkit's
  step 1 does; a language name followed only by pandoc attributes is left
  alone, because pandoc reads it as a fence and applies the attributes. On CSAF v2.1 csd04 verify_md now reads 726 code blocks, as
  published, where it read 630. Documents with no such fence convert byte for
  byte as before. Tests: `tests/test_fence_info.py`.

## v1.15.3 - 2026-10-15

PATCH: plainer wording in report text, no change to any check and no change to the `--json` output.

- Changed: check messages say 'checked against' instead of 'gated on'. The
  redirect-service check (uri-alias) described its comparison as "gated on the
  anchor text" and "gated on the sentence window"; the comment-resolution-log
  description said "csd gate" and "cnd gate"; the asset-refs note said "you are
  gating a live-edge capture"; and the comment-resolution-log not-applicable
  observation was labelled "gate". The validation report's "Gate exit code" field
  and the `--exit-code` help text, and two job-summary messages in
  publish_report.py ("The gate produced no readable --json report"), used the
  word too. None of these words is meant for a report reader, so they now read
  "checked against", "csd package", "cnd package", "checking", "applicability",
  "Checker exit code" and "The checker ...". The `--json` output is unchanged: the
  comment-resolution-log `observed` key stays `gate`, and reports label it
  "applicability" (`OBSERVED_LABELS` in `validation_report.py`). No check id,
  class, count or severity changed.
  Pinned by `tests/test_no_gate_wording.py`, which scans every printing module
  (including snake_case such as `gate_exit_code` and the first docstring line
  that `--help` prints).

## v1.15.2 - 2026-10-14

PATCH: plainer job summary wording, no change to any check.

- **Job summary wording** (`pub-check/publish_report.py`, `pub-check/render_summary.py`,
  `pub-check/validation_report.py`): with `publish-branch: ''` the summary no longer
  shows "Report not published: publishing is off (`publish-branch` is empty)" with a
  second copy of the verdict. That is a choice in the workflow, not something a
  committee acts on, so there is no report-links block at all, and the notice says the
  full report files are under Artifacts on the run page. The `report-publish-note`
  output is unchanged. The report-files sentence no longer speaks of files "written on
  the runner" and a "follow-up step": it names the folder and says it is listed under
  Artifacts at the bottom of the run page when the workflow uploads it, and the
  per-check section no longer repeats it as a list of file paths. Pinned by
  `tests/test_tc_view.py::test_with_publishing_off_the_summary_never_mentions_the_setting`.

## v1.15.1 - 2026-10-14

PATCH: a fix inside existing checks, no new criteria.

- **Which file is the package's source**: a Word package whose stage root
  also held a `README.md` or a `-comment-resolution-log.md` was read as a
  Markdown package with that file as its source, because the delivery-item
  lookup falls back to the shortest stem per format. Every front-matter check
  then ran on the README and blocked. A source named for the stage (including
  the `-<stage>-partN-name` multi-part form) now wins over one that is not; a
  stage-named `.md` still makes the package a Markdown package, and with
  nothing named for the stage every file stays checked, so the filenames
  check still reports each one. `run()` and `--emit-manifest` use the same
  rule. The adversarial review found the two last cases and they are pinned.
  No corpus package's findings change. Pinned by
  `tests/test_word_package_stray_md.py`.

## v1.15.0 - 2026-10-14

MINOR: the result as a committee reads it. The checks themselves are
unchanged (187 conditions across 61 classes) except that the residue check
now names the line of each editor note, below. Exit codes, the
`fail-on-blockers` behaviour and every output keep their meaning.

A committee asked to see the outcome easily and to follow what the issues
are. Every run now says the same thing in four places:

- **The job summary** opens with one line, `Publishable` or
  `Not publishable: N blockers, M warnings`, then a table of the blockers:
  where each one is (the file and line, linked to that line at the commit
  when the file is in the repository), what is wrong in plain English, and
  how to fix it, with the checks' own message beside it as the detail. The
  warnings follow in a second table, folded. The full findings list and the
  per-check tables stay below, folded; the per-check section is now headed
  `Every check in detail` and no longer repeats the verdict.
- **Annotations**: each blocker and warning the checks can tie to a line is
  marked on that file and line (`::error` / `::warning`), so a pull
  request's Files changed tab shows it in place. GitHub shows 10 of each per
  step; one notice counts the rest. New input `annotations` (default
  `true`).
- **A pull request comment**: on `pull_request` and `pull_request_target`
  runs, one comment per summary title carries the outcome and the tables,
  and lists what was fixed since the previous run. Each run updates it in
  place; a comment someone else wrote is never edited. New inputs
  `pr-comment` (`auto`, the default, comments on pull requests only;
  `false` never) and `pr-comment-token` (default `github.token`). It needs
  `permissions: pull-requests: write`; without it, or on a fork's pull
  request, the step logs a warning and nothing else changes. The Quick
  start workflow and `examples/consumer-workflow.yml` now grant it.
- **The report files**: the Markdown, HTML and PDF Validation Reports open
  with the same outcome and tables, with no row limit, for editors who do
  not use GitHub.

The plain English comes from `pub-check/plain_language.py`: one entry for
every check class, plus condition-level wording where a class's text would
misdescribe a condition (a check that could not run, a placeholder that is
fine in an early draft, a schema `$id`, and others). A test fails if a check
class has no entry or an entry names a condition the checker does not
register. Where a finding is comes from its own message, deterministically
(`pub-check/tc_view.py`): a line number it gives, a JSON parser's position,
or the first line of the delivery file that holds the address or text it
quotes, preferring a link target over the same address as cover text. The
files are the checker's own delivery items, never a `-DIFF` PDF or a comment
resolution log. A `.zip` target is not located.

- **residue**: `Editor TODO left in markdown line N: 'TODO:'` and
  `'tbd' placeholder section left in markdown line N.` now name the line
  (the code-block blanking keeps line numbers). Before, every TODO in a file
  produced the same message, which the checker merges, so a document with
  three TODOs reported one blocker; it now reports three, one per line to
  fix. This is the only change to a count.
- The unreadable-target summary (exit code 2) now escapes the summary title
  and the target as plain text, as every other summary block already did.

An independent adversarial review built counterexamples against the first
draft; each is pinned by a test in `tests/test_tc_view.py`: dual-link
warnings placed on the cover line instead of the link (52 of 64 in the
corpus), findings placed on a `-DIFF` PDF or a larger comment log, a moved
TODO listed as resolved while still present, a dangling symlink in the stage
failing the summary step, a pasted marker making the action edit someone
else's comment, an edited state block breaking every later update, a comment
over GitHub's size limit, `NOT EVALUATED` findings described as defects,
"Same as above" across two different conditions, and line drift on U+2028.

## v1.14.0 - 2026-10-14

MINOR: six new conditions (181 to 187 across the same 61 classes), the
NOT EVALUATED reports below; the other entries are fixes inside existing
checks.

- **NOT EVALUATED** (new, in revision-collision, public-review-metadata,
  schema-id, xml-namespace, pdf-sync and package-refs): the checks that need
  the cover's This-stage base URL returned without a word when there was
  none. On SARIF v2.2 CSD01 the cover's This-stage URLs did not parse, and
  schema-id skipped a real `$id` defect while the report looked cleaner than
  the package was. Each of these checks that applies to the package now
  reports `NOT EVALUATED` with the reason. The four that read only the
  package (schema-id when it ships JSON, xml-namespace when it ships
  XSD/WSDL/RELAX NG, pdf-sync when it ships a PDF, package-refs on the
  Markdown track) always block: the This-stage BLOCKER that explains the gap
  can itself be adjudicated as a tool false positive, as SARIF's was, and the
  skipped check must not go with it. The two network checks block unless a
  This-stage BLOCKER already stands, and are not reported under
  `PUB_CHECK_OFFLINE`, where they never run. Found by the adversarial review
  and fixed with it:
  - A This-stage URL that names a real file under another stage's directory
    (a cover copied from the previous stage) set the base to that directory,
    so schema-id compared correct `$id`s with the wrong address and reported
    them wrong. The Markdown cover now takes the base only from a URL under
    the package's own `/version/stage/`, as the HTML cover already did.
  - "not valid JSON" in schema-id runs without a base URL; only the `$id`
    comparisons need one.
  Over the corpus offline, no exit code changes and no stage package's
  findings change. The four targets with no base, all already failing (the
  CSAF v2.0 and v2.1 version roots, the CSAF v2.0 errata01 directory and
  EoX Core v1.0 CSD01), each gain two or three NOT EVALUATED BLOCKERs.
  Pinned by `tests/test_not_evaluated.py`.

- **conformance-structure**: a wrapped list line that mentions a profile
  was read as a profile title. The CSAF v2.1 draft wraps an item in clause
  9.1.7 as "according to the profile specified in `$.document.category`";
  with its inline code blanked the line looked like a title, and that
  "profile" took clauses 9.1.7 to 9.1.9, so the diff against CSD03 reported
  all three as "removed/renumbered" though the clause headings are unchanged.
  A profile title now has to begin with a capital or a digit. Pinned by
  `tests/test_conformance_profiles.py`.

- **`--emit-manifest`**, `items[].role`: only `.md` files were tagged
  `authoritative`, so a Word-authored package (KMIP Usage Guide v3.0 CND02)
  listed its authoritative `.docx` as `other`, and every `.md` in a package
  (a comment-resolution log, a schema README) was tagged authoritative. The
  authoritative item is now the package's source as pub-check reads it, the
  Markdown, else the Word file, else the ODT, preferring the one named for
  the stage; any other `.md` is `other`. Pinned by
  `tests/test_manifest_emitter.py`.

- **Publishing the report** (`pub-check/publish_report.py`): a matrix job
  could lose its report without a word. When two jobs push to the reports
  branch at once, git's message for the loser names both commits
  (`is at <sha> but expected <sha>`), and the test for a token without write access
  matched a bare `403` anywhere in that message, so a SHA or a directory
  name containing 403 turned a lost race into "the workflow token cannot
  write to this repository": no retry, exit 0, report never published. CI
  run 37773095988 dropped one of six reports, most likely this way: the run
  kept no stderr, but the whole six-job test took 2.4 seconds, too short for
  retries to run out, and this was the only way a report was dropped in 185
  rounds of six concurrent publishes on Linux. The test now matches
  GitHub's own refusal (`The requested URL returned error: 403`), and the
  protection-rule test matches `GH006` and `GH013` only as GitHub's error
  codes, not inside a branch name. An adversarial review of the fix found
  four more ways to lose or misreport a report, all fixed:
  - A lost race is retried for up to 300 seconds instead of 10 times: 3 of
    30 jobs, with 2 seconds of latency per git call, ran out of attempts.
  - Only git's lost-race reasons are retried (`fetch first`,
    `non-fast-forward`, `cannot lock ref`, `incorrect old value provided`,
    `reference already exists`, `failed to update ref`). Before, any
    message containing "rejected" was, so a push GitHub's large-file check
    refused was retried and reported as "the branch kept moving".
  - Two titles that make the same folder name ("CSAF v2.1 (prose)" and
    "csaf v2.1 prose", or two that differ only after 80 characters) no
    longer overwrite each other's report: the second gets a folder named
    for its title, and keeps it from run to run.
  - A Pages API answer that is not a JSON object no longer crashes the
    script after the report has landed.
  A publish that was tried and did not land (the branch kept moving, or
  git failed) now exits 1 with the reason on stderr; the action runs the
  step with `continue-on-error`, so the checks' result is unchanged, and a
  test now holds that setting in place. Publishing that is off, a fork's
  pull request and a token without write access still exit 0 with the
  reason stated. Pinned by `tests/test_publish_report.py`.

- **md-links** and **all checks that read Markdown prose** (through
  `strip_code_blocks`), a third pass on where code is, each case rendered
  with pandoc 3.8.2.1 first:
  - A fenced code block inside a list item or a blockquote, or indented one
    to three spaces, is now code, as an unindented one already was. A fence
    counts only with its closing line inside the same item or quote; after
    paragraph text, only a backtick fence at the block's own text column
    starts code (pandoc reads `~~~` there as text).
  - After a block-level HTML tag alone on its line (`<pre>`, `<section>`,
    `<table>` and the rest of pandoc's list; not `<div>`), a quote may start
    on the next line, and the blocks inside give up as many spaces as that
    next line is indented. So `<pre>`, a whitespace-only line, then a
    four-space URL is a paragraph pandoc links (missed before), and
    `<pre>` then `>     url` is code in a quote (blocked before).
  - A list marker straight after paragraph text no longer opens a list item,
    as in pandoc.
  - CRLF line endings: pub-check reads the Markdown in text mode, so `\r`
    never reaches the checks. Pinned by a test; nothing changed.
  Pinned by `tests/test_md_backslash_break.py`, now 151 cases. Over the 12
  corpus packages the findings are unchanged (272 before and after); on the
  OData v4.02 Part 1, OData Vocabularies v4.0 and CSAF v2.1 CSD03 packages
  they are unchanged too (54, 32 and 38).

- **residue**, the 'Will be filled in' placeholder: the check matched the
  phrase anywhere, so specification prose drew the placeholder WARN. KMIP
  Test Cases v3.0 WD01 s2 says "in actual request and response messages
  these dynamic values will be filled in with valid values" and was told it
  carried a placeholder (14 Oct 2026). The same sentence drew it on KMIP
  Profiles v3.0 and PKCS#11 Profiles v3.1 and v3.2, and ODF v1.4 Part 3's
  "will be filled independently" drew it too. The phrase now counts only
  where the template's placeholder stands: after an opening bracket (`<`,
  `\<`, `&lt;`, `&#60;`, `&#x3C;`, `[`, with spaces or `&nbsp;`), or opening
  a line, list item, quote, table cell, parenthesis or HTML element with a
  capital W, and only as the whole word "in". The template's form as OpenEoX
  EoX Core v1.0 CSD01 published it, `- \< Will be filled in at CS01 \>` in
  the Markdown and `<li>&lt; Will be filled in at CS01 &gt;` in the HTML,
  still warns on the live files. An adversarial review ran the change over
  the 61 spec copies on disk that contain the phrase: only the OpenEoX
  placeholders are reported. Its counterexamples (Word HTML entities and
  `&nbsp;`, a parenthesised, numbered or emphasised placeholder, "filled
  independently") are each pinned by a test. On the staged KMIP Test Cases
  v3.0 CND01 tree the residue WARN is gone and no other finding changed (149
  warnings to 148). No corpus package contains the phrase, so the corpus
  findings are unchanged. Pinned by `tests/test_residue_fill_in.py`.

- **front-matter**, **stage-uri-live** and every check that reads the cover's
  This, Previous and Latest stage URLs: a URL written as a Markdown autolink,
  `<https://...>`, kept its closing `>`. That is the form the md-links
  warning recommends, and SARIF v2.2 CSD01 and the CSAF v2.1 draft use it.
  SARIF got three false "This-stage URL points at 'sarif-v2.2-csd01.md>'
  which is not a file in the package" BLOCKERs; the CSAF draft got six false
  "Previous/Latest stage URI returns HTTP 404" BLOCKERs on `...md>` while the
  same URLs without `>` return 200. `>` now ends a URL, as `<` already did.
  Because the This-stage URL failed to parse, SARIF's stage base URL was
  empty and schema-id, revision-collision and public-review-metadata
  silently did not run; they now run, and schema-id reports SARIF's real
  `$id` defect. On the CSAF draft the blockers go from 21 to 15 (the six
  404s), and conformance-structure, now able to fetch CSD03, reports three
  renumbered clauses instead of "previous stage unavailable". The bare-URL
  scan in uri-alias stops at `<` and `>` the same way. Pinned by
  `tests/test_cover_autolink_urls.py`.

- **pdf-cover**, the title-count assertion (A1): the template's Citation
  format block names the title (`Title. Edited by ...`), and when a layout
  fits the citation on page 1 (SARIF v2.2 CSD01, rendered with Typst) a
  correct cover reported "Document title appears 2 times". The count now
  skips an occurrence followed by "Edited by"; a duplicated title block still
  blocks. Pinned by `tests/test_pdf_cover_citation.py`. SARIF goes from 4
  blockers to 1, the real schema-id defect.

- **`--emit-manifest`**, `source.commit`: without `GITHUB_SHA` the emitter
  recorded `git rev-parse HEAD` from the stage directory, so a stage
  assembled inside another checkout (SARIF v2.2 CSD01, staged in the OASIS
  ops workspace) recorded that checkout's unrelated commit as the package's
  source. HEAD is now recorded only when that repository tracks every file
  the manifest lists and none of them differ from it; otherwise
  `source.commit` is empty. Tracking only some of them is not enough: the ops
  workspace commits a batch's text files and ignores its HTML, PDF and zip,
  so the stage looks committed and clean while HEAD does not hold the renders
  (found by the adversarial review). An empty commit is allowed by the
  schema, and the emitter says so on stderr. `GITHUB_SHA` still wins. Pinned
  by `tests/test_manifest_emitter.py`.

`oasis.rules.yaml`, kept in lockstep (nide):

- `OASIS-RESID-FILL-IN` takes the same expression, without `IGNORECASE`
  (the capital W at the start of a line is what separates the placeholder
  from a sentence) and with `(?m)` inline, so `^` means a line start whether
  the engine matches a block or a whole document. Everything it matches, the
  old rule matched, except a placeholder whose words are wrapped across lines
  or separated by more than one space, which the old rule missed. The test
  asserts the two expressions are identical.

## v1.13.2 - 2026-10-08

PATCH: a fix inside an existing check, no new criteria.

- **md-links**: the rule for a URL that runs into `.\` (a period, then a
  backslash line break) blocked any URL, so
  `Schema: <https://example.org/x/aggregator.json>.\` drew a BLOCKER although
  pandoc renders it with its href intact and the line break kept. Writing a
  dual link as `<https://...>`, as v1.13.1 advises, could therefore draw a
  BLOCKER at the end of a line. The rule now passes a URL that is closed
  before the period: one opened by `<` and closed by `>`, or opened by `(` and
  closed by `)` (an autolink, a link target, a URL in parentheses). A bare
  URL still blocks, and so does a URL whose `<` or `(` is never closed before
  `.\`, or whose only closing parenthesis pairs with one inside it
  (`(https://.../Foo_(bar).\`): pandoc swallows the period and backslash in
  each. An adversarial review of the first version of this fix, which
  exempted any URL after `<` or `(`, found ten such inputs; six are now
  tests. Each case was rendered with pandoc 3.8.2.1 first. Pinned by
  `tests/test_md_backslash_break.py`. Over the 12 corpus packages the findings
  are unchanged (272 before and after, offline); no corpus file has a line
  ending in `.\`, so the corpus does not exercise this rule.
- **md-links**, the same rule, the gaps left above: it matched only `http://`
  and `https://` in lower case and only a line ending in `.\` exactly, so it
  missed `HTTPS://`, `ftp://`, `mailto:` and `urn:` URLs, a space after the
  backslash, `<https://x.org/y.\>`, and a URL running into a bare `\`
  (`https://x.org/y\`), all of which pandoc reads into the href, losing the
  line break. It also blocked lines pandoc renders correctly:
  `"https://x.org/y".\`, `*https://x.org/y*.\`, a URL in link text such as
  `[https://x.org/y](https://x.org/y).\`, and a URL in an indented code
  block. The rule now reads a URL as pandoc 3.8.2.1's bare-URL reader does
  (its scheme list, in any letter case, and its rules for where a URL ends),
  skips URLs inside a closed `[...]` or link target, and counts autolinks
  that end in `\>`. Each case was rendered with pandoc first. Pinned by
  `tests/test_md_backslash_break.py`, now 63 cases.
- **All checks that read Markdown prose** (through `strip_code_blocks`): an
  indented code block (four spaces or a tab after a blank line) is now treated
  as code, as fenced blocks already were. Inside a list item, footnote,
  definition or multiline table, where pandoc reads such a line as a further
  paragraph, it is still read as prose. Over the 12 corpus packages the
  findings are unchanged (272 before and after, offline); the corpus has no
  indented code. On the OData v4.02 CSD02 Part 1 and Vocabularies v4.0 CSD03
  packages, 37 lines are now treated as code, every one of them inside a
  `<pre>` block in pandoc's output, and the findings are unchanged (54 and 32).
- **md-links** and **all checks that read Markdown prose**, a second pass on
  where code is: an indented code block inside a blockquote (after its `>`
  and one space), inside a list item (four spaces past the item's text
  column, so `- item` needs six and `1. item` seven), and straight after a
  heading or a `<div>` line was still read as prose, so a URL in it drew a
  false BLOCKER. These are now treated as code, as pandoc 3.8.2.1 renders
  them. A line indented less than an item's text after a blank line leaves
  the item, so `10.  item` followed by a four-space line is top-level code.
  md-links also skips URLs in HTML comments, in `<pre>`, `<script>`,
  `<style>` and `<textarea>` elements, and in a `$$` math block. Inline
  `$...$` math is not skipped: pandoc reads it within each list item, table
  cell and attribute, which a scan of the whole text cannot follow. Pinned by
  `tests/test_md_backslash_break.py`, now 113 cases. Over the 12 corpus
  packages the findings are unchanged (272 before and after); on the OData
  v4.02 Part 1, OData Vocabularies v4.0 and CSAF v2.1 CSD03 packages they
  are unchanged too (54, 32 and 38).

Documentation: apart from md-links above, no check changed, and the counts
stay at 181 conditions in 61 classes.
`harvest.py`'s report headings were reworded, three class summaries in
`CHECKS.md` name the v1.13 conditions, and three conformance-structure
condition descriptions say that quotes and dashes are folded.

- **docs/WORKED-EXAMPLES.md** (new): seven findings from CSAF v2.0 and v2.1 and
  from DMLex, each with the message, what it meant and the fix at source.
- **Corrections found by reading every guide against the code**: the
  operational count in the TC guide (83, not 73); the severity pub-check
  reports, now stated on every entry of `AUTHORITIES.md` beside the
  criterion's; every cause of exit 2; the DMLex contents counts (171
  published entries, 133 unnumbered in the first renders); `render.sh` exit
  codes and its four-pass limit on contents numbering; the conversion leaving a refused `.md` on
  disk; the step 2 code-block and time-limit behaviour in `TRANSFORMS.md`;
  the nine workflows; the test dependencies CI installs; flags and tools no
  README described (`annotate.py`, `--context`, `--dpi`, `--plant`,
  `--images-prefix`, `advance_stage.py --allow-dirty`, `--out`, `--formats`).
- **docbook-markdown/action.yml** pinned v1.11.1 and pointed at a guide that
  does not exist. Both are fixed, and the file is now in the pin test.
- **New tests**: `tests/test_doc_links.py` (every relative link in the guides,
  and every `docs/*.md` a workflow or action names, resolves);
  `tests/test_authorities.py` pins the operational count and each catalog
  entry's tool severity against the registry.

## v1.13.1 - 2026-10-05

PATCH: fixes inside two existing checks, no new criteria.

- **md-links**: the dual-link warning (`[url](url)`) said "prefer a bare URL
  (autolinked)". A bare URL is not a link in the PDF, so following that advice
  lost the link. It now recommends the angle-bracket autolink `<https://...>`,
  which renders as a link in both the HTML and the PDF and which the check
  already accepts. Raised by the CSAF editor on oasis-tcs/csaf PR #1635.
  Pinned by `tests/test_md_dual_link.py`.
- **conformance-structure**: the stage-to-stage clause comparison folds curly
  quotes, apostrophes and Unicode dashes to ASCII before comparing profile
  names and clause text. oasis-tcs/csaf PR #1638 straightened the quotes
  around "CSAF Converter" in one profile sentence, and clauses 9.1.4 to 9.1.9
  were each reported as removed. On the CSAF branch head 73614d6, staged as
  csd04, the six false warnings go (11 warnings to 5) and nothing else
  changes. A real removal, or a real wording change at CS to OS, is still
  reported. Pinned by `tests/test_conformance_typography.py`.

## v1.13.0 - 2026-09-30

MINOR: from a re-audit of the published CSAF v2.1 CSD03 package. Three new
conditions (181 checks in 61 classes), and five fixes to existing ones: the
package drew 96 BLOCKERs and 3 WARNs it should not have, and missed a broken
link and five leaked table captions.

### New conditions

- **html-anchors**: a link whose href is a cross-reference id written without
  its `#` (CSAF: `href="tab:tlp-labels-across-csaf-versions"`). An href is
  one when it begins with a pandoc-crossref prefix (`tab:`, `tbl:`, `fig:`,
  `sec:`, `eq:`, `lst:`, whatever follows, so `tab:x#y` too), or when it is
  itself an id of the same document, set or leaked as `{#id}` text. Any other
  scheme passes: `did:`, `isbn:`, `hdl:`, `ark:`, `cpe:`, `x-...:`, `urn:`,
  `tel:`, `doi:`, and a relative path such as `ns:element.html`. BLOCKER on
  the Markdown track and WARN on DOCX-native, the same as an unresolved
  fragment, because the failure is the same: the link goes nowhere.
- **html-residue**: a pandoc attribute block (`{#id}`, `{#id .class}`)
  printed as the end of a block's visible text in the HTML, as in a leaked
  caption `Table: ...{#id}`. CSAF prints five such table captions, and the
  ids they carried are missing. Caption words alone ("Figure: see below", a
  cell reading "Table: users"), `{{#each}}`, a URI template such as
  `/files{#path}`, and text in `<code>`, `<pre>`, `<kbd>`, `<samp>` or
  `<var>` pass. BLOCKER, like the other pandoc and pipeline residue in this
  class.
- **fence-collapse**: one WARN listing the fences whose info string carries
  trailing text but which the published HTML shows as code blocks (next item).

### Fixed

- **fence-collapse** no longer blocks a fence the HTML shows rendered. Pandoc's
  gfm and commonmark readers render ```` ```yaml <!--json-path(...)--> ```` as a
  code block; its default markdown reader, which the OASIS pipeline's step 1
  runs, collapses it to inline code. The check now looks at the HTML's `<pre>`
  blocks (the comparison html-code-sync makes). A flagged block the HTML
  shows rendered is reported in the one portability WARN. A flagged block the
  HTML does not show as code, or a package with no HTML, is still a BLOCKER.
  CSAF v2.1 csd03: 96 BLOCKERs become 1 WARN.
- **pdf-toc-pages** ignores invisible format characters (U+2060 WORD JOINER,
  U+200B, U+FEFF) and reads other spaces (U+00A0) as spaces. Typst prints a
  WORD JOINER before every contents page number, so all 59 entries read as
  unnumbered. CSAF v2.1 csd03 now reads 55 numbered entries (the 4 extra
  were body headings, counted as contents because their titles did not match)
  and passes.
- **conformance-structure**: a profile named in a sentence directly under its
  clause heading ("A file satisfies the "X" conformance profile if it:") now
  begins at that heading. Each clause was credited to the profile before it,
  so the last profile was always reported empty (CSAF v2.1 csd01 and csd03).
  A "clause removed" WARN on CSAF v2.0 cs02 and csd02 now names the right
  clause (9.1.10, not 9.1.14). Only a sentence that says what satisfies a
  profile moves: a remark such as "An implementation conformant to this
  Profile MAY vary the ..." under a numbered heading keeps its old scope
  (KMIP cs-profile, PKCS #11 profiles). A negated sentence ("A Library does
  not satisfy the "X" conformance profile if ...") no longer begins a
  profile at all: OpenEoX eox-core csd01 printed one per Library profile, so
  those profiles read as empty.
- **public-review-metadata**: when the review itself cannot be confirmed, the
  INFO note states whether the companion file is present in the live stage
  directory. It said the file "must be present" while the file was there.
- **front-matter**: a URL ends at the `>` of a Markdown autolink. Messages
  printed a stray `>` after every URL, and a URL cited as `<url>` in the
  References did not match the same URL cited in Related work, which the
  check exempts. CSAF v2.1 csd03 and three CSAF v2.0 packages each lose one
  such WARN.
- **Pipeline, step 2, code blocks**: a multi-line code block prints as one
  block. The OASIS Markdown stylesheet sets `pre {display: inline}`, so with
  the print styles' border and padding each line of a `<pre>` printed in its
  own box (447 of 667 multi-line blocks in the CSAF v2.1 CSD03 PDF, in Chrome
  and in wkhtmltopdf). `PdfPreprocessor` now prints `<pre>` as a block, and
  no longer frames the `<code>` inside it or pandoc's `div.sourceCode`
  wrapper, which printed a frame inside a frame. Inline `<code>` is
  unchanged. publisher-toolkit carried these rules as a local override.
- **Pipeline, step 2, timeouts**: every external tool the PDF step runs has a
  time limit: poppler's `pdfinfo` and `pdftotext` in `toc_pages.py` (300 s),
  and wkhtmltopdf and pandoc through `PipelineStep._run_subprocess` (1800 s,
  the `subprocess_timeout` attribute). A tool that never exited held the step
  until the job was killed. The shared helper `base.run_tool` runs the tool
  in its own process group, stops the group at the limit, and raises
  `ToolTimeout` (a `subprocess.TimeoutExpired`) naming the tool and the
  limit. A timed-out poppler tool leaves the contents unnumbered, as a
  failed one does; `toc_pages.py` run as a script exits 1 with the message.

The criterion-to-clause map is regenerated: the new html-anchors condition
answers to AC-CONTENT-06 (cross-references internally consistent), the other
two are operational. 98 of the 181 conditions trace to written policy.

## v1.12.0 - 2026-09-28

MINOR: every step of the conversion guide runs as one GitHub workflow a TC
copies, and the guide shows it with screenshots of a real run.

- **`.github/workflows/convert-and-verify.yml`** (new, reusable): convert
  from DocBook and fail if the committed Markdown is stale; render the HTML
  and PDF; verify both against the published originals; run the OASIS
  publication checks; build the page pairs for a review. The HTML and PDF
  verdicts appear as one-line notices on the run's page. Uploads the rendered
  package with its reports, the page pairs and the review key.
- **`examples/converting-workflow.yml`** (new): the file a TC copies, with the
  lines to edit marked. MColetta-OASIS/lexidma runs it for DMLex v1.0 OS and
  v1.1 WD01.
- **`verify/annotate.py`** (new): a verifier's JSON report as a GitHub notice
  or error.
- **`docs/CONVERT-AND-VERIFY.md`** (new): setting the workflow up in GitHub,
  illustrated from a real DMLex run. It and `docs/MARKDOWN-EDITION.md` link
  to each other: the `docbook-markdown` action (v1.11.0) produces a Markdown
  edition; this workflow also checks the PDF, runs the publication checks and
  prepares the page review.
- **Wording**: the guides, examples, action and workflow say "the OASIS
  publication checks" instead of "gate". The action's last step is now
  named "Enforce the check result".
- **Fix**: `render/review_pairs.py make` creates the folder for the key.

### Documentation

- **docs/MARKDOWN-EDITION.md** replaces docs/CONVERTING.md. It presents the
  Markdown edition as one more output of a DocBook specification, produced by
  the `docbook-markdown` action in one workflow step, with annotated
  screenshots of a real run (MColetta-OASIS/lexidma, DMLex). About 900 words
  instead of 2,544. The maintainer traps are in the converter README, and the
  verifier, renderer, page-review and advance-stage detail in their own
  READMEs. README, ADOPTING, TRANSFORMS and the component READMEs link to it.

## v1.11.1 - 2026-09-28

PATCH: the docbook-markdown action shows its result on the run page and uploads with a current Node.

### Fixed

- **docbook-markdown** posts its result as an annotation (a notice on PASS or
  when unchecked, an error on FAIL), so the run page shows it to every
  visitor; the job summary is not shown to a visitor who is not signed in.
  Its upload step moves to `actions/upload-artifact@v7`: v4 targets the
  deprecated Node.js 20 and put a warning on every run.

## v1.11.0 - 2026-09-28

MINOR: the `docbook-markdown` action. A TC produces the Markdown edition of
its DocBook specification with one workflow step.

### Added

- **`docbook-markdown` action** (`OASIS-Docs/publication-assurance/docbook-markdown@v1.11.0`).
  It installs its tools, converts the DocBook source with the named profile
  (a shipped one, or a profile directory in the TC repository), checks the
  result word for word against the published HTML when one is given, renders
  HTML and PDF through the pipeline, writes a job summary and uploads one
  artifact. Outputs `markdown`, `verification` (PASS, FAIL, skipped) and
  `package`. `examples/docbook-markdown-workflow.yml` is the copy-paste
  workflow. CI runs the action end to end on the DMLex DocBook source.
- Its first CI run found two faults, both fixed before release: rendering
  needed `requests` (the action installed only BeautifulSoup), and under the
  runner's `bash -e -o pipefail` a failed check left the step before
  recording its outputs. `tests/test_docbook_markdown_action.py` now runs the
  step with the runner's own flags.

## v1.10.1 - 2026-09-27

PATCH: `verify_pdf.py` allow rules no longer depend on how a pdftotext
version splits a line.

- An allow rule now also matches up to four differences within 12 tokens of
  each other, joined. Where DMLex's published PDF prints the "Example A.64.
  RDF" caption on a line of code, poppler 26 read it whole and Ubuntu's
  poppler split it around a word of the code. v1.10.0 passed on the first
  and failed in the lexidma workflow on the second. Differences that are far
  apart still count as separate.
- `tests/test_render.py` now runs `verify_pdf.py` on the rendered DMLex PDF
  against the live published PDF, so this repository's CI checks the DMLex
  rules with Ubuntu's pdftotext before a release.

## v1.10.0 - 2026-09-27

MINOR: the rendered PDF is verified word for word against the published PDF,
and the page review is a task a reviewer cannot pass without looking.

The first DMLex renders printed their contents with no page numbers. Every
HTML check passed them, because an HTML contents list has no page numbers. A
side-by-side review of the contents page passed them too. Turning the PDF
comparison on DMLex found three more faults the HTML checks could not see.

- **verify/verify_pdf.py** (new): the rendered PDF against the published PDF,
  every page, with `verify_md.py`'s allow files. A contents entry's page
  number is read as a placeholder, so an entry numbered on one side only is
  a difference. The running footer is compared with its version, date and
  year, and every rendered page must carry one. Line wrapping (a hyphen that
  ends a line between letters), a block moved unchanged, bullets and
  ligatures are counted, not reported; a `region` rule declares a stretch,
  such as a regenerated diagram, compared as characters in any order.
  Against the 24 September DMLex render it reports all 133 unnumbered
  contents entries. The adversarial review broke the first version: swapped
  numbers, a moved "NOT", a lost minus sign and a footer with the wrong
  version all passed. Each is now a test.
- **verify/verify_md.py**:
  - it now compares each ordered list's numbering (`1`, `a`, `i`) and the
    contents, entry by entry;
  - it reads the Markdown with the pipeline's reader
    (`markdown+autolink_bare_uris-implicit_figures`) rather than GFM, so it
    verifies what OASIS would publish.
- **Converter**:
  - nested ordered lists are numbered as the DocBook stylesheet numbers them
    (`1.`, `a.`, `i.`, `A.`, `I.`), with an explicit `numeration` honoured.
    DMLex section 2 was printed `1.`, `2.`, `3.` where the standard has `a.`,
    `b.`, `c.`, and its text refers to "point c. above";
  - the contents list an appendix one level deeper, as the stylesheet does.
    DMLex's first edition dropped the 38 A.2.2.x and F.1.2.x entries;
  - a list inside an explicitly numbered list takes the style after its
    parent's, as the stylesheet's `list.numeration` does, not one set by
    depth.
- **Pipeline, contents numbering** (`toc_pages.py`): a wrapped entry ends its
  last line with the page number, as a published OASIS PDF does. It used to
  print on the first line, with the leader running along the second to
  nothing. The same markup prints this way in Chrome and wkhtmltopdf.
- **render/review_pairs.py** (new): pairs each sampled rendered page with the
  published page that shares its words, and plants one fault: an erased
  footer, band of text, or contents page numbers. The brief makes the
  reviewer copy lines before judging. The grader looks every copied line up
  in its page's text, and accepts the review only when the planted fault is
  named for what it is. On DMLex:
  - Haiku copied lines that are not on the page for 21 of 36 pairs and missed the fault;
  - Sonnet named the fault and the `csd04.xml` heading defect, and was
    accepted after re-running 5 pairs.

  Evidence is a distinct line of eight or more letters and digits that is
  not on most pages; the first grader accepted "1", "2", "3" and footer
  text, and credited a word written about every pair as naming the fault.
  The adversarial review found both.
- **Gate**:
  - `content-labels` reads a heading's label before any anchor that follows
    it (`... (Informative) <a id='x'></a>`). The DMLex edition drew eight
    false "unlabelled appendix" notes and one false Examples warning;
  - `pdf-toc-pages` reads a contents entry that is a bare appendix letter
    (`A Informative material ...`), as FOP prints it.
- **DMLex profile**: `allow-pdf.json`, the accepted PDF differences. It
  records defects of the published PDF itself: `#` printed for `ň` and `ō`
  (15 times), and four example captions (A.63, A.64, A.87, A.88) printed on
  a line of their code where a page break splits the example. The UML
  diagram is a declared region.

## v1.9.2 - 2026-09-27

PATCH: step 2 fixes found when publisher-toolkit adopted this PDF step (proposal 009).

- **Pipeline, step 2** (found by the adversarial pass on publisher-toolkit's
  adoption of this step, proposal 009):
  - the PDF preprocessor crashed on every VIRTIO spec with
    beautifulsoup4 4.11.1, which serialises recursively and which
    `requirements.txt` pinned; the pin is now 4.13.4, and the preprocessor
    raises Python's recursion limit around serialisation for older versions;
  - the footer date is read from the cover only (up to the table of
    contents), with line breaks inside the date read as spaces and a cover
    heading that starts with a date ("1 August 2025 draft") accepted: KMIP
    profiles v3.0 csprd01 printed a revision-history "04 May 2020" on every
    page;
  - `fallback_date` (`--fallback-date`) prints the caller's publication date
    when the document has none, and gives the copyright year when there is no
    notice;
  - the copyright notice is read as text, so markup inside it (VIRTIO) no
    longer hides the year;
  - the footer is set in the OASIS stylesheet's font (LiberationSans, Arial),
    not Times, which the gate's pdf-fonts check reported as undeclared;
  - a contents entry whose heading wraps over several lines is found.
  Tests in `tests/test_pdf_command.py`.

## v1.9.1 - 2026-09-27

PATCH: advance_stage.py fixes found by the v1.9.0 end-to-end run, and `PdfRenderer.track()`.

- **advance_stage.py**: a committed source given by a relative path from
  another directory was refused as "not committed", because git ran in the
  file's directory with the path as given; and `--write --out DIR` crashed
  when DIR did not exist. Both found by the v1.9.0 end-to-end run (JOB-011).
  An adversarial pass on the fix then found the clean-source check fooled by
  a symlink to a changed file and by `assume-unchanged`, and `--write`
  writing through a dangling link: the source is now resolved through links
  and its bytes compared with the committed blob, a target that exists even
  as a dangling link is refused, and an `--out` that cannot be created is a
  `REFUSED:` line, not a traceback.
  `tests/test_advance_stage.py::test_a_committed_source_given_by_a_relative_path_from_elsewhere_is_clean`,
  `tests/test_advance_stage.py::test_write_creates_the_out_directory`.
- **Pipeline, step 2**: `PdfRenderer.track()` gives the work product's track
  on its own, for renderers that build the footer themselves
  (publisher-toolkit's Chrome step, proposal 009). No change to the footer.

## v1.9.0 - 2026-09-27

MINOR: two new check classes (html-code-sync, pdf-toc-pages) and a Working Draft
condition in stage-name, 173 to 178 conditions and 59 to 61 classes, learned from the
DMLex Markdown edition; the tooling that moves a published specification to Markdown
and proves it matches (verify, converters, render, advance_stage); step 1 keeps tabs;
step 2 prints the published footer and numbered contents; harvest learns from every run.

- **verify/verify_md.py** (proposal 011): checks a Markdown edition of a
  specification against its published HTML, a file or a URL, word for word,
  with headings, code blocks, list and table shape, anchors and images. Lifted
  from the DMLex Markdown edition (MColetta-OASIS/lexidma) and hardened after
  review: an empty document no longer passes, an allow rule accepts one
  difference unless it gives a `count` (and optionally a `context`), a rule
  without a reason is refused, a rule that accepted nothing fails (a moved
  paragraph cannot silently vanish), a table flattened into paragraphs or a
  word moved to another row fails, images are compared as rendered and in
  order, external link targets and struck-through or hidden text are
  checked, the contents strip removes only the contents, the charset comes
  from the server, the page or the HTML default, pandoc 3.x is required and
  recorded, and every difference prints in full. The DMLex allow rules are
  the first profile, `converters/docbook-to-markdown/profiles/dmlex/allow.json`.
  `tests/test_verify_md.py` runs it on the DMLex v1.0 OS edition against a
  snapshot of the published page (0 unexplained differences in 61,260 words)
  and against the live page, and fails altered copies.
- New tool `pub-check/advance_stage.py` (proposal 005): cuts the next stage
  of an OASIS Markdown spec. It rewrites the title version, the stage line
  and date, the This/Previous/Latest stage blocks, the citation (regenerated
  from its fields), every URL under the old stage path and the Notices
  copyright years, with a count asserted for each. It is a dry run unless
  `--write` is given, never overwrites, and refuses rather than guesses (its
  refusal rules are in `pub-check/README.md`). On the full DMLex v1.0 OS
  source (lexidma 83827ff), cutting v1.1 wd01 reproduces the hand-cut
  edition except for its two copyright years, which the tool updates and
  the hand cut missed, and its two `.pdf.pdf` typo fixes, which are content
  edits. Cutting CSAF v2.0 cs01 to cs02 reproduces the published cs02's
  This, Previous and Latest stage blocks exactly. An independent verification
  found a Previous stage block that dropped the `.md (Authoritative)` line, a
  cut that reused an existing stage, and refusals of legitimate CSAF and OData
  front matter. Each is now a test. A second round found OData cuts that
  left stale references to the old stage (a wrapped URL, a file name in a
  code sample, a sibling work product's path): anything outside the Previous
  stage block that still names the source's stage is now listed and refused
  unless `--leave-stale` is given. Multi-part specs with files in a stage
  subdirectory are refused. Pinned by `tests/test_advance_stage.py`. No check
  added.
- **converters/docbook-to-markdown/** (proposal 011): `build.sh` and
  `docbook2md.py` convert an OASIS DocBook specification to the OASIS Markdown
  template and verify it. What is specific to one specification sits in a
  profile (`profiles/<spec>/profile.json`: root file, entities, output name,
  key-word case, figure dpi, fence languages, prebuild, allow rules); DMLex is
  the first. The source tree is only read. After review the converter drops
  elements whose `condition` excludes `oasis`, as the stylesheet does, and
  stops on an element it does not handle (a table, for one) instead of
  flattening it. `tests/test_docbook_to_markdown.py` converts oasis-tcs/lexidma
  at e3c0626 and requires lexidma's committed `dmlex-v1.0-os.md` byte for byte.

- **render/** (proposal 011): `render.sh` renders one Markdown specification
  through the pipeline's step 1 and step 2's print styles, prints the PDF in
  headless Chrome, stages the package at its `docs.oasis-open.org` path and
  gates it. The PDF footer is the one published OASIS PDFs carry, read from
  the document by `footer.py`: name and track (Non-Standards Track for
  Committee and Project Notes), the Notices copyright line, the document's
  date, the page. The pipeline's step 2 prints the render date, the file name
  with `.html`, no track line and a running title header (proposal 012).
  `.github/src/pipeline/toc_pages.py` numbers the table of contents from the printed pages, with
  dot leaders, and the PDF is printed again until no number moves: the
  published DMLex PDF numbers its contents and the first render did not.
  `compare.mjs` captures named anchors of the published and rendered pages
  side by side and fails on an anchor that is missing or not rendered.
  `tests/test_render.py` renders DMLex v1.0 OS and checks the footer, every
  contents number against the page its heading prints on, the gate's PDF
  checks and the comparison.
- **Pipeline, step 1** (proposal 011): pandoc now runs with `--preserve-tabs`.
  Without it, step 1 expanded the tabs in 9 of the 316 code blocks of DMLex
  v1.0 OS, so the HTML it published no longer carried the standard's bytes.
  Found by verifying step 1's own output against the published page.
- **verify_md.py `--rendered`**: verifies the HTML the pipeline actually
  renders (step 1's output) instead of reading the Markdown with pandoc's GFM
  reader, since step 1 reads with pandoc's `markdown` reader and applies its
  own transforms. Links into the document's own stage, which step 1 makes
  relative, are read against its This stage URL. `--allow` may be given more
  than once, and an `image` rule accepts a changed image source. An ellipsis
  counts as its three dots (typography, like curly quotes), and a custom tag
  such as step 1's `<h1big>` is no longer read as an `<h1>` (it swallowed the
  cover). The DMLex profile's `allow-rendered.json` holds the one step 1
  difference: the logo served from `images/`.
  `tests/test_step1_fidelity.py` runs step 1 on DMLex and verifies its HTML.
- **Two new check classes, four conditions**, learned from the DMLex Markdown
  edition (proposal 011). The gate had passed both defects.
  - **html-code-sync**: every fenced code block of the Markdown source must be
    published in the HTML unchanged. BLOCKER when a block is missing or its
    characters differ; WARN when its tabs were only expanded to spaces. The
    DMLex render made before the step 1 fix draws 9 WARNs; every CSAF corpus
    package matches its Markdown exactly. Swept over the 152 Markdown and HTML
    pairs on the TC Administration workspace, it raises BLOCKERs on two
    published documents only: DPS prov-meta v1.0 csd01 (28 YAML blocks
    collapsed to inline text by fences with trailing text) and NIEM Model v6.0
    OS, whose published HTML lacks the six XML examples its published
    Markdown carries.
  - **pdf-toc-pages**: a PDF's table of contents gives page numbers (WARN when
    fewer than half its entries have one), and the pages are right (WARN when
    more than 3 of the first 12 numbered entries point at a page the heading is
    not on, after the page-label offset most entries agree on). It reads
    Word line-number columns, spaced LaTeX dot leaders and wrapped entries.
    The CSAF v2.1 csd01 corpus PDF (Markdown pipeline, no numbers) warns; the
    CSAF-CVRF v1.2 cs01 PDF (Word, numbered) does not. Over 455 OASIS PDFs it
    warns on 42: 34 contents lists with no page numbers (NIEMOpen,
    LegalDocML part 2), 7 redline diff PDFs and one stale Word contents list
    (ECF v5.01 errata01 csd01).
  - Both are operational rules (no clause in the pinned corpus), recorded in
    the crosswalk. 178 individual checks in 61 classes; 97 policy-grounded.
    `tests/test_html_code_sync.py`, `tests/test_pdf_toc_pages.py`.
- **harvest/harvest.py** (proposal 013): learns from every gate run. It reads
  validation reports, publication audits and adjudications, re-runs the
  current gate on each recorded package still on disk, and proposes what to
  change: checks to narrow (adjudicated false positives), new checks (defects
  found by hand that no check names), classes that fire nearly everywhere or
  never. It changes nothing; `--proposals` writes speculative drafts. Its
  first run found two OData v4.02 csd02 false positives still raised, both
  fixed here:
  - **template**: a Conformance heading with an anchor inside it
    (`# <a id="Conformance" ...>17 Conformance</a>`) is a Conformance section.
  - **filenames**: a multi-part work product's part stem
    (`odata-v4.02-csd02-part1-protocol`, Naming Directives v1.7
    `[stage][rev]-[partNumber]-[partName]`) no longer has to end in the stage.
  `tests/test_harvest.py`, `tests/test_odata_adjudications.py`.
- **Pipeline, step 2** (proposal 012): the PDF footer is the one published
  OASIS PDFs carry, built from the document: its name (no `.html`), the
  copyright line with "Standards Track Work Product" (Non-Standards Track for
  Committee and Project Notes) beneath it, the document's own date and the
  page. Before, wkhtmltopdf printed the file name with `.html`, `[date]` (the
  day of the render), no track line and the title as a running header on every
  page, the cover included. Step 2 also numbers the table of contents from the
  printed pages (`.github/src/pipeline/toc_pages.py`, shared with
  `render/render.sh`). It reads the contents list right after its heading,
  whatever wrapper stands between them (NIEM's `<nav>`, OData's
  `<details>`, a comment), as list items or `<br/>`-separated lines (CSAF),
  and takes pages from the PDF's named destinations or, for wkhtmltopdf,
  from the line each heading is printed on. Numbers that cannot be read or
  do not settle are not shipped: the PDF is printed unnumbered and the gate
  reports it. Checked with wkhtmltopdf 0.12.6 on CSAF v2.0 OS and v2.1
  csd01, NIEM NDR v6.0 OS, ACAL core v1.0 csd01 and OData CSDL JSON v4.02
  csd02: every contents list numbered, the gate's sample of 20 pages right
  on each. `tests/test_pdf_command.py`,
  `tests/test_step2_script.py`, and in the pdf-render job
  `tests/test_pdf_type_scale.py` checks the footer, the absent header and the
  numbered contents on a real CSAF render.
- Release process: a `move-v1` workflow moves the floating `v1` tag to each v1.x.y
  release when it is published (it sat at v1.4.0 for four releases), with a manual
  dispatch to point it at a named release. The adoption guide's `@v1` row now says so.

## v1.8.0 - 2026-09-26

MINOR: five package-identity conditions in `filenames` and `stage-name` (errata stem, a
second package or a zip named for another document, os01, upper-case stage directories).

- **Package identity**: five naming gaps that passed with no finding.
  - **filenames**: a package filed under an `errataNN` directory must carry
    that Errata in its stem (`...-errata01-os`); a plain `csaf-v2.0-os`
    package under `errata01/os` is now a BLOCKER.
  - **filenames**: a second document identifier in one stage directory (a
    different WP-abbrev, version, Errata or stage), or a package zip whose
    name is itself a different document identifier, joins "Delivery items
    do not share one basename". Only one package was graded before. A
    comment-resolution log or public-review metadata file naming an earlier
    stage is not a second package, an `errataNN` token is read as the stage
    only when nothing follows it (so `...-errata01-csd01_fixed` is not
    re-read as a stage-`errata01` document), and a zip name that is no document
    identifier (`package.zip`, a browser's `name (1).zip`, a version root's
    `kmip-spec-v3.0.zip`) is not compared.
  - The cover URL's WP-abbrev directory is deliberately not compared with
    the filename: published KMIP v1.x packages are `kmip-spec-v1.4-os.*`
    under `.../kmip/spec/v1.4/os/`, so that rule put 381 false BLOCKERs on
    them.
  - **stage-name**: `os01` is refused ("The os stage abbreviation is never
    used with a revision number", naming-directives.txt 5.2), and an
    upper-case stage or Errata directory (`CSD01`, `Errata01`) is refused
    with its lower-case form named. title-version reads an upper-case
    Errata parent's number, so the title is not blamed for the directory.
  - No finding changes on any stage directory, version root or zip in
    `examples/`. Across 870 local targets (examples/ plus the kmip,
    pkcs11-docs, legaldocml, legalxml-courtfiling, niemopen, virtio and dps
    trees) no exit code changes; three targets gain the one-basename
    BLOCKER, each a real second identifier (`niem-ndr-v6.0-os` beside
    `ndr-v6.0-os` in the stage directory and in its zip, and a zip named
    `akn-core-...` holding `legaldocml-akn-core-...`), and each already had
    other BLOCKERs.
- **title-oasis-prefix** tag-stripped the already entity-decoded `<title>`,
  so a title such as `OASIS Foo &lt;Bar&gt; Version 2.0` lost `<Bar>`, matched
  no heading, and its OASIS prefix went unreported.

## v1.7.0 - 2026-09-25

MINOR: report-only runs with the new `fail-on-blockers` action input, and
package zips checked under their publication path.

### Added

- **`fail-on-blockers`** action input (default `true`). `false` runs the gate
  report-only: blockers are reported, written and published as before, a
  `::warning` gives the count, and the step passes. An unreadable target
  (exit code 2) still fails. Before this a TC could only add
  `continue-on-error`, which passed the job but left the step failed, and a
  draft whose only blockers were inherited and awaiting a TC decision (DMLex
  v1.1 wd01) turned every run red. The `exit-code`, `blockers` and `warnings`
  outputs are unchanged. Pinned by `tests/test_action_fail_on_blockers.py`.

### Fixed

- **Package zips** were checked from the temporary extraction directory, so
  every path-derived check read the stage as `pub_check_xxxx` and the
  version as the temp directory's parent (`T` on macOS): 31 or 32 false
  findings per CSAF zip. A flat zip is now placed under its publication path
  (`csaf-v2.0-errata01-os.zip` becomes `csaf/v2.0/errata01/os`). The path
  comes from the delivery item's stem, preferring a stem with nothing after
  its stage token over auxiliary stems (`...-cs02-to-os-redline`,
  `...-csd01-comments`), even when the zip is named for one, then from the
  zip name. A zip whose own folders
  carry a `vN.N` path is left where it is, so a zip name contradicting its
  contents cannot hide a filenames mismatch. A subfolder keeps its own name,
  without repeating the WP-abbrev (`csaf/os/` in `csaf-v2.0-errata01-os.zip`
  checks as `csaf/v2.0/errata01/os`). A flat zip whose names give no layout
  is checked under its own name, so messages name the zip, not the temp
  directory; a stage subfolder in such a zip keeps its own name. Path segments are limited to `[A-Za-z0-9._-]`, the move is
  confined to the sandbox, and zip entries are refused when they escape the
  extraction subdirectory.
- **parse_stage** read a version root (`csaf/v2.0`, holding the
  Latest-stage copies) with its TC directory as the version, so
  version-naming, title-version and front-matter reported "package is
  'csaf'". A target that is itself a `vN.N` directory is now its own
  version. stage-name still refuses it as a stage.
- **stage-name** now refuses a malformed Errata directory by name
  (`Errata directory 'errata1' is missing its two-digit number`), and a
  stage token with the wrong digit count (`csd1`) gets the two-digit message
  instead of "not a recognized stage token". title-version no longer blames
  the title for the directory's malformed number; it still requires the
  title to cite the same Errata.
- **title-oasis-prefix** tag-stripped the already entity-decoded `<title>`,
  so a title such as `OASIS Foo &lt;Bar&gt; Version 2.0` lost `<Bar>`,
  matched no heading, and its OASIS prefix went unreported.

Corpus effect (`PUB_CHECK_OFFLINE=1`, every stage directory, version root
and package zip in `examples/`): stage directories are unchanged. The CSAF
and CVRF version roots lose their "package is 'csaf'" findings (2, 18 and
24; `csaf/v2.1` gains two correct "package is v2.1" WARNs) and still exit 1
on stage-name. The twelve zips lose 8 (CVRF) or 31 to 32 (CSAF) temp-path
findings and gain what the matching stage directory reports; five CSAF zips
go from exit 1 to exit 0.

## v1.6.0 - 2026-09-25

MINOR: the Validation Report as a PDF, published with the Markdown and HTML
to a `pubcheck-reports` branch and linked by full URL from the job summary;
check classes that were not evaluated read NA; a clear error for an
unreadable target; title-version resolves `<h1big>` cover titles; and the
adoption guide, `docs/ADOPTING.md`.

- Action: the full Validation Report is also written as
  `pubcheck-validation.pdf`, exposed as the new output
  `report-validation-pdf`. `validation_report.py --pdf` prints the HTML report
  with headless Chrome over the DevTools pipe (standard library only): A4
  landscape, 1.27cm margins, light theme regardless of the system colour
  scheme, header rows repeated on every page, rows kept whole where they fit,
  long observed values wrapped and never cut, PASS/WARN/BLOCKER/NA colours
  kept, and a footer with the report title and Page X of Y. With no Chrome or
  Chromium available the PDF is skipped with a warning; the exit-code
  contract and the existing outputs are unchanged. A browser that does not
  answer within 120 seconds (`PUBCHECK_PDF_TIMEOUT` overrides) is ended with
  every process it started, and the PDF is skipped the same way.
- Action: report links a workflow user finds at once. After the gate, the
  new `pub-check/publish_report.py` commits the run's PDF, Markdown, HTML,
  JSON and text to the `publish-branch` input's branch (default
  `pubcheck-reports`, an orphan created on first use; `''` turns it off)
  under `<ref>/<slug>/`, rebuilds a root `index.html`, and retries with
  random backoff when concurrent matrix jobs race. The step summary opens
  with a labelled block of full https://github.com links (PDF, Markdown,
  folder, the PDF pinned to the report commit, and the HTML as a rendered
  page when GitHub Pages serves the branch, else its source view with how to
  turn Pages on), a `::notice` titled "Validation report" carries the first
  link, and new outputs `report-url-pdf`, `report-url-md`, `report-url-html`,
  `report-url-folder`, `report-url-pdf-pinned` and `report-publish-note`
  expose them. A fork pull request, a read-only token or publishing turned
  off never fails the gate: the summary states the reason and links the run
  page. New input `publish-token` (default `github.token`). The example
  workflows now grant `contents: write`.
- CI: a `publish` job runs the action with `contents: write`, requests every
  stated URL without a token and requires HTTP 200, and reads the published
  PDF back from raw.githubusercontent.com to check all check classes are in
  its text layer; the `action` job runs with publishing off and checks the
  stated reason.
- The HTML report's dark colour scheme now applies on screen only, so a
  printed copy is always light.
- CI: `tests/test_validation_report_pdf.py` reads the PDF's text layer and
  requires every check class from `--list-checks` and every condition cell.
  The test job and the action job run it with `REQUIRE_CHROME=1`, so a
  missing browser fails there instead of skipping, and the action job also
  checks the `report-validation-pdf` output.

### Added

- Documentation: `docs/ADOPTING.md`, the adoption guide for a TC bringing
  the gate into its own repository: a three-step quick start, how to read
  the Validation Report and who owns each kind of blocker, and a reference
  by task (inputs and outputs, Markdown rendering before the gate, report-only
  runs, several documents, fork pull requests, pinning, local runs,
  troubleshooting). The README quick start points to it. The example
  workflows pin `@v1.5.0`; the floating `v1` tag predates v1.4.0.
  `tests/test_guide_pins_latest_release.py` fails when a release is cut
  until every documented pin names it.

### Fixed

- Action: text a run supplies (`summary-title`, the target, finding text,
  the publish note) is shown literally in the step summary and the Markdown
  report. HTML becomes entities, Markdown emphasis, code, link and
  strikethrough markers are escaped, `$`, `@` and `#` are wrapped so GitHub
  makes no math, mention or issue link of them, `://` and `www.` are broken
  so no bare URL is linked, and code spans and the findings fence outlast
  any backtick run inside them. The report-links heading had put the title in
  unescaped.
- **title-version** evaluated nothing on any CSAF package. It confirms the
  `<title>` text against exactly one title heading, and counted only `<h1>`;
  the CSAF markdown template renders its cover title in `<h1big>`, the
  cover-title element the OASIS markdown stylesheet defines. The count was
  zero on all ten CSAF stage directories in `examples/`, and each run reported
  "Not evaluated: blocked by an upstream html-residue defect" while
  html-residue had raised nothing. title-version and html-residue's D1
  duplicate-title finding now share one count over `<h1>` and `<h1big>`.
  title-version blames html-residue only when D1 has fired (more than one
  heading); when no heading carries the title it says so instead.
  The shared count decodes entities in the heading text as the `<title>`
  text already is, so a title carrying `&amp;` or `&nbsp;` still matches its
  own heading.
- **html-residue** D1 now counts `<h1big>` too, so a title rendered in both
  `<h1big>` and an `<h1>` (printed twice on the PDF cover) is a BLOCKER.
- **title-oasis-prefix** used the same `<h1>`-only classification and
  skipped every CSAF package as "ambiguous"; it now resolves the `<h1big>`
  cover title.
- **title-version** accepts an `Errata NN` or `Plus Errata NN` suffix after
  the Version token on a package inside an `errataNN` directory
  (naming-directives.txt Section 4 gives Errata their own construction).
  Evaluating the CSAF titles exposed this: the published
  `csaf/v2.0/errata01/os` title "Common Security Advisory Framework Version
  2.0 Errata 01" would otherwise have been a composition BLOCKER. The suffix
  is still a defect on any other package. A package is an Errata package by
  its own layout only (its stage directory or immediate parent is named
  `errataNN`), and the suffix's number must equal that `NN`.
- Composite action: a `target` the gate cannot read (exit 2, usually a
  wrong path) now produces one error annotation naming the target and a
  job summary saying no report was produced. Before, the step ran on
  into three JSON tracebacks, and the summary step's own failure added an
  "exit code 1" annotation beside the gate's exit code 2. Earlier report
  files in `report-dir` are removed. Pinned by
  `tests/test_action_bad_target.py`.

Corpus effect (`PUB_CHECK_OFFLINE=1`, every stage package in `examples/`):
the ten CSAF stage directories lose the title-version "Not evaluated" INFO
and now evaluate with no finding, and no exit code changes. The two CSAF
version roots (`csaf/v2.0`, `csaf/v2.1`, which hold the Latest-stage copies,
not a stage package) already exit 1; they now also carry title-version
BLOCKERs because `parse_stage` reads their version as `csaf`. The CVRF and
EOX packages are unchanged.

## v1.5.0 - 2026-09-25

MINOR: a new check class (`pdf-legibility`) and a new `image-policy`
condition, the full Validation Report in the composite action, and PDFs
printed at the OASIS print type scale (body 10pt, code 9pt, footer 8pt) on
both wkhtmltopdf and Chrome.

- Pipeline: the PDF preprocessor removes `<base href>` from the PDF copy (the
  published HTML keeps it). CSAF v2.0 OS points its base at the live site, so
  a step 2 render fetched its relative stylesheet and images from
  docs.oasis-open.org: wrong for a package not yet published, and it hid a
  missing local file. Relative hyperlinks other than `#fragment` are made
  absolute against the base first, so the PDF links where the published page
  does. The render test no longer strips the base itself.

- Pipeline: the PDF preprocessor removes trailing spaces from each line of a
  code block. Under `pre-wrap` they hang past the block's edge, and CSAF v2.0
  OS's space-aligned "Supported digests" listing ran 0.6pt past the right
  margin on whitespace alone. The `pdf-render` CI job now renders CSAF v2.0
  OS as well as v2.1 csd01 and holds both to the type scale, the table-row
  completeness check and the text column.

- Composite action: `report-dir` now also receives the full Validation
  Report, `pubcheck-validation.md` and `pubcheck-validation.html`, rendered
  by the new `pub-check/validation_report.py` from the same `--json` run.
  It lists every check class and every individual condition with its result
  (PASS/WARN/BLOCKER/NA), the observed value and what it was compared
  against, matching the report staff produce at intake. The Step Summary
  gains the class table and, collapsed, the condition table. New outputs
  `report-validation-md` and `report-validation-html`. Existing outputs and
  the exit-code contract are unchanged; a rendering failure is a warning.
- Pipeline: PDFs print the OASIS print type scale. The Markdown stylesheet
  sets screen sizes only, so wkhtmltopdf's smart shrinking printed NIEM NDR
  v6.0 PS01 at an 8pt body and 6pt code, and headless Chrome printed DMLex at
  12pt. The PDF preprocessor now sets body 10pt, code 9pt, tables 9pt and
  h1 to h6 at 16/14/12/11/10/10pt under `@media print`, keeps headings and
  example captions with what follows, and keeps a split code block's border.
  In print, inline code also carries `word-wrap: break-word` (the spelling
  wkhtmltopdf's WebKit reads; it ignores `overflow-wrap: anywhere`) and no
  side padding. Tables are held to the column: cells break long words, code
  in a cell breaks after `_ / . -` (a `<wbr>` the preprocessor inserts), and
  code in a header cell takes the header's white on blue. Without this,
  wkhtmltopdf dropped the last column of CSAF v2.1's eight-column remediation
  matrix. The caption line before a code block or a lone image is tagged
  `keep-with-next` in the DOM, since wkhtmltopdf has no `:has()`. The render
  test also requires every table row of the HTML to appear in the PDF.
  The renderer passes `--disable-smart-shrinking --dpi 288`, chosen by
  rendering with the pinned wkhtmltopdf 0.12.6.1-2 build: without them the
  scale printed at 7.8pt, and at 96 dpi 10pt rounds to 9.75pt. A new CI job,
  `pdf-render`, renders the CSAF v2.1 csd01 package through the step 2 script
  with that build and asserts body 10pt, code 9pt, footer 8pt and no text
  outside the A4 column (`tests/test_pdf_type_scale.py`).
- Pipeline (proposal 008): the step 2 workflow script now runs Stage 2 as
  TRANSFORMS.md documents it, `fix_html_for_pdf.py` then the renderer's A4
  argument vector. Before, it ran bare `wkhtmltopdf` on the HTML, so neither
  the inline-code wrap nor the image cap reached its PDFs. The preprocessed
  copy is hidden and removed after rendering, and the footer names the
  published HTML (`step_2_convert_html_to_pdf.py --footer-name`). The workflow
  passes its venv's Python. Pinned by `tests/test_step2_script.py`, which runs
  the real script on the CSAF v2.1 csd01 package against a stub renderer. No
  TC consumes this workflow; publisher-toolkit's step 2 has the same gap and
  is raised separately.
- New check class `pdf-legibility` (proposal 002), two conditions: the PDF's
  body text is measured as the median word height over every portrait page
  (`pdftotext -bbox`) and compared with the body size
  the package declares: a `body` rule in its own CSS (inline, or a stylesheet
  inside the package that the HTML links; em, rem and % against the root),
  or, failing that, the OASIS Markdown stylesheet it links (12pt for v1.7.2
  and later, 15px before). Below 85% is a WARN. A PDF whose Creator is not a
  browser renderer and that names Word, LibreOffice, TeX, Typst, FOP or
  Acrobat is skipped with an INFO, as is one with no readable text. Sheets
  are read in page order, so a later OASIS stylesheet link overrides an
  earlier package rule, the last size in a block wins, and an `!important`
  size holds. Three rounds of independent verification found two ways the
  first build hid a shrink (an `html` root size read as the body size, and
  any stray `.css` in the tree taken as the authority), then a missed `font:`
  shorthand, then eleven lesser cases; each is now a test. Known limits: `@import` is not followed, and a
  PDF whose words are mostly code or table text can warn. Found in the corpus: the CSAF v2.0 csd01 to os PDFs,
  printed by wkhtmltopdf 0.12.5, set the stylesheet's 12pt body at a median
  word height of 7.8pt to 8.3pt, and now warn. CSAF v2.1 csd01 (12.5pt) is
  silent. Pinned by `tests/test_pdf_legibility.py`, whose fixtures are eight
  pages of the DMLex v1.0 render from v1.4.1 (8.9pt) and eleven pages of the
  v1.4.2 render (13.4pt).
- Process (proposal 004): a pull request that changes
  `pub-check/oasis_pub_check.py`, or any other Python file in `pub-check/`,
  must record an adversarial review in its body.
  This means an `## Adversarial review` section naming a test node id that the
  pull request adds or modifies, or `not applicable: <reason>`. The new
  `Gate change review` workflow enforces it and re-runs when the body is
  edited. Its rule is in `.github/scripts/check_gate_change_review.py`, the
  section is in `.github/pull_request_template.md`, and it is pinned by
  `tests/test_gate_change_review.py`, which replays PR #9's own range. CI now
  checks out full history for that test. A pinned test must be one pytest
  collects, must assert something, and must have changed code; comments,
  whitespace, HTML comments and code fences do not count. An independent
  verification found three ways the first build could be satisfied without a
  real pin, and four legitimate bodies it refused; each is now a test. `main`
  requires a pull request with both checks green. Its first live run refused
  PR #14, whose tests assert through a helper defined in their own file; a
  call to such a helper now counts as asserting. A verification of that
  change found six shapes that check nothing yet counted (a bare `with`, any
  name containing "raises", an assert under `if False`, a redefined or
  rebound helper, a call under `contextlib.suppress`); each is now refused
  and pinned.
- New condition in `image-policy` (proposal 001): an `<img>` that lays out
  wider than the printable width of an A4 page (643px) is a WARN when the
  package's own CSS sets no `max-width` on images. The width is the `<img>`'s
  style width, else its `width` attribute, else the file's natural width
  (SVG `width`/`viewBox`, PNG, GIF or JPEG header). The DMLex v1.0 Markdown
  edition's 49 figures carried no width and printed at natural size, the
  1505pt UML diagram off the page. Pinned by `tests/test_image_width.py`,
  which uses the real DMLex figures.
- Pipeline: the PDF preprocessor (`fix_html_for_pdf.py`) caps images at the
  line width (`img { max-width: 100%; height: auto; }`). This reaches renders
  that call the preprocessor, such as the DMLex `render.sh`; the step 2
  workflow script in this repository does not call it (TRANSFORMS.md now says
  so).
- The width check reads the page with the standard library HTML parser, so
  quoting, case, entities and comments are read the way a browser reads them,
  and it counts an image cap only from an unscoped `img` rule in the package's
  inline CSS or a local stylesheet the HTML links, in screen-and-print or
  print media, from a stylesheet inside the package, read in page order. Any
  rule that can reach an image (a scoped `img` selector, or `*`) and lifts
  the cap cancels it wherever it sits, as does an inline `max-width: none`,
  because specificity and `!important` can let it win; so does a
  `min-width` wider than the page. Hardened by four rounds of independent
  verification (fourteen wrong answers in the first build, nine in the
  second, one crash and six misses in the third, one crash and five misses
  in the fourth); each is now a test. Known limits: a cap written with
  `calc()` or `vw`, or inside `@layer`, is not read (extra warnings); a cap
  lifted through `:is()` or defeated by a parent box wider than the page is
  not seen.

## v1.4.2 - 2026-09-24

PATCH, two fixes found rendering DMLex v1.1 wd01.

- `stage-uri-live` blocked the first stage of every new version: its
  Latest-stage URIs sit in the version root that this publication creates, so
  they cannot retrieve beforehand. Those URIs are now skipped when, and only
  when, the version root itself returns 404 or 410. A Latest URI in a
  published version root, or in any other root, is still fetched and still
  blocks on 404. An adversarial review of the first draft of this fix, which
  keyed on the Previous-stage line, showed a mis-cited Previous stage could
  hide a broken Latest URI; that case is now a test. Pinned by
  `tests/test_stage_uri_live_first_stage.py`.
- Pipeline: the PDF preprocessor set `white-space: nowrap` on inline code, so
  one long inline path widened the page and Chrome scaled every page of the
  PDF down to fit it (DMLex v1.0: 12pt body text printed at about 7.5pt).
  Inline code now wraps only when a span is wider than the line. Pinned by
  `tests/test_pdf_inline_code_wraps.py`.

No criteria added or removed.

## v1.4.1 - 2026-09-24

PATCH. `package-refs` checked every citation under the document's own stage
path with a file test, so a cited directory (a URL ending in `/`, such as
`schemas/` or `schemas/JSON/`) was reported missing even when it shipped. The
DMLex v1.0 OS package, staged with its `schemas/` tree, drew five false
blockers. A cited directory now passes when the directory is present; an
absent directory or file is still a blocker. Pinned by
`tests/test_package_refs.py`. No criteria added or removed.

## v1.4.0 - 2026-09-05

The evidence behind the acceptance criteria now ships with them, and the
crosswalk that had fallen behind the registry is caught up and gated. No check
was added, removed, or changed severity; the `--json` shape is unchanged.

Authority:

- **The policy corpus ships.** `AUTHORITIES.md` quoted OASIS policy at 94 check
  signatures and pointed at a `corpus/MANIFEST.json` that was not in the
  repository, so a TC could not verify a single quote. `pub-check/corpus/` now
  carries all 25 snapshotted source pages, their plain-text extractions and the
  manifest with a sha256 per page, alongside `crosswalk.json` (condition to
  acceptance criterion) and `criteria.yaml` (the criteria and their quotes).
  The live documents at the recorded URLs remain authoritative; these are dated
  snapshots of them, which is what makes a quote checkable.

- **`tests/test_authorities.py` checks all of it on every run.** Every digest
  against the file it names, every quote as a verbatim substring of the page it
  cites (278 citations), every referenced criterion against `criteria.yaml`, and
  the crosswalk against the tool's own registry in both directions. Corrupting
  one digest and one quote were each demonstrated to turn the suite red.

- **The crosswalk was a condition behind, and could not be re-run.**
  `extend_crosswalk.py` read its delta from a `/tmp` file written during the
  27-July session, so after that file was gone the script could only fail, and
  `stage-uri-live` sat uncited from 31 August. `sync_crosswalk.py` computes the
  delta from the live registry instead, so it can be run after any change to the
  checks, and the new test fails if it has not been. `stage-uri-live` maps to
  AC-FRONTMATTER-03 and AC-FRONTMATTER-04, which already require the
  Previous-stage and Latest-stage URIs to point at the preceding published
  instance and at the persistent version root; the check is the live-retrieval
  half of both, so no new criterion was written.

- **96 of 170 becomes 97 of 170.** `gen_authorities.py` was also reporting
  signature counts where the documentation quoted condition counts, and the
  reconciliation between them (three signatures cover two conditions each) was a
  hand-edit that would have gone stale. The generator computes both now, from
  the tool.

Documentation:

- **The class-level table covered 35 of the 58 classes and did not say so.**
  Twenty-three were missing, including six BLOCKER classes a first submission is
  most likely to trip on: `title-oasis-prefix`, `title-version`, `name-chars`,
  `uri-chars`, `multi-part-naming` and `member-uri`. It is generated from the
  registry now, with a per-class condition count, and CI regenerates and diffs
  it the way it already did for `CHECKS.md`. Deleting one row turns the suite
  red.

- The repository layout listing gained the four files it omitted, and the
  documented test dependencies are now the three that are actually needed
  (`pytest`, `beautifulsoup4`, `PyYAML`). PyYAML is imported hard rather than
  skipped: a skipped authority check proves nothing.

## v1.3.0 - 2026-09-05

Prepared for handing the criteria to the TCs. No check was added or removed
and no finding changes severity. It is a MINOR rather than a PATCH for two
reasons: the `applies` field in `--json` and in the catalog now says `all`
where it said `both`, and the rendering pipeline stopped putting one TC's
title on another TC's PDF.

Contract:

- **`applies: "both"` is now `applies: "all"`.** The vocabulary dated from a
  two-track world, markdown and DOCX, and the tool has had three source
  formats since ODT landed. "Both" was wrong on its face in a column whose
  other values are `md`, `docx` and `odt`. The `--json` keys are unchanged
  and the exit-code contract is unchanged; a consumer that branches on the
  string `"both"` must read `"all"` instead. TC Administration's own report
  renderer branches only on `md`, `docx` and `odt`, so it is unaffected.

Defects in the shipped documentation:

- **`CHECKS.md` was rendering a third of a paragraph at heading size.** The
  generator escaped angle brackets in the table cells but not in the
  class-description paragraphs, and the `title-oasis-prefix` description
  contains `<h1>`. GitHub parses that as an opening heading tag, so
  everything after it on the page rendered at 32 point. Tags GitHub does not
  recognise, `<spec>` and `<name>` among them, were deleted from the page
  instead, silently. `AUTHORITIES.md` carried the same defect in a heading
  and inside a verbatim policy quote. Both generators now escape angle
  brackets in prose, leaving code spans alone, and
  `tests/test_markdown_renders.py` fails on any angle-bracketed text that
  reaches a shipped document unescaped.

- **The catalog shipped dead links.** The dual-link check was described as
  "No dual `[url](url)` links", which markdown renders as a link to a
  relative path named `url`. Two per row, in the rows most likely to be read
  by somebody whose package just failed that check. The registry text now
  puts the illustrations in backticks, and the same test file asserts that
  every relative link in every shipped document resolves to a file.

- **The regression corpus was advertised as 13 packages.** `examples/`
  carries 12 stage packages. `tests/test_advertised_counts.py` now counts
  them and fails on any document that says otherwise, the same way it
  already pins the condition and class counts.

- **The worked example was described with the wrong figures.** The TC guide
  said the eox-core CSD01 validation report showed zero blockers "across all
  92 conditions", with 9 warnings and 3 informational notes. The report
  itself records 169 conditions across 57 classes, 12 warnings and 9
  informational notes. The count claim is gone (the report is dated evidence
  and its inventory is not today's), and the warning and informational
  figures now match the report.

- **A count claim can hide from the count test by being wrapped.** That 92
  sat in `PUBLICATION-QUALITY.md` through a green suite because the line
  broke between "92" and "conditions" and the patterns were single-line. The
  claim patterns now match against whitespace-collapsed text.

- **The TC guide said Layer 1 "never touches the live site".** Four checks
  do: `revision-collision`, `stage-uri-live`, `public-review-metadata`, and
  the previous-stage resolution inside `conformance-structure`. The guide now
  says which, and says that `PUB_CHECK_OFFLINE=1` turns those four off. It
  also no longer implies the tool writes nothing, since `--emit-manifest`
  does.

Defects found while checking the documentation against the code:

- **The same package did not produce the same report twice.** Nine finding
  loops iterated a `set()` directly, so under Python's per-process hash
  randomisation the findings came out in a different order between runs of
  identical code on identical input: six runs against one corpus package
  produced two different reports. TC Administration files these as the record
  of a publication, and a TC diffing two runs saw churn that meant nothing.
  All nine are sorted now, `tests/test_output_is_deterministic.py` runs three
  corpus packages six times each and requires one distinct output, and the
  finding sets on four corpus packages are byte-identical to the previous
  release once sorted.

Defects the fact-check found in the pipeline and its documentation:

- **Every PDF this repository's pipeline rendered carried another TC's title.**
  `PdfRenderer.build_command` passed the literal string `Common Security
  Advisory Framework Version 2.1` as `--header-center`, so that ran across the
  top of every page of every PDF, for every TC, and `--footer-center` carried a
  hardcoded `2025`. Both are now read from the document being rendered: the
  `<title>` element (falling back to the first heading, then to an empty
  header), and the copyright year in the document's own front matter.
  `tests/test_pdf_command.py` pins them, and CI now installs `beautifulsoup4`
  so those tests run rather than skip. Nothing in this repository had ever
  exercised the pipeline, which is why nothing caught it.

- **`TRANSFORMS.md` printed two commands that were not the ones the pipeline
  runs.** The pandoc invocation, labelled "the exact pandoc invocation the
  pipeline uses", carried `+hard_line_breaks` and `--toc` (which the pipeline
  dropped) and lacked `-implicit_figures` and `--no-highlight` (which it
  added). A TC copying it got a `<br/>` per source line, alt text rendered as
  figure captions, syntax-highlighted code, and a second table of contents. The
  wkhtmltopdf vector omitted `--load-error-handling ignore` and
  `--load-media-error-handling ignore`, so the documented command dies on an
  unreachable image where the pipeline continues. Both now match the code, and
  a test asserts the documented flags against the vector the code builds.

- **`TRANSFORMS.md` named a file that contains no code.** The nine
  post-processing steps live in `HtmlConverter._post_process_html` in
  `.github/src/pipeline/html_converter.py`; the document sent readers to
  `step_1_markdown_to_html_converter_V3_0.py`, a forty-line CLI shim with no
  function definitions in it. It also called six workflows three.

- **The catalog's Requires column under-declared the network.** Only
  `revision-collision` carried `requires="network"`, while `stage-uri-live` and
  the three `public-review-metadata` conditions also issue live HTTP requests.
  Offline, those four are skipped, and the catalog implied they had been
  evaluated. They now declare it, so a validation report NAs them with the
  reason instead.

- **Exit code 2 was documented nowhere.** The tool returns 2 when the target
  cannot be read, `tests/test_cli_smoke.py` pins it, and the composite action
  re-raises it, while the README, the tool README and `action.yml` all
  described a world with only 0 and 1. A consumer whose `target:` path was
  wrong read the failure as blockers. All three now say what 2 means.

- **`--emit-manifest` writes two files, and `--help` named one.** The README
  said "the release manifest", singular. Both now name `manifest.json` and the
  `<stem>-manifest.txt` Work Product Manifest File.

- **The per-area totals were printed, never asserted.** The generator asserts
  that the six areas are a partition of the registry and sum to its total, and
  the TC guide claimed on that basis that its 39/44/17/26/23/21 could not go
  wrong. Moving one class between areas would have left every gate green and
  the table silently wrong. `tests/test_advertised_counts.py` now reads the six
  figures out of the guide and compares them with the registry; the guide's
  claim is narrowed to what the generator actually asserts.

- **"25 pages, snapshotted and hashed" was true and unverifiable.** The corpus
  holds 25 snapshotted source pages, 19 of them cited, and neither the corpus
  nor its `MANIFEST.json` nor the crosswalk ships in this repository, so
  `AUTHORITIES.md` pointed a TC at three paths that do not exist here. The
  preamble now says what the corpus is, that TC Administration holds it, and
  that `authorities.yaml` beside the file is the machine-readable half that
  does ship.

- **"13 blockers it reproduces exactly" cannot be reproduced from this
  repository.** The release candidate is not in `examples/` and no test pins
  the count. The claim is now stated as what it is: a known-bad release
  candidate whose blocker set TC Administration had established by hand. The
  same applies to the "fires exactly 28 times" calibration note, which is gone
  from the class table.

- **Smaller corrections.** The README's layout block omitted `authorities.yaml`,
  `render_summary.py`, `consumer-workflow-matrix.yml` and the `make-manifest`
  workflow, and described `assets/` as PNG when the SVG sources are tracked and
  gated. The TC guide linked "a single Python file" to a directory. The README
  snippet and the drop-in consumer workflow both handed out
  `actions/checkout@v4` while the action's own documentation and every workflow
  here use `v5`. The tool README described a 35-row table as the class-level
  summary of 58 classes.

Register:

- Class descriptions in `CHECKS.md` described the implementation to a reader
  who does not have it open: a helper shared with another check, an
  extraction that is "percent-decode-aware", a fallback taken "rather than
  skipping a real violation". Ten of them are rewritten to say what the check
  requires of a package and what happens when it is not met.

- Passages across the README, the TC guide and the tool README that defended
  a choice nobody had questioned, or narrated the author's own diligence, are
  cut or restated as plain description. The layout listing in the README was
  four test files behind.

## v1.2.0 - 2026-09-04

A minor release: one new check class, so the gate got stricter.
**169 -> 170 checks, 57 -> 58 classes.** The exit-code gate contract, the
`--json` shape and every existing rule id are unchanged, so a consumer
pinned to v1.1.x sees no behaviour change other than the new condition.

The release also corrects the drift in this repository's own documentation
and puts a CI gate in front of it.

Criteria:

- **`stage-uri-live` (BLOCKER/INFO, markdown track).** `check_front_matter`
  validated the *shape* of the Previous-stage and Latest-stage URI blocks
  and validated This-stage URIs against the package's own file list.
  Nothing confirmed a Previous- or Latest-stage URI actually resolves.
  Those two blocks name files that are not in the package, so shape is all
  a local check can see, and a citation pointing at a file that was never
  published passed every gate silently. Found on OData Vocabularies v4.0
  csd03, published and under public review: the cover cited csd02 as
  `.docx` (404, because csd02 went markdown-native) and a version-root
  `.docx` that resolved to the December 2016 csprd01 document. The TC's
  template hardcodes the extension while templating the stage name, so the
  defect recurs at every stage. Only a definitive 404 or 410 raises a
  BLOCKER; timeouts, DNS failures, 5xx and bot-challenge responses are
  reported as INFO so a network fault cannot manufacture a publication
  defect, and the whole check is a silent no-op under `PUB_CHECK_OFFLINE`.
  The Previous-stage block had been excluded deliberately, on the grounds
  that it cites an immutable prior artifact the TC cannot rename. That
  reasoning holds for renames; it does not hold for a citation pointing at
  a file that does not exist.

- **`stage-uri-live` shipped without a regression fixture.** v1.1.8
  established one fixture per fixed defect; the check added on 31 August had
  none, so a release promoting it to a MINOR version would have advertised an
  untested gate. `tests/test_stage_uri_live.py` adds eight, stubbing
  `urlopen` to pin the distinction the class rests on: 404 and 410 block, a
  transport failure and a 5xx stay INFO, `PUB_CHECK_OFFLINE` short-circuits
  before the first request, and an off-site URI is never probed. Each was
  demonstrated failing against a deliberate mutation of the check before it
  was accepted. The suite goes from 17 tests to 25.

Generated artifacts and their CI gate:

- **`render_checks_md.py` had been failing since 31 August.** The
  `stage-uri-live` commit added a check class without a line in
  `CLASS_DESCRIPTIONS`, which the generator treats as a hard error by
  design. Nothing in CI ran the generator, so `CHECKS.md` simply stayed at
  169 conditions across 57 classes for twelve days while the tool ran 170
  across 58. The description is now written and the catalog regenerated.
- **CI now regenerates `CHECKS.md` and diffs it, and the suite asserts every
  advertised count.** `--list-checks` proved the condition registry matched
  the code, so the registry never drifted. Nothing proved the generated
  documentation matched the registry, and that is where it drifted. An
  unregenerated catalog is now a red run.
  `tests/test_advertised_counts.py` closes the rest: it reads the committed
  documentation, the diagram sources and the README badge, and fails on any
  count that disagrees with the registry. Run against the previous commit it
  fails on seven of the eight artifacts it covers, which is the whole defect
  this release fixes. The diagrams are deliberately checked by reading them
  rather than by regenerating them: `assets/build.py` is a gitignored local
  authoring helper, so a CI step that ran it could only ever fail. `CHANGELOG.md`
  and `examples/` are excluded, because a historical entry and a dated
  validation report are supposed to keep the counts they were written with.
- **The six advertised areas are a machine-checked partition.**
  `render_checks_md.py` carries the class-to-area map, asserts every class
  is assigned exactly once and that the areas sum to the registry total,
  and prints the per-area figures. A new class fails the generator until it
  is placed, the same way it fails until it has a description.
- **Diagrams regenerated.** `assets/build.py` already derives the advertised
  counts from `--list-checks`, so the eight SVGs and their PNGs pick up
  170/58 on rebuild. The image cache-busting query strings had fallen out of
  step with each other (`?v=169` in the README, `?v=164` in the TC guide,
  `?v=98` in the tool README), which would have served the old
  diagrams from cache to readers of the TC guide and the tool README. All
  three are now `?v=170`.

Documentation corrections:

- **The TC-facing area table never matched a released count.** The six
  per-area figures in `PUBLICATION-QUALITY.md` summed to 98, which predates
  v1.0.0's 165, while the tool now runs 170. They read 39 / 44 / 17 / 26 /
  23 / 21, and the area descriptions name what the areas actually contain.
- **`AUTHORITIES.md` stated the wrong totals** (issue #2). Its preamble
  said 165 conditions with 93 grounded and 72 not, which was the v1.0.0
  registry, and it kept saying so through the v1.1.1 crosswalk extension.
  Measured against the registry: 170 conditions, of which **96 are grounded
  in written policy**, appearing as 93 catalog entries because three check
  signatures each cover two conditions (the markdown-source and HTML-render
  forms of one rule), and 74 are ungrounded operational rules. The preamble
  now also records that the crosswalk was last extended on 27 July 2026, so
  a reader can tell that conditions added since then are ungrounded for want
  of a re-run rather than by any judgement about them.
- **The README no longer calls `pub-check/README.md` "the full table of
  what it checks".** That file describes itself, correctly, as a
  class-level summary and covers 35 of the 58 classes; `CHECKS.md` is the
  complete catalog. `stage-uri-live` is added to the summary table.
- Check counts corrected in the README prose, the README badge, the
  repository-structure listing, and the tool README.

Releases:

- **v1.1.6, v1.1.7 and v1.1.8 were tagged and pushed but never published as
  GitHub Releases**, so the repository's Releases page showed v1.1.5 from
  10 August as the latest while the code was three releases ahead. All
  three are published from their CHANGELOG entries alongside v1.2.0.
- **The floating `v1` tag was four commits stale**, pointing at the v1.1.5
  commit. A consumer following the documented
  `uses: OASIS-Docs/publication-assurance@v1` pin was running code from
  before v1.1.6. `v1` now tracks v1.2.0.

## v1.1.8 - 2026-08-19

A patch release: no executable check changed, no check threshold moved, and the
exit-code gate contract is unchanged. It closes the gap recorded in v1.1.7, that
this repository had no test harness and so the three defects fixed that day
carried no regression fixture.

- **A regression suite under `tests/`.** `pytest`, laid out to match the sibling
  `publisher-toolkit`: a `conftest.py` that loads the checker by path (the
  `pub-check/` directory is hyphenated and cannot be imported as a package),
  on-disk defect trees under `tests/fixtures/`, and one test module per area.
  `pytest` is the only development dependency; the checker stays stdlib-only.
- **A fixture per v1.1.7 defect.** Each one was demonstrated failing against the
  parent commit before it was accepted. `test_manifest_title_unescapes_html_entities`
  fails on a9699aa with the literal `&nbsp;` in the manifest title.
  `test_manifest_preamble_omits_the_json_claim_when_no_json_ships` fails on
  5c3dd27, where `emit_manifest_txt` has no `with_json` keyword to pass.
  Five fixtures in `test_delivery_items.py` fail on 7cbe512, where
  `find_delivery_items` returns `index.html` as the delivery HTML.
- **The delivery-item fixtures use the shape that actually triggers the
  defect.** `index.html` only wins the shortest-stem fallback when no `.html`
  in the directory has a stem ending in `-<stage>`. A conforming
  `<spec>-<stage>.html` takes the exact-match branch and was never displaced.
  The fixture tree therefore re-stems a CSAF corpus package to drop the stage
  token, which is the UBL v2.5 `os/` shape, and adds a generated directory
  listing beside it. A second fixture holds the conforming shape as a
  no-change guard.
- **Coverage of the suppression direction.** The reported UBL symptom was
  blockers disappearing, not appearing: a directory listing carries none of the
  cover content the `member-uri` and `xml-namespace` checks read, so a package
  that must not publish passed silently.
  `test_a_directory_listing_does_not_suppress_cover_blockers` pins that
  direction against a cover carrying member-only Kavi URIs.
- **Smoke coverage over the entry points.** `--json` key shape and its
  blocker-count agreement, exit-code semantics on both branches, the
  `--list-checks` registry/AST parity assertion, `--emit-manifest` writing both
  companion files, and the two argument-error paths. These pin the CLI contract
  that `gate.py`, the composite action and the publication runbook consume.
- **CI runs the suite.** `.github/workflows/ci.yml` on push, pull request and
  manual dispatch. It installs `poppler-utils` so the optional PDF cross-check
  takes the same path in CI as on a maintainer's machine, and runs
  `--list-checks` as a separate step so registry drift is legible in the log.
  A red run blocks.

Blast radius of the `index.html` defect, established rather than assumed: every
publication audit and pub-check validation report held in the OASIS docs ops
workspace was swept, 120 report JSON files across KMIP, OpenEoX, XACML/ACAL,
ODF, LegalDocML, NIEMOpen and UBL. None was graded against a directory listing,
so no published verdict changes. Two conditions account for that. Most runs
selected a delivery HTML whose stem ends in `-<stage>`, which takes the
exact-match branch and never reaches the shortest-stem fallback, including the
two OpenEoX runs against a staged tree that does carry `index.html`. The three
runs that did reach the fallback pointed at directories with no `index.html` in
them. The UBL v2.5 `os` artifacts postdate 14ad114 and record `UBL-2.5.html` as
the delivery item, with the four `xml-namespace` and the `member-uri` blockers
present.

One latent exposure was found and is closed by the fix rather than by any
change here: `legaldocml/akn-core/v2.0/cs01/` holds an untracked `index.html`
beside `akn-core-v2.0-namespace.html` and no `-cs01`-suffixed HTML, so the
pre-fix tool selects the listing there. The July 2026 LegalDocML audit escaped
it only because it ran against a separate copy. The same shape recurs in the
ECF `model/` directories.

## v1.1.7 - 2026-08-19

A patch release: no executable check changed, and the exit-code gate contract
is unchanged. Two defects in the Work Product Manifest File emitter, both
found while staging UBL v2.5 as an OASIS Standard.

- **Entity leak in the manifest title.** `emit_manifest_txt` copied the
  document title out of the rendered HTML `<title>` without unescaping it, so
  any entity in the title reached the published manifest verbatim. UBL 2.5
  renders its title as `Universal Business Language Version&nbsp;2.5`, which
  produced `Title:          Universal Business Language Version&nbsp;2.5` at a
  citable URL. The title is now unescaped before whitespace is collapsed, so
  the non-breaking space folds into a normal space like any other run of
  whitespace.
- **`index.html` selected as the HTML delivery item.** `find_delivery_items`
  falls back to the shortest stem when no candidate ends in `-<stage>`, and
  `index.html` is shorter than any conforming spec filename. Every deployed
  OASIS tree carries a generated `index.html` in each directory, so running the
  gate against a live or fully staged tree selected the directory listing as
  the delivery HTML, and the cover, front-matter, title-version and asset-ref
  checks then ran against it. Symptom on UBL v2.5 os: `Delivery items do not
  share one basename: ['UBL-2.5', 'index']`, `No 'This version' URL block found
  on the HTML cover`, `Title does not incorporate a Version identifier: 'Index
  of /ubl/os-UBL-2.5/'`, plus the loss of the four `xml-namespace` and the
  `member-uri` blockers that the real cover produces. `index.html` is now
  skipped in the candidate scan: it is server-only by the publication contract
  and is never a delivery item. This affects audit-only runs most, since those
  point at a deployed tree by definition.
- **Unconditional claim of a JSON companion.** The preamble stated "the
  machine-readable companion is manifest.json in this directory" whether or
  not one was emitted. A publication that ships the text manifest alone was
  therefore shipping a dangling reference. `emit_manifest_txt` takes a
  `with_json` keyword, defaulting to `True` so `--emit-manifest` is unchanged;
  callers emitting the text manifest alone pass `False` and the sentence is
  dropped.

Known gap, recorded rather than closed: this repository has no test harness,
so neither fix carries a regression fixture. Both were verified by hand against
the UBL 2.5 OS package. Standing up a harness is separate work and should
happen before the next behavioural change to the emitter.

## v1.1.6 - 2026-08-13

A patch release: no executable check changed, and the exit-code gate contract
is unchanged. The reference markdown-to-HTML pipeline copy under `.github/src/`
is brought to parity with the canonical publisher-toolkit pandoc semantics,
closing three rendering defect classes the old flags produced:

- `-f markdown+autolink_bare_uris-implicit_figures` (was
  `+hard_line_breaks`, no `-implicit_figures`): stops pandoc wrapping bare
  image lines in `<figure>`/`<figcaption>` (alt text rendered as a visible
  caption under the logo) and stops every source newline becoming a `<br/>`.
- `--no-highlight` added: fenced code blocks render as plain
  `<pre><code>` so the stylesheet's continuous block background is not
  broken into per-token bars.
- `--toc` removed: the OASIS template carries a hand-authored, linked
  Table of Contents in the markdown source at the template position (after
  the Notices block); pandoc's template-position ToC is not wanted. The
  `DropNavBlocks` and `DropLogoFigures` transforms remain as defensive
  strips.

Verified against the repository's own corpus: converting
`examples/csaf/v2.1/csaf-v2.1.md` yields 525 fragment links with zero
unresolved anchors, the authored ToC intact, and zero figcaptions, nav
blocks, or highlight spans. The legacy monolith under `.github/src/test/`
received the same flag parity.

## v1.1.5 - 2026-08-10

A maintenance release: no executable check changed (still **169 checks,
57 classes**), and the exit-code gate contract is unchanged. `action.yml`
gains an output surface a consumer workflow was previously left to build
itself: a run page showed only the pass/fail dot, and the actual findings
were reachable only by opening raw step logs (which GitHub restricts on
some repos even for maintainers of a public fork).

Action:

- `action.yml` gains three new inputs, all additive and backward
  compatible: `report-dir` (default `pubcheck-report`; writes
  `pubcheck-report.txt`/`.json`, set to `''` to disable), `write-summary`
  (default `true`; a GitHub Step Summary section with the verdict and full
  ordered findings list), and `summary-title` (label the summary heading
  when the action is called more than once, e.g. in a matrix).
  `target`/`args`/`python-version`/`install-poppler` and the exit-code
  contract behave exactly as before.
- New outputs: `exit-code`, `blockers`, `warnings`, `report-txt`,
  `report-json`, so a caller can branch on the result without re-parsing
  logs.
- Internally the gate step now runs `continue-on-error` and a final
  "Enforce gate result" step re-raises the same exit code, so the summary
  and report-file steps run even when the gate found blockers (`if:
  always()`), while the step the caller sees still fails on a blocker,
  exactly as every release before this one.
- New `pub-check/render_summary.py`: renders the Step Summary section from
  a `--json` report (and an optional plain-text report for the full
  findings block); used by `action.yml`, also runnable standalone for a
  quick local look at a report. When `report-dir` is set (the default), the
  summary section also states the exact `pubcheck-report.txt`/`.json`
  paths written on the runner, so a caller that forgets to upload them as
  an artifact is still told where they are.

Examples:

- New `examples/consumer-workflow-matrix.yml`: a multi-package caller
  (matrix over several targets, readable job names, `report-dir` per
  package, `upload-artifact` with `if: always()`) that uses the action's
  new native output surface instead of reimplementing report capture. A
  follow-up step reads `upload-artifact@v4`'s own `artifact-url` output and
  appends a direct one-click download link to the Step Summary, so the run
  page states exactly where the report landed instead of leaving it to be
  found in the Artifacts section.

Validation: exercised end to end against a real (unpublished, pre-CSD02)
package on a fork before this PR opened: the step summary rendered the
verdict, full findings list, report file paths, and the artifact download
link; `pubcheck-report.txt`/`.json` uploaded as artifacts and downloaded
back byte-identical; the job still concluded `failure` on the package's
real blockers.

## v1.1.4 - 2026-08-05

A fix release: no new criteria (still **169 checks, 57 classes**). Two
existing checks reported findings that were defects in the gate rather than
in the package, both surfaced by a remediation run against NIEMOpen
`ndr/v6.0/ps01`. Verified against all ten packages in `examples/`: zero
findings changed on any of them.

`front-matter`, cover-page URL extraction:

- `stage_urls_from_md` terminated a URL on `)`, whitespace or a backslash,
  but not on `<`. A TC that wraps its cover-page URLs in inline HTML (NDR
  authors `<link>https://...</link>`, which its own preprocessor expands to
  an anchor) had the closing tag absorbed into the URL, so every This-stage
  and Latest-stage URL reported a false
  `points at 'link>' which is not a file in the package`. A URL never
  legitimately continues through `<`, so `<` joins the terminator set. This
  also unblocked `conformance-structure`, which could not fetch the previous
  stage while the URL was mangled.

`oasis.rules.yaml`, kept in lockstep (nide):

- `OASIS-TECHNICAL-COMMITTEE` and `OASIS-CHAIRS` encode the same two requirements
  for the authoring-time engine. Changing only the Python would have broken the
  property the README advertises, that "a green `nide quality` run at authoring
  time predicts a green intake run": an Open Project work product would have
  failed `nide quality` and passed intake. Both rules now accept the same prose
  the Python does. Both changes are strict **supersets**, verified over the
  heading set: nothing that matched before fails now, so no TC currently building
  against these rules can be broken by the change.

`template`, required front-matter sections:

- The registry required a literal `Technical Committee` heading and a
  heading beginning `Chair`. OASIS **Open Projects** are governed by a
  Project Governing Board and their template says `Open Project:` and
  `Project Chair:`, so an Open Project specification was told to supply a
  Technical Committee section it does not have and cannot honestly add.
  Both forms are now accepted, and the qualified-Chair form
  (`Project Chair`, `NTAC Technical Steering Committee Chairs`) is scoped to
  the front-matter window so a body or appendix heading ending in "Chairs"
  cannot satisfy a cover page that carries no Chairs block at all. The
  qualifier is bounded to five words, so a sentence of prose ending in the
  word cannot satisfy it either.

- The same heading also serves as a **block boundary** in twelve other places,
  where it terminates the This/Previous/Latest stage-URL blocks parsed off the
  cover. Accepting `Open Project` in the section check without accepting it
  there would have left an Open Project cover never closing its stage block,
  parsing past its intended end into whatever followed, silently and with no
  finding to say the parse had gone wrong. All twelve now route through one
  `ORG_HEADING` constant, which the section registry shares, so the wording is
  defined once.

## v1.1.3 - 2026-08-05

A maintenance release: no executable check changed (still **169 checks,
57 classes**). The action and its workflows move to the Node 24 runtimes
before GitHub retires Node 20, and the repository's scope is settled in
writing.

Action and CI runtimes:

- `action.yml` and every bundled workflow now pin `actions/checkout@v5`,
  `actions/setup-python@v6`, and `actions/setup-node@v5`. GitHub is
  deprecating the Node 20 action runtime; a consumer on the old pins would
  have started seeing runner warnings and, eventually, failures. The gate
  logic, inputs, and exit-code contract are untouched.

Distribution:

- The floating **`v1`** major tag is now published and tracks the newest
  `v1.x` release. `README.md`, `action.yml`, and
  `examples/consumer-workflow.yml` have documented
  `uses: OASIS-Docs/publication-assurance@v1` since v1.0.0, but no such tag
  existed, so a TC copying the Quick start hit `Unable to resolve action`.
  The documented usage now resolves.

Scope:

- The step 6.0 deploy engine, the central dispatcher, and `index_audit.py`
  live in `OASIS-Docs/publisher-toolkit`, not here. This repository is the
  publication acceptance criteria and the `oasis-pub-check` gate; the
  toolkit consumes the gate as a public action. (These files were briefly
  added and then moved during the 30 July work; the net change to this
  repository is zero, and the commits are squashed away.)

Documentation:

- Figure footnotes in the architecture diagrams drop the "X, not Y"
  construction; the SVG sources and their exported PNGs are regenerated in
  step so the raster and vector twins stay identical.

## v1.1.2 - 2026-07-28

A documentation release: no executable check changed (still **169 checks,
57 classes**). The README now leads with a Quick start so a TC can run the
gate before reading anything else.

Documentation:

- New **Quick start** at the top of the README: the local one-command run
  (`oasis_pub_check.py <package>`) and the GitHub Actions path (copy
  `examples/consumer-workflow.yml` into the TC repo and run it from the
  Actions tab), with the minimal workflow step shown inline.
- New **guides table** mapping each companion document
  (`PUBLICATION-QUALITY.md`, `pub-check/README.md`, `CHECKS.md`,
  `TRANSFORMS.md`, `AUTHORITIES.md`, and the worked example) to the moment a
  TC reaches for it.
- The reference sections (what the gate checks, provenance, validation and
  audit, nide, layout, license) move below the Quick start with their
  content unchanged; `action.yml` and `examples/consumer-workflow.yml` are
  added to the layout tree.

## v1.1.1 - 2026-07-27

Commits `fc94fe0`, `bd0481b`, `3633a49` - driven by
[#2](https://github.com/OASIS-Docs/publication-assurance/issues/2):
the policy-authority catalog was pinned to the 96-condition July snapshot
while the registry had grown to 169. No executable check changed
(still **169 checks, 57 classes**); this is a provenance and documentation
completion.

Provenance:

- `AUTHORITIES.md` / `authorities.yaml` extended from the 96-condition
  snapshot to the full registry: **93 of the 169 checks now trace to a
  verbatim clause** of written OASIS policy (was 38). Eight new acceptance
  criteria (`AC-CONTENT-09/10/11`, `AC-NAMING-31/32/33`,
  `AC-PACKAGING-24/25`), each grounded in a verbatim corpus substring and
  adversarially reviewed; every quote mechanically re-verified. The stale
  "original 96 / folding outstanding" caveat is gone; the README count and
  the provenance diagram are regenerated to match.

Documentation:

- The OpenEoX eox-core v1.0 csd01 worked example re-run against the current
  169-check tool (0 blockers; 12 warnings, 9 informational; publishable).
- The CSAF regression corpus (`csaf/`, `csaf-cvrf/`) moved under
  `examples/`, alongside the worked example; pure git-mv renames.
- Authored references to Stefan Hagen now link to his GitHub profile.

## v1.1.0 - 2026-07-25

Commit `7431c2d` - driven by
[#1](https://github.com/OASIS-Docs/publication-assurance/issues/1):
public-review comments on KMIP Usage Guide v3.0 cnd01 surfaced editorial
defect classes the gate did not cover. **165 -> 169 checks, 55 -> 57
classes.**

New criteria:

- `link-mismatch` extended to the rendered HTML on every track (BLOCKER):
  anchor text that displays a URL must agree with its href. Catches
  display/target divergence that live link crawls pass over because the
  href resolves while the visible citation is wrong.
- `ref-rfc` (WARN, new class): an `[RFCnnnn]` references entry's label,
  body-text number, and ietf.org / rfc-editor.org URL number must agree,
  compared as integers so zero-padded canonical URLs agree with unpadded
  labels. Excuse vocabulary for obsoletes/supersedes/updated-by phrasing.
- `boilerplate-dup` (WARN, new class): the template's "send comments"
  status paragraph appears exactly once. Mirrored to the nide rules file
  as `OASIS-COMMENTS-PARA-DUP`; the other two criteria compare two
  captured values and stay pub-check-only (`pub-check/rules/README.md`).

Fixes:

- `run()` invoked several checks repeatedly (residue twice, image-policy
  twelve times), so single defects were reported as doubles in shipped
  validation reports. Call list deduplicated; `Findings.add` suppresses
  identical repeats as a backstop.
- `stage-token` no longer warns on Previous-version cover links that
  correctly carry the linked publication's own approved stage token
  (`cn01` for a cnd draft, `cs01` for a csd draft).
- The check counts shown in the architecture diagrams were corrected to
  match `--list-checks` rather than a hardcoded figure.

Validation: 12-package regression corpus byte-diffed before and after
(zero new findings, exit codes unchanged); two independent adversarial
review passes before merge.

## v1.0.1 - 2026-07-24

Commits `34a1067`, `d4642be`: architecture diagrams and their PNG exports
corrected to the actual 165-check / 55-class inventory (stale hardcoded
counts). No criteria changes.

## v1.0.0 - 2026-07-24

Commit `01b87ff`: initial public release of the repository as the
self-contained master for the OASIS publication acceptance criteria.
**165 checks across 55 classes**: `oasis_pub_check.py` (the executable
gate), the generated criteria catalog `CHECKS.md`, the policy authority
mapping (`AUTHORITIES.md`, `authorities.yaml`), the nide rules bridge
(`pub-check/rules/`), the manifest contract, the CSAF / CSAF-CVRF
regression corpus, and the consumer GitHub Action. Earlier iterations
(91/92-check era and up) predate this repository's public history and are
recorded in the internal working history only.
