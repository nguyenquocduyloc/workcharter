#!/usr/bin/env bash
# Print `proven=true` when the full suite was already green on exactly the files of a merge commit on `main`,
# else `proven=false`. The `test` workflow then leaves the suite out of that push (.github/workflows/test.yml).
#
#   .github/scripts/already_tested.sh <owner/repo> <merge commit>
#
# A pull request run tests the merge of the head with the `main` of that moment. Those are the files of the merge
# commit only when all of this holds, so each point is checked:
#   1. the commit has exactly two parents: the old `main` and the pull request's head;
#   2. the old `main` is an ancestor of the head, so every `main` the head was tested with is in it too;
#   3. the head and the merge commit have the same tree;
#   4. the newest `ci-gate` of the GitHub Actions app on the head completed with success.
# Anything else, a failed read included, prints `proven=false` and the suite runs. Reads only.
set -uo pipefail

repo=${1:?usage: already_tested.sh <owner/repo> <commit>}
sha=${2:?usage: already_tested.sh <owner/repo> <commit>}

no() { echo "already_tested: $1; the suite runs" >&2; echo "proven=false"; exit 0; }

commit=$(gh api "repos/$repo/commits/$sha") || no "cannot read $sha"
read -r parents base head tree < <(jq -r '[(.parents | length), .parents[0].sha, .parents[1].sha, .commit.tree.sha] | map(. // "none") | join(" ")' <<<"$commit") \
  || no "cannot parse $sha"
[ "$parents" = 2 ] || no "$sha has $parents parent(s), not two"

compare=$(gh api "repos/$repo/compare/$base...$head" --jq '"\(.status) \(.behind_by)"') || no "cannot compare the parents"
[ "$compare" = "ahead 0" ] || no "the head did not hold the newest main ($compare)"

head_tree=$(gh api "repos/$repo/commits/$head" --jq .commit.tree.sha) || no "cannot read the head"
[ -n "$tree" ] && [ "$tree" = "$head_tree" ] || no "the merge changed files"

gate=$(gh api --paginate "repos/$repo/commits/$head/check-runs" \
  | jq -s -r '[ .[] | (.check_runs // [])[] | select(.name == "ci-gate" and (.app.id // 0) == 15368) ]
              | sort_by(.id) | last | if . == null then "none" else "\(.status) \(.conclusion)" end') \
  || no "cannot read the head's checks"
[ "$gate" = "completed success" ] || no "ci-gate on the head is $gate"

echo "already_tested: $sha has the files of $head, where ci-gate is green" >&2
echo "proven=true"
