# Copyright 2026 OASIS Open
# SPDX-License-Identifier: Apache-2.0
# Authored by Michael Coletta, Technical Advisor to OASIS Open.
"""A pull request that changes a check must record an adversarial review.

PR #9 (Sep 2026) exempted stage-uri-live Latest URIs. Its first draft passed
its own tests and CI, and an independent agent then built an input on which
the exemption hid a broken Latest URI. That review happened only because the
author chose to ask for one. `.github/scripts/check_gate_change_review.py`
makes it a condition of merge. Any PR that touches the checker must carry an
`## Adversarial review` section in its body, naming at least one test node id
that the PR adds or modifies, or saying `not applicable: <reason>`.

The fixtures are this repository's own history, found by commit subject
(see by_subject) because commit IDs change when history is rewritten. PR #9's
range runs from "pub-check: accept a cited directory that ships" to "Key the
first-stage exemption on the version root": it changed the checker and added
tests/test_stage_uri_live_first_stage.py, whose
test_a_mis_cited_previous_stage_does_not_hide_a_broken_latest pins the
reviewer's counterexample. "Say in the count test's failure what a false
positive looks like" changed a test and no checker code.
"""

from __future__ import annotations

import importlib.util
import subprocess

import pytest

from conftest import REPO_ROOT

SCRIPT = REPO_ROOT / ".github/scripts/check_gate_change_review.py"


def load():
    spec = importlib.util.spec_from_file_location("gate_review", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def have(rev):
    return subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "-e", f"{rev}^{{commit}}"],
                          capture_output=True).returncode == 0


def by_subject(subject):
    """Full SHA of the one commit on HEAD's history with exactly this subject.

    None when absent or not unique, which skips the module.
    """
    out = subprocess.run(["git", "-C", str(REPO_ROOT), "log", "--format=%H%x00%s", "HEAD"],
                         capture_output=True, text=True)
    hits = [ln.split("\0", 1)[0] for ln in out.stdout.splitlines()
            if ln.split("\0", 1)[-1] == subject]
    return hits[0] if len(hits) == 1 else None


PR9_BASE = by_subject("pub-check: accept a cited directory that ships (package-refs)")
PR9_HEAD = by_subject("Key the first-stage exemption on the version root; let inline code wrap in PDFs")
DOCS_ONLY = by_subject("Say in the count test's failure what a false positive looks like")

pytestmark = pytest.mark.skipif(
    not all(r and have(r) for r in (PR9_BASE, PR9_HEAD, DOCS_ONLY)),
    reason="needs full history: CI checks out with fetch-depth 0")

PR9 = (PR9_BASE, PR9_HEAD)
PINNED = ("tests/test_stage_uri_live_first_stage.py::"
          "test_a_mis_cited_previous_stage_does_not_hide_a_broken_latest")


def verdict(body, rng=PR9):
    return load().evaluate(body, *rng, repo=str(REPO_ROOT))


def test_the_script_exists_and_is_stdlib_only():
    src = SCRIPT.read_text()
    imports = {line.split()[1].split(".")[0] for line in src.splitlines()
               if line.startswith(("import ", "from ")) and "__future__" not in line}
    assert imports <= {"argparse", "ast", "os", "re", "subprocess", "sys"}, imports


def test_pr9_with_its_pinned_counterexample_passes():
    ok, why = verdict(f"Fix.\n\n## Adversarial review\n\nrev agent. Verdict: PASS. "
                      f"Pinned by {PINNED}.\n")
    assert ok, why


def test_pr9_without_a_review_section_fails():
    ok, why = verdict("Fix the first stage.\n\nTests pass.\n")
    assert not ok and "Adversarial review" in why


def test_an_empty_or_na_section_fails():
    for text in ("", "n/a", "none", "Reviewed, looks fine."):
        ok, why = verdict(f"## Adversarial review\n\n{text}\n\n## Other\n")
        assert not ok, text


def test_not_applicable_with_a_reason_passes_and_is_on_the_record():
    ok, why = verdict("## Adversarial review\n\nnot applicable: message text only\n")
    assert ok and "message text only" in why


def test_not_applicable_without_a_reason_fails():
    ok, _ = verdict("## Adversarial review\n\nnot applicable:\n")
    assert not ok


def test_a_node_id_the_pr_did_not_touch_fails():
    ok, why = verdict("## Adversarial review\n\n"
                      "tests/test_cli_smoke.py::test_list_checks_reports_a_registry_in_sync_with_the_ast\n")
    assert not ok and "not added or modified" in why


def test_a_node_id_that_does_not_exist_fails():
    ok, why = verdict("## Adversarial review\n\n"
                      "tests/test_stage_uri_live_first_stage.py::test_no_such_thing\n")
    assert not ok and "does not exist" in why


def test_one_bad_node_id_among_good_ones_fails():
    body = (f"## Adversarial review\n\n{PINNED}\n"
            "tests/test_stage_uri_live_first_stage.py::test_no_such_thing\n")
    assert not verdict(body)[0]


def test_a_pr_that_does_not_touch_the_checker_needs_nothing():
    ok, why = verdict("Docs only.", (f"{DOCS_ONLY}^", DOCS_ONLY))
    assert ok and "does not change" in why


def test_the_cli_exit_code_follows_the_verdict(tmp_path):
    body = tmp_path / "body.md"
    body.write_text("no review here")
    r = subprocess.run(["python3", str(SCRIPT), "--base", PR9[0], "--head", PR9[1],
                        "--repo", str(REPO_ROOT)], env={"PR_BODY": body.read_text(), "PATH": "/usr/bin:/bin"},
                       capture_output=True, text=True)
    assert r.returncode == 1, r.stdout + r.stderr
    r = subprocess.run(["python3", str(SCRIPT), "--base", PR9[0], "--head", PR9[1],
                        "--repo", str(REPO_ROOT)],
                       env={"PR_BODY": f"## Adversarial review\nVerdict: PASS\n{PINNED}",
                            "PATH": "/usr/bin:/bin"},
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# Counterexamples from the independent verification of this change.

def _synthetic(tmp_path, edit):
    """A throwaway clone at PR #9's head with one extra commit made by `edit`."""
    repo = tmp_path / "repo"
    subprocess.run(["git", "clone", "-q", "--no-local", str(REPO_ROOT), str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", PR9[1]], check=True)
    edit(repo)
    g = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org"]
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", "synthetic"], check=True)
    head = subprocess.run(g[:3] + ["rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    return str(repo), head


def _touch_checker(repo):
    p = repo / "pub-check/oasis_pub_check.py"
    p.write_text(p.read_text() + "\n# change\n")


def test_a_comment_only_edit_to_a_test_is_not_a_pin(tmp_path):
    def edit(repo):
        _touch_checker(repo)
        p = repo / "tests/test_cli_smoke.py"
        p.write_text(p.read_text().replace(
            "def test_list_checks_reports_a_registry_in_sync_with_the_ast():\n",
            "def test_list_checks_reports_a_registry_in_sync_with_the_ast():\n    # reviewed\n", 1))
    repo, head = _synthetic(tmp_path, edit)
    ok, why = load().evaluate(
        "## Adversarial review\n\ntests/test_cli_smoke.py::"
        "test_list_checks_reports_a_registry_in_sync_with_the_ast\n", PR9[1], head, repo=repo)
    assert not ok and "not added or modified" in why


def test_an_uncollected_or_empty_test_is_not_a_pin(tmp_path):
    def edit(repo):
        _touch_checker(repo)
        (repo / "tests/helpers_notcollected.py").write_text("def test_x():\n    assert True\n")
        (repo / "tests/test_empty_pin.py").write_text("def test_nothing():\n    pass\n")
    repo, head = _synthetic(tmp_path, edit)
    for node in ("tests/helpers_notcollected.py::test_x", "tests/test_empty_pin.py::test_nothing"):
        ok, why = load().evaluate(f"## Adversarial review\n\n{node}\n", PR9[1], head, repo=repo)
        assert not ok, node


def test_a_node_id_inside_an_html_comment_or_fence_does_not_count():
    for body in (f"## Adversarial review\n\n<!-- {PINNED} -->\n",
                 f"## Adversarial review\n\n```\n{PINNED}\n```\n"):
        assert not verdict(body)[0], body


def test_a_renamed_or_new_checker_module_is_gated(tmp_path):
    def edit(repo):
        (repo / "pub-check/helper_rule.py").write_text("RULE = 1\n")
    repo, head = _synthetic(tmp_path, edit)
    ok, why = load().evaluate("Docs only.", PR9[1], head, repo=repo)
    assert not ok and "Adversarial review" in why


def test_the_shipped_template_with_not_applicable_passes():
    template = (REPO_ROOT / ".github/pull_request_template.md").read_text()
    body = template.rstrip("\n") + "\n\nnot applicable: message text only\n"
    ok, why = verdict(body)
    assert ok and "message text only" in why, why


def test_heading_variants_and_class_node_ids_are_read():
    for head in ("#### Adversarial review", "**Adversarial review**",
                 "## Adversarial review (independent)"):
        assert verdict(f"{head}\n\nVerdict: PASS\n\n{PINNED}\n")[0], head
    assert load().NODE.findall("tests/x.py::TestC::test_y") == [("tests/x.py", "TestC::test_y")]


def test_a_test_that_asserts_through_a_helper_is_a_pin(tmp_path):
    """PR #14's own tests call a module helper that wraps pytest.raises; the
    first build refused them as asserting nothing."""
    def edit(repo):
        _touch_checker(repo)
        (repo / "tests/test_via_helper.py").write_text(
            "import pytest\n\n\ndef refused(x):\n    with pytest.raises(ValueError):\n"
            "        int(x)\n\n\ndef test_bad_number_is_refused():\n    refused('x')\n\n\n"
            "def helper_without_checks():\n    return 1\n\n\n"
            "def test_calls_only_a_non_asserting_helper():\n    helper_without_checks()\n")
    repo, head = _synthetic(tmp_path, edit)
    ok, why = load().evaluate("## Adversarial review\n\nVerdict: PASS\n\n"
                              "tests/test_via_helper.py::test_bad_number_is_refused\n",
                              PR9[1], head, repo=repo)
    assert ok, why
    ok, _ = load().evaluate("## Adversarial review\n\n"
                            "tests/test_via_helper.py::test_calls_only_a_non_asserting_helper\n",
                            PR9[1], head, repo=repo)
    assert not ok


@pytest.mark.parametrize("body", [
    "def chk():\n    if False:\n        assert 0\n\n\ndef test_t():\n    chk()\n",
    "import os\n\n\ndef chk():\n    with open(os.devnull):\n        pass\n\n\ndef test_t():\n    chk()\n",
    "def chk():\n    assert 1 == 1\n\n\ndef chk():\n    pass\n\n\ndef test_t():\n    chk()\n",
    "def chk():\n    assert 0\n\n\ndef test_t():\n    chk = lambda: None\n    chk()\n",
    "import contextlib\n\n\ndef chk():\n    assert 0\n\n\ndef test_t():\n"
    "    with contextlib.suppress(AssertionError):\n        chk()\n",
    "def not_raises():\n    pass\n\n\ndef test_t():\n    not_raises()\n",
])
def test_shapes_that_check_nothing_are_not_pins(tmp_path, body):
    def edit(repo):
        _touch_checker(repo)
        (repo / "tests/test_evasive.py").write_text(body)
    repo, head = _synthetic(tmp_path, edit)
    ok, _ = load().evaluate("## Adversarial review\n\ntests/test_evasive.py::test_t\n",
                            PR9[1], head, repo=repo)
    assert not ok, body


# A review that says FAIL is not passed by naming tests (PR #108, Dec 2026).

@pytest.mark.parametrize("line", [
    "**Verdict: FAIL.** Reviewed at fb368ad by an independent reviewer.",
    "Verdict: FAIL", "verdict = fail", "**Verdict:** FAIL", "Verdict: pending re-review",
    "Verdict: PASS\n\nSecond reviewer. Verdict: FAIL"])
def test_a_review_whose_verdict_is_not_pass_is_refused(line):
    ok, why = verdict(f"## Adversarial review\n\n{line}\n\nPinned by {PINNED}.\n")
    assert not ok and "not PASS" in why, why


@pytest.mark.parametrize("line", [
    "The reviewer gave no verdict line.",
    "The check reads the shape of this section and the verdict. Nothing else.",
    "Verdict: PASS\n\nVerdict: PASS"])
def test_a_review_with_no_verdict_line_or_two_is_refused(line):
    """The second review of 11 Dec 2026: deleting the FAIL line, rather than
    having the reviewer write PASS, used to pass on the test ids alone."""
    ok, why = verdict(f"## Adversarial review\n\n{line}\n\nPinned by {PINNED}.\n")
    assert not ok and ("states no verdict" in why or "states 2 verdicts" in why), why


@pytest.mark.parametrize("line", [
    "**Verdict: PASS.** Reviewed by an independent reviewer.", "Verdict: PASS"])
def test_a_review_whose_verdict_is_pass_is_judged_on_its_tests(line):
    ok, why = verdict(f"## Adversarial review\n\n{line}\n\nPinned by {PINNED}.\n")
    assert ok, why
    ok, why = verdict(f"## Adversarial review\n\n{line}\n\n"
                      "tests/test_stage_uri_live_first_stage.py::test_no_such_thing\n")
    assert not ok and "does not exist" in why


def test_a_verdict_outside_the_review_section_is_not_the_reviews():
    ok, why = verdict(f"## Tests\n\nVerdict: FAIL on the old build.\n\n"
                      f"## Adversarial review\n\nVerdict: PASS. Pinned by {PINNED}.\n")
    assert ok, why


def test_the_rendering_checks_are_gated(tmp_path):
    def edit(repo):
        (repo / "render").mkdir(exist_ok=True)
        (repo / "render/render_checks.py").write_text("RULE = 1\n")
    repo, head = _synthetic(tmp_path, edit)
    ok, why = load().evaluate("Docs only.", PR9[1], head, repo=repo)
    assert not ok and "render/render_checks.py" in why
