<!--
Copyright (c) OASIS Open 2026. All Rights Reserved.

This document may be copied, published, and distributed to others without
restriction, provided it is reproduced verbatim and this notice is retained.
Derivative works of this document are not permitted without prior written
authorization from OASIS Open, other than translation into languages other
than English. This document is the canonical statement of the publication
acceptance criteria it describes; the accompanying software is separately
licensed under the Apache License 2.0 (see LICENSE at the repository root).
Author: Michael Coletta, Technical Advisor to OASIS Open.
-->

# Publication quality: validation and audit of a specification

**Author: Michael Coletta, Technical Advisor, OASIS Open**

This is the guide for TC editors and chairs. It explains what happens to a
work-product package between "the TC is ready to vote" and "the publication
is live and verified on docs.oasis-open.org", and what your TC can run for
itself before submitting.

Quality control runs in two layers. Your TC runs the first; TC
Administration runs the second.

![How the two layers dovetail](assets/architecture/validation-audit-dovetail.png?v=194)

## The two layers

**Layer 1 is validation: the acceptance criteria, run as code.** A single
Python file, [`pub-check/oasis_pub_check.py`](pub-check/oasis_pub_check.py), runs the
acceptance checks against your package: the files you are about to submit,
exactly as you would submit them. The set grows, so `--list-checks` reports
the live count and the [check catalog](pub-check/CHECKS.md) is the generated
inventory. Every condition is reported; one that does not apply to your
package's source format, or whose prerequisite is absent, reports NA with the
reason. It needs no configuration, because every expectation is derived from
the package itself: its own front matter, its own CSS, its own schema
`$id`s, its own directory path. It reads your files and changes none of
them, unless you ask for the manifests with `--emit-manifest`. Four of the
checks reach the live site, to see whether the stage you are submitting is
already published and whether the URLs on your cover retrieve;
`PUB_CHECK_OFFLINE=1` turns those four off.

You run this layer. Put it in your repository's CI, or run it by hand before
the TC votes. A package that exits 0 is publication-clean: the vote happens
on a document that will not bounce back for filename fixes, dead anchors, or
stale front matter.

**Layer 2 is the publication audit.** When TC Administration publishes your
package, the publication event itself is audited: 15 mandatory checks, each
requiring recorded evidence, covering the things no package-level tool can
see:

- byte identity between the live site and the repository
- the rendering against your TC's own precedent
- the chairs in the front matter against the live roster
- every directory index in the chain
- all four announcement channels at their destinations

An independent adversarial verifier, briefed to refute the publication,
must pass before the audit closes.

**The dovetail.** Step 4b of the intake checklist is: re-run oasis-pub-check, on
our side, with the identical code, and triage every finding. Your entire
194-check validation layer fits into the audit as a single step. Both sides
run the same code, so acceptance is mechanical on both ends. Your green run
predicts our green run; TC Administration still runs its own.

![The OASIS publication quality stack](assets/architecture/two-layer-stack.png?v=194)

## Layer 1: the checks

Each check comes from a clause of written OASIS policy or from a correction
round on a real publication. Four of the correction rounds behind the set:

- a `TODO: add the link.` that went live and stayed for years
- a lowercase citation that 404ed on the case-sensitive host
- a PDF rendered from an older draft than the HTML beside it
- a self-referential symlink that a deploy materialized into 41 nested
  directories

The check set is the accumulated record of those correction rounds, plus the
publication pipeline's own lint registry, calibrated against a regression
corpus of 12 archived CSAF and CSAF-CVRF packages in their original received
form.

The checks group into six areas:

![pub-check validation flow](assets/gate.png?v=194)

| Area | Checks | What it protects |
|---|---|---|
| Naming and stages | 41 | stage tokens per the current [Naming Directives](https://docs.oasis-open.org/specGuidelines/ndr/namingDirectives.html), version directories, delivery filenames, multi-part numbering, permitted characters, the Version identifier in the title, live revision collisions |
| Front matter and links | 46 | This/Previous/Latest stage URL blocks, whether the cited previous-stage document actually retrieves, internal anchors, cited-but-missing files, dead mail addresses, link-target mismatches, URI aliasing |
| Content residue | 18 | editor TODOs, placeholder sections, unresolved Authors, stale pandoc headers, pandoc caption syntax printed as text, working titles |
| Rendering and sync | 42 | The PDF as it looks (the OASIS logo on the cover, no error text in place of a reference, one page size, the footer on every page), PDF built from the same revision as the HTML, embedded fonts vs the package's own CSS, printed body text size vs the declared size, image policy and figure width, page numbers in the PDF's contents, code blocks published unchanged from the Markdown, Word render fidelity |
| Template and policy | 24 | required front-matter sections, the [TC Process](https://www.oasis-open.org/policies-guidelines/tc-process/) Conformance requirement and clause stability, RFC 2119/8174 citation, the public-review companion files |
| Package hygiene | 23 | junk files, recursive symlinks, schema `$id` vs publish path, manifest sha256, XML namespace form, ODT container integrity |

The six areas partition all 194 conditions: `pub-check/render_checks_md.py`
asserts that every check class sits in exactly one area and that the areas sum
to the registry total, and `tests/test_advertised_counts.py` pins the six
figures above against the registry.

Every finding carries a severity. **BLOCKER** means the package cannot
publish until it is fixed (exit 1). **WARN** means publishable, flagged for
the record, and often a must-fix before a later stage. **INFO** is recorded,
no action required.

The full catalog, one row per condition with the exact value the tool pulls
and what it compares that value against, is
[`pub-check/CHECKS.md`](pub-check/CHECKS.md). It is generated from the
tool's own condition registry, and `--list-checks` reports the counts from
the code.

98 of the 194 conditions trace to a verbatim clause of written OASIS policy.
[`pub-check/AUTHORITIES.md`](pub-check/AUTHORITIES.md) gives the clause for
each, and the corpus those clauses were quoted from ships beside it in
[`pub-check/corpus/`](pub-check/corpus/), hashed, so your TC can check any of
them. The other 96 are operational rules from correction rounds, with no
single written clause behind them; `pub-check/crosswalk.json` says which are
which.

The standard applies to the output, whatever your TC authors in: conformant
HTML and PDF at the canonical URLs, with the authoritative source alongside. Each
source format then brings its own add-ons. A markdown package gets the
markdown checks. A DOCX-native package (KMIP and PKCS#11 style) skips those
and gets the Word render-fidelity checks instead. An ODT package carries the
`.odt` as its authoritative source, which is how the OpenDocument TC
publishes. A package authored in DocBook/XML or LaTeX runs the
format-agnostic output and package suites.

## Layer 2: the 15 audit checks

The publication audit is recorded as a machine-validated JSON record; the
human-readable report is rendered from it. The verdict is computed from the
check results and findings. These are the
checks, in the order they appear in every audit record:

| Check | What it verifies |
|---|---|
| 1 | Repository match: the bytes on the live site equal the pushed repository HEAD |
| 1a | Differences from the repository: any HTML difference (for example CDN rewrites) is diffed and classified |
| 2 | Render class vs precedent: the rendering matches the TC's own prior publications, same toolchain, same look |
| 3 | Front matter against live facts: chairs and editors against the live roster, the companion documents, and the request ticket |
| 3a | Stage name per the current Naming Directives; no revision collision on the live site |
| 4 | Index chain: every directory listing from the TC root down to the stage directory lists the publication |
| 5 | Zip and manifest: the archive is byte-identical to the tree, no junk members, all extras present |
| 6a | The allmembers Invitation to Comment was delivered, verified at the destination |
| 6b | The TC's own community post is live |
| 6c | The TC's comment-facility community post is live |
| 6d | The public review is discoverable in the open-reviews feed |
| 6e | The www news post is live, when the stage warrants one |
| 6f | The TCADMIN ticket carries the complete verified-link record |
| 7 | Independent adversarial verifier: a fresh reviewer with a mandate to refute the publication. The audit is not done until this check passes |
| 8 | Visual inspection: the live cover page and every directory listing are screenshotted and reviewed |

Checks that do not apply to a given stage (a news post for an early-stage
draft, for example) are recorded NA with a stated reason.

## The two reports

Both layers produce a standard report. The Validation Report comes from the
TC's own run as well as from intake: the GitHub action renders it on every run
and, when the run can write to the repository, publishes it to the
`pubcheck-reports` branch, and
`pub-check/validation_report.py` renders it locally from a `--json` record
(the [adoption guide](docs/ADOPTING.md) has both). TC Administration renders it
again at intake, from the identical checks, and files it with the Publication
Audit Report to your TCADMIN ticket and to the TC's `_audit/` record:

- **The Validation Report** itemizes every condition: the condition
  verified, the value the tool pulled from your package, the value it was
  compared against, and the result. A condition that could not be evaluated
  (no network, no `pdftotext`, no manifest present) reports NA with the
  reason.
- **The Publication Audit Report** carries a table of the 15 audit checks with
  the recorded evidence for each, any findings with severity and impact,
  and the computed verdict. This one is a TC Administration operational
  record of the publication event; you receive it on your ticket.

## A worked example: OpenEoX EoX-Core v1.0 CSD01

The [`examples/eox-core-v1.0-csd01/`](examples/eox-core-v1.0-csd01/)
directory contains the Validation Report for the publication, the
[OpenEoX EoX-Core v1.0 CSD01](https://docs.oasis-open.org/openeox/eox-core/v1.0/csd01/eox-core-v1.0-csd01.html)
of 13 July 2026, filed on
[TCADMIN-4725](https://issues.oasis-open.org/browse/TCADMIN-4725).

The release candidates of that publication show what Layer 1 catches before
a vote. The TC's first release candidate carried 13 blockers, the set TC
Administration had found by hand. The third release candidate ran clean,
was published, and its validation report records zero blockers, 12 warnings
and 9 informational notes, each triaged in the report header. Two rows from
the observed-vs-expected table:

| Check | Condition verified | Value pulled (observed) | Compared against | Result |
|---|---|---|---|---|
| stage-name | Stage token is a recognized current stage | stage_directory: csd01 | valid stage set: wd, csd, cs, cnd, cn, os, ps, psd, pn, pnd, errata | PASS |
| residue | No 'Will be filled in' placeholders (early-stage tolerated, must resolve before CS) | 'Will be filled in' placeholder present in markdown and in html | the phrase 'Will be filled in' must not occur | WARN x2 |

The TC included acknowledgment placeholders deliberately at CSD stage, the
tool recorded it, the triage noted it must clear before CS, and nobody had
to exchange an email about it.

[docs/WORKED-EXAMPLES.md](docs/WORKED-EXAMPLES.md) has more recent cases from
CSAF v2.1 and the DMLex Markdown edition, each with the finding, what it meant
and the fix at source.

## Running the checks

```bash
# against a stage directory
python3 pub-check/oasis_pub_check.py openeox/eox-core/v1.0/csd01/

# against a submission zip
python3 pub-check/oasis_pub_check.py eox-core-1.0-csd-01-20260713-rc3.zip

# machine-readable
python3 pub-check/oasis_pub_check.py <target> --json

# the check inventory, asserted from the code itself
python3 pub-check/oasis_pub_check.py --list-checks

# write the release manifests (manifest.json + the Work Product
# Manifest File, <stem>-manifest.txt)
python3 pub-check/oasis_pub_check.py <target> --emit-manifest
```

Single file, Python 3.10+, standard library only. `poppler-utils`
(`pdftotext`, `pdffonts`) is optional and enables the PDF cross-checks. In a
TC repository's CI, the checks run through this repository's GitHub action:
[`examples/consumer-workflow.yml`](examples/consumer-workflow.yml) is the
workflow to copy, and the [adoption guide](docs/ADOPTING.md) walks through it.

If your build also emits a `manifest.json` conforming to
[`pub-check/manifest-schema.json`](pub-check/manifest-schema.json) (per-file
sha256 and role, the source commit, the tool versions), intake verification
of your package becomes mechanical: we can prove the files we received are
the files your build produced.

## Adoption

1. Add the workflow from `examples/consumer-workflow.yml`, or run the tool
   by hand before the vote.
2. Fix blockers before the TC votes; the vote then approves a
   publication-clean package.
3. Link the Validation Report from your run (or include the `--json`
   record) with your submission.
4. TC Administration re-runs the identical checks at intake, publishes, audits
   the publication event, and files both reports to your ticket.

Questions, false positives, or checks you think are missing:
michael.coletta@oasis-open.org, or open an issue on
[OASIS-Docs/publication-assurance](https://github.com/OASIS-Docs/publication-assurance).
The check inventory grows as correction rounds surface new failure modes.
The catalog and the advertised counts regenerate from the code, so the
documentation keeps pace with the tool.

---

**The documentation set:** [Repository overview](README.md) · [The checker](pub-check/README.md) · [Check catalog](pub-check/CHECKS.md) · [Example Validation Report](examples/eox-core-v1.0-csd01/README.md) · [Pipeline command reference](TRANSFORMS.md) · [Architecture diagrams](assets/architecture/README.md)
