"""Keep retired wording and provider preferences out of live instructions."""

import re

from tests.test_retired_terms import ROOT, _scan_files


ROOT_FILES = {"AGENTS.md", "CLAUDE.md", "README.md", ".github/scripts/merge_guarded.sh"}
PROVIDER_PREFERENCE = re.compile(
    r"\b(?:prefer|use|choose|select|require)\b[^.!?\n]*\b(?:different|same|another|other|second)\s+provider\b",
    re.IGNORECASE,
)

# Match full lines so another rule in one of these files still fails.
ALLOWED_LINES = {
    ".github/scripts/merge_guarded.sh": {
        '  || die "the agent-review status has no description; it must name the reviewer vendor/model and tier"',
        '  || die "the agent-review description does not name reviewer=<vendor>/<model>"',
    },
    "template/tools/merge_guarded.py": {
        "     and `reviewer=<vendor>/<model>`, and the tier is not below the floor that `review_tier.compute_tier`",
        '        raise ValueError("the agent-review description does not name reviewer=<vendor>/<model>")',
    },
    # Seeded model ids are fixture data used by the evaluator and its tests.
    "template/tools/eval_harness.py": {
        '_BUILD_AGENT = "example-vendor/builder-model"',
        '_REVIEW_AGENT = "other-vendor/reviewer-model"',
    },
}


def test_no_vendor_wording_in_live_instructions():
    hits = []
    for path, text in _scan_files(ROOT):
        if path not in ROOT_FILES and not path.startswith(("template/", "docs/maintainers/")):
            continue
        if path.startswith("docs/maintainers/release-notes/"):
            continue
        allowed = ALLOWED_LINES.get(path, ())
        for number, line in enumerate(text.splitlines(), 1):
            if line not in allowed and ("vendor" in line.casefold() or PROVIDER_PREFERENCE.search(line)):
                hits.append(f"{path}:{number}")
    assert not hits, "vendor wording or provider preference found outside the allowlist:\n" + "\n".join(hits)
