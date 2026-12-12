<!--
Copyright 2025-2026 OASIS Open
SPDX-License-Identifier: Apache-2.0
Authored by Michael Coletta, Technical Advisor to OASIS Open.
-->

![OASIS Publication Assurance](assets/hero.png?v=194)

<p align="center">
  <a href="LICENSE"><img alt="Code: Apache-2.0" src="https://img.shields.io/badge/code-Apache--2.0-2c4a8a"></a>
  <a href="NOTICE"><img alt="Criteria prose: OASIS verbatim-only" src="https://img.shields.io/badge/criteria_prose-OASIS_verbatim--only-446CAA"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3776ab">
  <img alt="Dependencies: stdlib only" src="https://img.shields.io/badge/dependencies-stdlib_only-2f9e44">
  <img alt="Checks: 194 individual, 63 classes" src="https://img.shields.io/badge/checks-194_individual_%C2%B7_63_classes-f08c00">
  <img alt="Regression corpus: 12 packages" src="https://img.shields.io/badge/regression_corpus-12_packages-6741d9">
</p>

**Author: Michael Coletta, Technical Advisor, OASIS Open**

**Setup guide for TC repositories: [Adoption guide](docs/ADOPTING.md)** (three steps, about five minutes)

Before a TC Specification is published to `docs.oasis-open.org`, it is run
through the publication acceptance checks. This repository contains the
current, actively maintained set of those checks (`oasis-pub-check`). For TC
convenience, it also provides example GitHub workflows to add to a TC's own
repository, so the TC can validate a draft before submitting it to OASIS for
publication. Run them before your TC votes, and fix what they find while the
document is still yours to change.

---

## Quick start

`oasis-pub-check` is one Python file (`pub-check/oasis_pub_check.py`), standard
library only, no install, no config. `<package>` is a stage directory or a
`.zip`. **Exit `0` means publishable**, `1` means blockers, `2` means the
target could not be read. Two ways to run it:

### 1. On your machine

```bash
git clone --depth 1 --branch v1.17.2 https://github.com/OASIS-Docs/publication-assurance
python3 publication-assurance/pub-check/oasis_pub_check.py <package>
```

Add `--json` for machine-readable output, or `--emit-manifest` to also
write the two release manifests: `manifest.json` and the `<stem>-manifest.txt`
Work Product Manifest File.

![oasis-pub-check output](assets/gate.png?v=194)

### 2. In your TC repo on GitHub

1. **Workflow file:** add `.github/workflows/pub-check.yml`, a short
   workflow that calls this repository as a pinned Action, with your
   package path as `target`.
2. **Report page** (optional): serve the `pubcheck-reports` branch with
   GitHub Pages.
3. **First report:** push, then open the report from the links in the job
   summary (PDF and Markdown; HTML once Pages is on). A blocker fails the
   build unless you run report-only (`fail-on-blockers: false`); warnings
   never do.

The [adoption guide](docs/ADOPTING.md#quick-start) has the steps in full with
the workflow to copy, how to read the report, and the reference: every
input and output, Markdown rendering before the checks, report-only runs,
several documents in one repository, fork pull requests, pinning and
upgrades, and troubleshooting.

### Reading the result

The job summary opens with the outcome in one line, "Publishable" or "Not
publishable: N blockers, M warnings", then a table of the blockers: where each
one is (file and line), what is wrong in plain English, and how to fix it. On
a pull request the same findings are marked on the changed lines, and one
comment, updated on every run, carries the table and what was fixed since the
last run. See [What a committee sees](docs/ADOPTING.md#what-a-committee-sees).

### Finding the report

Each run commits its report files to the `pubcheck-reports` branch and
opens the job summary with labelled links to them (PDF, Markdown, the
run's folder, and the HTML report, which renders as a page once GitHub
Pages serves the branch). Where the links appear, the branch layout, the
URL shapes and what happens when nothing is published are in
[Step 3: First report](docs/ADOPTING.md#step-3-first-report) and
[Report branch layout](docs/ADOPTING.md#report-branch-layout) of the adoption guide.

---

## The documents

The same guides are published as the repository's
[wiki](https://github.com/OASIS-Docs/publication-assurance/wiki), arranged by
what a TC editor wants to do. The wiki is generated from these files on every
change to `main`, so the files here remain the source.

| File | Open it when |
|---|---|
| **[Adoption guide](docs/ADOPTING.md)** | TC setting the checks up in its own repository: the three-step quick start, reading the report, and every option. |
| **[TC guide](PUBLICATION-QUALITY.md)** | Editor or chair who wants the whole picture: both review layers, all 15 audit checks, a worked example. **Start here for the review model.** |
| **[Checker reference](pub-check/README.md)** | A summary, by check class, of what the checker covers, with severities and the regression corpus. |
| **[Check catalog](pub-check/CHECKS.md)** | A check reported a result and you want its exact definition. Full catalog, generated from the code. |
| **[Worked examples](docs/WORKED-EXAMPLES.md)** | A finding you have not met before: recent CSAF and DMLex cases, each with the message, what it meant and the fix at source. |
| **[Pipeline command reference](TRANSFORMS.md)** | Building from Markdown and want the pipeline command by command. |
| **[Markdown edition of a DocBook specification](docs/MARKDOWN-EDITION.md)** | A Markdown edition of a DocBook specification, as one more output of its source (the `docbook-markdown` action). |
| **[Convert and verify](docs/CONVERT-AND-VERIFY.md)** | The whole check of a converted specification in one GitHub workflow to copy: convert, render, verify the HTML and PDF against the published originals, run the OASIS publication checks, build page pairs for review. |
| **[Learning from check records](harvest/README.md)** | You run the publication checks often and want the records of those runs turned into candidate improvements to the checks. |
| **[Policy authorities](pub-check/AUTHORITIES.md)** | The OASIS rule behind a check, quoted verbatim with its source. The criterion-to-clause map. |
| **[Example Validation Report](examples/eox-core-v1.0-csd01/README.md)** | A real Validation Report from a live publication. |

---

## Areas covered by the checks

The 194 individual checks (63 check classes; `--list-checks` asserts that
inventory against the code) cover six areas:

- **Naming and stages**: stage tokens, version directories, filename
  conventions, live revision-collision probing, case sensitivity
- **Front matter and links**: This/Latest URL consistency, internal anchors,
  cited-but-missing files, link-target mismatches, double-slash paths,
  dead `lists.oasis-open.org` addresses
- **Content residue**: editor placeholders, stale headers, working titles,
  bare URLs that pandoc turns into links on its own
- **Rendering and sync**: PDF-vs-source sync, embedded fonts vs the
  package's own stylesheet, printed body text size vs the declared size, image
  policy and figure width, page numbers in the PDF's contents, code blocks
  published unchanged from the Markdown, Word and ODT source fidelity
- **Template and policy**: required sections, the TC Process Conformance
  requirement, RFC 2119/8174 citation
- **Package hygiene**: junk files, symlinks, schema `$id` vs publish path,
  manifest sha256, ODT container integrity

Every expectation is derived from the package itself (its own front matter, its
own CSS, its own schema `$id`s). The criteria come from OASIS publication work
across CSAF, KMIP, PKCS#11, OpenEoX, NIEM, Akoma Ntoso and LegalDocML, DMLex,
UBL, Electronic Court Filing, STIX, OSLC, Virtio, DPS, ACAL, and OpenDocument,
in every authoring format those TCs use. Each check is sourced from written
OASIS policy (the TC Process, Naming Directives v1.7, and the TC Handbook) or a
correction round in that work, and is calibrated against a regression corpus of
submissions in their original received form, and against a known-bad release
candidate whose blocker set TC Administration had already established by hand.

## Criteria sources

![How a criterion is sourced from policy](assets/authority.png?v=194)

Every acceptance criterion cites the rule it enforces. 98 of the 194 checks
trace to a verbatim clause in the policy corpus; the rest are operational
rules from correction rounds. The full criterion-to-clause map, with the exact
quoted text and its source, is [`AUTHORITIES.md`](pub-check/AUTHORITIES.md).

**The policy corpus is in this repository.** It is
[`pub-check/corpus/`](pub-check/corpus/): 25 source pages fetched on 21 July
2026, each with its sha256 in `MANIFEST.json`, alongside the condition-to-criterion
map (`crosswalk.json`) and the criteria (`criteria.yaml`). You do not have to
take the catalog's word for any of it, and neither does CI:
`tests/test_authorities.py` checks every digest against its file, every quote as
a verbatim substring of the page it cites, and every crosswalk entry against the
tool's own registry, on every run.

## Validation and audit

![Validation and audit dovetail](assets/architecture/validation-audit-dovetail.png?v=194)

Your TC runs oasis-pub-check in its own CI. It evaluates all 194 conditions and
reports each as the value the tool pulled from the package next to the value it
was compared to, both in full. TC Administration
re-runs the identical code at intake (checklist step 4b) and adds the
15 mandatory audit checks, which only a person or a live check can do: byte identity
against the published site, render class against the TC's own precedent, the
live roster, directory index chains, announcement channels, and an independent
adversarial verifier. Both reports are filed to the TC's ticket and the
internal audit record.

If the package includes a `manifest.json` conforming to
[pub-check/manifest-schema.json](pub-check/manifest-schema.json) (per file:
sha256 and role; plus source commit and tool versions), OASIS intake can verify
it directly: the TC's build records what it produced, the publication checks
verify it against the criteria, and the manifest lets every later step verify both.

## Interoperation with nide

The acceptance criteria are also consumed at authoring time.
[Stefan Hagen](https://github.com/sthagen)'s
[`nide`](https://codes.dilettant.life/docs/nide/) engine, which several TCs use
to author and build their specifications, reads the shared
[`oasis.rules.yaml`](pub-check/rules/oasis.rules.yaml) via `extends: oasis` and
runs the source-expressible rules with `nide quality` before the TC votes, then
emits a `nide-manifest` that pub-check hash-verifies at intake. A green
`nide quality` run at authoring time predicts a green intake run, and the
manifest lets intake confirm the published bytes match the build the TC
approved.

![How pub-check dovetails with nide](assets/architecture/nide-bridge.png?v=194)

## Repository structure

<details>
<summary>Full layout</summary>

```
publication-assurance/
├── CHANGELOG.md                     # Versioned audit trail: which issue drove which criteria
├── action.yml                       # The drop-in GitHub Action a TC calls in one step
├── pub-check/                       # The acceptance criteria
│   ├── oasis_pub_check.py           #   194 individual checks in 63 classes, stdlib only
│   ├── CHECKS.md                    #   the acceptance criteria catalog, generated from the code
│   ├── AUTHORITIES.md               #   the criterion-to-clause map (verbatim OASIS policy)
│   ├── render_checks_md.py          #   the generator (keeps CHECKS.md in sync)
│   ├── manifest-schema.json         #   provenance manifest contract
│   ├── authorities.yaml             #   the authority map as data (source of the 98 figure)
│   ├── crosswalk.json               #   condition -> acceptance criterion, both directions checked
│   ├── criteria.yaml                #   the acceptance criteria themselves, with their quotes
│   ├── corpus/                      #   the 25 snapshotted policy pages + MANIFEST.json (sha256)
│   ├── render_summary.py            #   the Step Summary renderer the Action calls
│   ├── tc_view.py                   #   outcome line, what-to-fix tables, annotations, PR comment
│   ├── plain_language.py            #   plain-English text for every check class
│   ├── validation_report.py         #   the full Validation Report from one --json run
│   ├── publish_report.py            #   commits a run's reports to the pubcheck-reports branch
│   ├── advance_stage.py             #   cuts the next stage of a Markdown spec (dry run by default)
│   ├── rules/                       #   oasis.rules.yaml, the criteria as data for nide
│   └── README.md                    #   checks, severities, corpus (canonical criteria)
├── verify/                          # An edition vs what was published, word for word
│   ├── verify_md.py                 #   Markdown and its HTML vs the published HTML (stdlib + pandoc 3.x)
│   ├── verify_pdf.py                #   the rendered PDF vs the published PDF (stdlib + poppler)
│   └── annotate.py                  #   a verifier's verdict as a GitHub Actions annotation
├── converters/docbook-to-markdown/  # DocBook to OASIS Markdown, then verify_md
│   ├── build.sh                     #   resolve, prebuild, convert, copy images, verify
│   ├── docbook2md.py                #   the converter (stdlib)
│   └── profiles/dmlex/              #   what is specific to one specification (DMLex first)
├── render/                          # Render, stage and check one Markdown specification
│   ├── render.sh                    #   step 1, step 2's print styles, Chrome, contents pages
│   │                                #   (.github/src/pipeline/toc_pages.py), check the package
│   ├── footer.py / print_pdf.mjs    #   the published PDF footer, read from the document
│   ├── compare.mjs                  #   published and rendered HTML side by side at anchors
│   ├── review_pairs.py              #   PDF page pairs for a reviewer, a planted fault, the grade
│   └── render_checks.py             #   the PDF as it looks: cover logo, error text, page size, footer, fonts, cover layout
├── harvest/                         # Learn from every run: records in, candidate check improvements out
│   └── harvest.py                   #   re-runs the checks on recorded packages, reads audits and adjudications
├── docbook-markdown/action.yml      # The one-step action for a DocBook specification's Markdown edition
├── docs/ADOPTING.md                 # Adoption guide: the publication checks in a TC's own repository
├── docs/MARKDOWN-EDITION.md         # A Markdown edition of a DocBook specification (the docbook-markdown action)
├── docs/CONVERT-AND-VERIFY.md       # Convert, render, verify and check in one GitHub workflow, with screenshots
├── docs/WORKED-EXAMPLES.md          # Findings from recent publications and the fix at source for each
├── docs/images/                     # The screenshots the guides use
├── docs/wiki/                       # The wiki's Home, sidebar and footer (the wiki is generated)
├── PUBLICATION-QUALITY.md           # The TC-facing guide: both layers, all checks
├── examples/                        # Worked example + the regression corpus
│   ├── consumer-workflow.yml        #   the drop-in TC workflow (copy this)
│   ├── consumer-workflow-matrix.yml #   a multi-package caller that uploads the reports
│   ├── converting-workflow.yml      #   the convert-and-verify caller (copy this to convert and verify)
│   ├── docbook-markdown-workflow.yml #  the docbook-markdown caller
│   ├── eox-core-v1.0-csd01/         #   the Validation Report from a publication
│   ├── csaf/                        #   archived CSAF work products (v2.0 lineage, v2.1 csd01)
│   └── csaf-cvrf/                   #   archived CSAF-CVRF v1.2 work products
├── tests/                           # The criteria's own regression suite (pytest)
│   ├── conftest.py                  #   loads the checker by path, copies corpus fixtures
│   ├── test_advertised_counts.py    #   the counts in the docs and diagrams vs the registry
│   ├── test_authorities.py          #   corpus digests, verbatim quotes, crosswalk vs registry
│   ├── test_cli_smoke.py            #   the CLI contract: exit codes, --json, --list-checks
│   ├── test_delivery_items.py       #   delivery-item selection on a deployed tree
│   ├── test_manifest_emitter.py     #   Work Product Manifest File emitter
│   ├── test_markdown_renders.py     #   the shipped markdown renders as prose, not as HTML
│   ├── test_output_is_deterministic.py #  the same package gives the same report every run
│   ├── test_pdf_command.py          #   the wkhtmltopdf argument vector, token for token
│   ├── test_stage_uri_live.py       #   the live-URI probe: what blocks, what stays INFO
│   ├── test_verify_md.py            #   the verifier on DMLex v1.0 OS, and on altered copies
│   ├── test_verify_pdf.py           #   the PDF verifier: unnumbered contents, list letters, footers
│   ├── test_review_pairs.py         #   page pairs, and a grader invented lines cannot pass
│   ├── test_render_checks.py        #   the rendering checks on the published ODF v1.4 Errata 01 and its OASIS Standard
│   ├── test_pdf_render_hook.py      #   pub-check reports the rendering checks, and says when they did not run
│   ├── test_docbook_to_markdown.py  #   DMLex DocBook to the committed Markdown, byte for byte
│   ├── test_render.py               #   DMLex rendered: footer, contents pages, check, compare
│   ├── test_step1_fidelity.py       #   step 1's own HTML of DMLex against the published page
│   ├── test_toc_pages.py            #   contents page numbers against where headings print
│   ├── test_html_code_sync.py       #   code blocks published unchanged from the Markdown
│   ├── test_pdf_toc_pages.py        #   pub-check's contents page-number check
│   ├── test_stage_vocabulary.py     #   every accepted stage token has a source
│   ├── test_harvest.py              #   run records in, candidates out
│   └── fixtures/                    #   hand-built defect trees (the corpus supplies the rest)
├── TRANSFORMS.md                    # The pipeline, command by command (canonical criteria)
├── assets/                          # The diagrams (SVG sources and rendered PNGs)
├── .github/
│   ├── src/                         # Pipeline source (pandoc + BeautifulSoup post-processing,
│   │                                #   HTML preprocessor, wkhtmltopdf renderer)
│   ├── scripts/                     # Entry points used by the workflows, including build_wiki.py
│   ├── styles/                      # OASIS markdown-styles CSS lineage (v1.1 → v1.8.1)
│   └── workflows/                   # ci (this repo's own test suite), step_1 (MD→HTML),
│                                    #   step_2 (HTML→PDF), step_3 (zip), pub-check (the
│                                    #   publication checks), make-manifest (the release manifests),
│                                    #   convert-and-verify (the reusable workflow TCs call),
│                                    #   gate-change-review (a checker change records its review),
│                                    #   move-v1 (moves the v1 tag to each release),
│                                    #   wiki (publishes the guides to the wiki)
├── LICENSE                          # Apache-2.0 (software tier)
└── NOTICE                           # The three-tier IP statement
```

</details>

## Test suite

A defect in the checks mis-grades somebody's publication, so `tests/` is the
regression net: a fixture per fixed defect, plus smoke coverage over the CLI
contract that `gate.py`, the composite action and the publication runbook
depend on.

The checker itself is stdlib-only. The tests need packages the checker does
not, and none is on the system Python, so use a venv. These are the packages
CI installs:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pytest beautifulsoup4 PyYAML requests pillow
# bs4 and requests: the pipeline; PyYAML: the criteria; Pillow: review_pairs.py
pip install pymupdf    # the rendering checks (render/render_checks.py), the PDF type-scale and Validation Report PDF tests
pytest tests/ -v                                    # the full suite
pytest tests/test_delivery_items.py -v              # one file
pytest tests/test_delivery_items.py::test_index_html_is_never_selected_as_the_delivery_item
```

Some tests also run external tools: pandoc 3.8.2.1 (the release the
`verify_md.py` fixtures were made with), wkhtmltopdf, Chrome and poppler. A
test whose tool is missing is skipped. CI installs the tools and sets
`REQUIRE_PANDOC`, `REQUIRE_WKHTMLTOPDF`, `REQUIRE_CHROME` and
`REQUIRE_CONVERTER` where they apply, so a missing tool there fails the run.
A test that reads docs.oasis-open.org is skipped when the site cannot be
reached.

The suite runs on every push and pull request
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)), and a failing run
blocks.

Fixtures come from the archived CSAF corpus under `examples/` wherever a
realistic package is needed. `tests/conftest.py` copies a corpus stage
directory into a `tmp_path` per test rather than duplicating multi-megabyte
artifacts under `tests/fixtures/`; the corpus is read, never modified.

## Key technologies

Python 3.10+ · Pandoc · BeautifulSoup4 · Prettier · wkhtmltopdf and headless
Chrome with CSS Paged Media (publisher-toolkit prints with either) · GitHub Actions ·
poppler (`pdftotext`/`pdffonts`, optional, for the PDF cross-checks)

## License

Three tiers, stated precisely in [NOTICE](NOTICE):

1. **Software** (the document-processing pipeline under `.github/`, the
   publication checks under `pub-check/`, the verifier, converters, renderer
   and harvester under `verify/`, `converters/`, `render/` and `harvest/`,
   the composite action, and the tests) is licensed under the
   [Apache License, Version 2.0](LICENSE).
   Copyright OASIS Open. Authored by Michael Coletta, Technical Advisor to
   OASIS Open. Every source code file carries an SPDX header.
2. **Acceptance-criteria documentation** (`TRANSFORMS.md`,
   `PUBLICATION-QUALITY.md`, `pub-check/README.md`, and the generated
   `pub-check/CHECKS.md`) is Copyright OASIS Open, All Rights Reserved:
   verbatim distribution is permitted with notices retained; derivative
   works require prior written authorization from OASIS Open. These
   documents are the canonical statement of the OASIS publication
   acceptance criteria. Other documents that carry their own "All Rights
   Reserved" notice are governed by that notice.
3. **OASIS material reproduced for testing and reference** keeps its own
   published OASIS copyright, IPR, and license notices; nothing in this
   repository relicenses it. That covers the archived specification
   packages (`examples/csaf/`, `examples/csaf-cvrf/`), the specification
   text in `tests/fixtures/` and `.github/src/test/`, the policy snapshots
   in `pub-check/corpus/`, and the OASIS specification stylesheets under
   `.github/styles/` and `.github/custom_layout/`. NOTICE names the source
   of each.

The OASIS name and logo are trademarks of OASIS Open.

---

**Repository maintained by**: Michael Coletta, Technical Advisor, OASIS Open  
**Contact**: michael.coletta@oasis-open.org (OASIS TC Administration)  
**Documentation**: the [TC guide](PUBLICATION-QUALITY.md) for the full picture, the [pipeline command reference](TRANSFORMS.md), the [checker](pub-check/) for the publication checks, and the [wiki](https://github.com/OASIS-Docs/publication-assurance/wiki), which arranges all of them by task

---

**The documentation set:** [Adoption guide](docs/ADOPTING.md) · [Markdown edition of a DocBook specification](docs/MARKDOWN-EDITION.md) · [TC guide](PUBLICATION-QUALITY.md) · [The checker](pub-check/README.md) · [Check catalog](pub-check/CHECKS.md) · [Example Validation Report](examples/eox-core-v1.0-csd01/README.md) · [Worked examples from recent publications](docs/WORKED-EXAMPLES.md) · [Pipeline command reference](TRANSFORMS.md) · [Architecture diagrams](assets/architecture/README.md)
