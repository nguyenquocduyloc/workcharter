#!/usr/bin/env bash
# Merge a pull request only when every condition holds; otherwise print why and exit without merging.
#
# usage: merge_guarded.sh <PR number> <reviewed head sha>
#
# Conditions, in order (each refusal exits 2):
#   1. a non-empty sensitive-path list is on trusted main;
#   2. the reviewed commit changes something against main. The changed files come from that commit,
#      by git, never from GitHub's file list: that list follows the branch, which somebody could
#      push to and back during the run. The floor is 2 when a changed file is on the
#      sensitive-path list, by its new or its old name, else none. `template/tools/review_tier.py`
#      computes the same floor; tests/test_generated_merge_guard.py checks that the two agree;
#   3. the PR is open, not a draft, its head is a branch of this repository and the reviewed
#      commit, its base is main, and mergeable_state is clean (polled while it reads unknown or
#      null);
#   4. the latest run of every check is completed with success, neutral or skipped, and `ci-gate`
#      on the head is completed success;
#   5. the `agent-review` commit status on exactly that head is success, its description names
#      one tier and the reviewer (company and model), does not say verdict=blocking, and its tier
#      is not below the floor.
# The slow reads come first, so 3 to 5 are read right before the merge call.
# Then it merges with a merge commit pinned to the head, with a message ending in
# "Review: <the agent-review description>" and "Merged-under: merge_policy=agent", and verifies
# two parents, a deleted branch and green main CI.
#
# Exit codes: 0 merged and verified; 2 refused before merging; 1 could not read or call;
#             3 merged but a post-merge verification failed.
#
# Needs gh and jq, and network access for `git fetch` of main and of the reviewed commit; the guard
# reads the sensitive-path list from that main commit, independent of the PR and local checkout.
# This script never approves, never creates a review or a status, and never touches a secret.

set -uo pipefail
export LC_ALL=C

R="nguyenquocduyloc/workcharter"
N="${1:-}"
EXPECT="${2:-}"
MERGEABLE_POLLS="${MERGEABLE_POLLS:-12}"
MERGEABLE_SLEEP="${MERGEABLE_SLEEP:-10}"
MAIN_CI_POLLS="${MAIN_CI_POLLS:-60}"
MAIN_CI_SLEEP="${MAIN_CI_SLEEP:-10}"
BRANCH_DELETE_POLLS="${BRANCH_DELETE_POLLS:-10}"
BRANCH_DELETE_SLEEP="${BRANCH_DELETE_SLEEP:-3}"

die() { echo "REFUSE: $*" >&2; exit 2; }
fail() { echo "ERROR: $*" >&2; exit 1; }

command -v gh >/dev/null || fail "gh is not installed"
command -v jq >/dev/null || fail "jq is not installed"
[ "$#" -eq 2 ] || die "usage: merge_guarded.sh <PR number> <reviewed head sha>"
[ -n "$N" ] && [[ "$N" =~ ^[0-9]+$ ]] || die "usage: merge_guarded.sh <PR number> <reviewed head sha>"
[[ "$EXPECT" =~ ^[0-9a-f]{40}$ ]] || die "the reviewed head must be a full 40-character lowercase sha"
[[ "$MERGEABLE_POLLS" =~ ^[1-9][0-9]*$ ]] || die "MERGEABLE_POLLS must be a positive integer"
[[ "$MAIN_CI_POLLS" =~ ^[1-9][0-9]*$ ]] || die "MAIN_CI_POLLS must be a positive integer"
[[ "$BRANCH_DELETE_POLLS" =~ ^[1-9][0-9]*$ ]] || die "BRANCH_DELETE_POLLS must be a positive integer"

tmp=$(mktemp -d) || fail "cannot create a temporary directory"
trap 'rm -rf "$tmp"' EXIT
checks_json="$tmp/checks.json"; status_json="$tmp/status.json"; changed_paths="$tmp/changed-paths"
sensitive_paths="$tmp/sensitive-paths.txt"; sensitive_clean="$tmp/sensitive-paths.clean"

# 1. Resolve trusted main and read the sensitive-path list from it. The merge policy is a
# constant: the guard does not read the decision records that describe it.
git fetch --quiet origin main >/dev/null 2>&1 || fail "cannot fetch origin/main"
main_sha=$(git rev-parse --verify 'refs/remotes/origin/main^{commit}' 2>/dev/null) \
  || fail "cannot resolve origin/main to a commit"
merge_policy=agent
echo "policy: merge_policy=$merge_policy"

# The sensitive-path list comes from the same trusted main commit. The review-tier tool
# (template/tools/review_tier.py) reads the same file in this repository, with the same pattern
# rules; keeping one list avoids the guard and the tool disagreeing about what is sensitive.
git show "$main_sha:.github/sensitive-paths.txt" > "$sensitive_paths" 2>/dev/null \
  || fail "cannot read .github/sensitive-paths.txt from origin/main"
sed -e 's/#.*//' -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' "$sensitive_paths" \
  | sed '/^$/d' > "$sensitive_clean" || fail "cannot parse .github/sensitive-paths.txt"
[ -s "$sensitive_clean" ] || die "the sensitive-path list on origin/main is empty"

# 2. The changed files of the reviewed commit, NUL-separated. Without rename detection a renamed file
# counts with its old and its new name. diff-tree ignores the user's own diff settings.
git fetch --quiet origin "$EXPECT" >/dev/null 2>&1 || fail "cannot fetch the reviewed commit $EXPECT"
# Two branches that took in each other's work have several best common commits. A file can equal the
# one and still change main, so the change is compared with each of them.
merge_bases=$(git merge-base --all "$main_sha" "$EXPECT" 2>/dev/null) && [ -n "$merge_bases" ] \
  || fail "cannot find the common commit of origin/main and the reviewed commit"
: > "$changed_paths" || fail "cannot write to the temporary directory"
while IFS= read -r merge_base; do
  git diff-tree -r -z --name-only --no-renames --ignore-submodules=none "$merge_base" "$EXPECT" \
    >> "$changed_paths" 2>/dev/null </dev/null || fail "cannot read the changed files of the reviewed commit"
done <<<"$merge_bases"
[ -s "$changed_paths" ] || die "the reviewed commit changes nothing against origin/main"

# The floor: Tier 2 for a listed file. Nothing else counts.
# Patterns: a name without "*" ending in "/" is a prefix, any other name without "*" is an exact
# path; with "*", "*" matches within one path segment and "**" crosses directories; a glob that
# ends in "/" is a prefix too. Every regex metacharacter other than the stars is literal. The
# "**" part is [\s\S]* rather than ".*" so it crosses a newline without a regex flag (jq's "s"
# flag does not make "." match one; "m" and "p" do).
tier_floor_info=$(jq -R -s -r --rawfile sensitive "$sensitive_clean" '
  def matches($pattern; $path):
    if ($pattern | contains("*")) then
      ($pattern
        | gsub("(?<c>[\\\\.^$+?()\\[\\]{}|])"; "\\" + .c)
        | gsub("\\*\\*"; "__DOUBLESTAR__")
        | gsub("\\*"; "[^/]*")
        | gsub("__DOUBLESTAR__"; "[\\s\\S]*")) as $re
      | ($re + (if ($pattern | endswith("/")) then "[\\s\\S]*" else "" end)) as $full
      | ($path | test("^" + $full + "$"))
    elif ($pattern | endswith("/")) then ($path | startswith($pattern))
    else $path == $pattern end;
  ($sensitive | split("\n") | map(select(length > 0))) as $prefixes
  | (split("\u0000") | map(select(length > 0)) | unique) as $files
  | ($files | map(select(. as $f | any($prefixes[]; matches(.; $f)))) | length) as $sensitive_hits
  | "\(if $sensitive_hits > 0 then 2 else 0 end)\t\($files | length)\t\($sensitive_hits)"
' "$changed_paths") || fail "cannot compute the review tier floor"
IFS=$'\t' read -r tier_floor count sensitive_hits <<< "$tier_floor_info"
[[ "$tier_floor" =~ ^[02]$ ]] && [[ "$count" =~ ^[1-9][0-9]*$ ]] || fail "cannot compute the review tier floor"
echo "tier floor: $tier_floor ($count changed path(s), $sensitive_hits sensitive)"

# 3. Read the PR, refuse a closed or draft PR at once, and poll only mergeable_state:
# GitHub computes it lazily after main moves.
pr=""; ms="null"; i=0
while :; do
  pr=$(gh api "repos/$R/pulls/$N") || fail "cannot read PR #$N"
  state=$(jq -r '.state // ""' <<<"$pr") || fail "cannot parse the PR"
  draft=$(jq -r '.draft // false' <<<"$pr") || fail "cannot parse the PR"
  [ "$state" = open ] || die "the PR is not open"
  [ "$draft" = false ] || die "the PR is a draft"
  ms=$(jq -r '.mergeable_state // "null"' <<<"$pr") || fail "cannot parse the PR"
  case "$ms" in
    unknown|null|"") ;;
    *) break ;;
  esac
  i=$((i + 1))
  [ "$i" -ge "$MERGEABLE_POLLS" ] && break
  sleep "$MERGEABLE_SLEEP"
done
base=$(jq -r '.base.ref // ""' <<<"$pr")
head=$(jq -r '.head.sha // ""' <<<"$pr")
head_ref=$(jq -r '.head.ref // ""' <<<"$pr")
head_repo=$(jq -r '.head.repo.full_name // ""' <<<"$pr")
head_label=$(jq -r '.head.label // ""' <<<"$pr")
title=$(jq -r '.title // ""' <<<"$pr")
echo "#$N state=$state draft=$draft base=$base head=${head:0:7} mergeable_state=$ms"

[ "$state" = open ] || die "the PR is not open"
[ "$draft" = false ] || die "the PR is a draft"
[ "$(echo "$head_repo" | tr 'A-Z' 'a-z')" = "$(echo "$R" | tr 'A-Z' 'a-z')" ] \
  || die "the head is ${head_repo:-<deleted>}, not a branch of $R; a delegated merge only covers our own branches"
[ "$base" = main ] || die "the base is $base, not main"
[ "$head" = "$EXPECT" ] || die "the head is $head, not the reviewed $EXPECT"
[ "$ms" = clean ] || die "mergeable_state is $ms, not clean"

# 4. The latest run of every check must be completed and green, neutral or skipped. Grouping by
# name and app ignores an older failed run of a check that was re-run green.
gh api --paginate "repos/$R/commits/$head/check-runs" > "$checks_json" || fail "cannot read the check runs"
bad=$(jq -s -r '
  [ .[] | (.check_runs // [])[] ]
  | group_by([.name, (.app.id // 0)])
  | map(sort_by(.id) | last)
  | map(select(.status != "completed"
               or (.conclusion != "success" and .conclusion != "neutral" and .conclusion != "skipped")))
  | length
' "$checks_json") || fail "cannot parse the check runs"
echo "checks not green: $bad"
[ "$bad" = 0 ] || die "the latest run of a check is not completed green, neutral or skipped"

# `ci-gate` is the required check the ruleset binds to the GitHub Actions app.
ci_gate=$(jq -s -r '
  [ .[] | (.check_runs // [])[] | select(.name == "ci-gate" and (.app.id // 0) == 15368) ]
  | sort_by(.id) | last
  | if . == null then "none" else "\(.status) \(.conclusion)" end
' "$checks_json") || fail "cannot parse the check runs"
echo "head ci-gate: $ci_gate"
[ "$ci_gate" = "completed success" ] || die "ci-gate on the head is $ci_gate, not completed success"

# 5. The reviewer's commit status on exactly this head. Combined status returns the latest status
# per context; selecting by id keeps the newest if GitHub ever returns more than one.
gh api "repos/$R/commits/$head/status?per_page=100" > "$status_json" || fail "cannot read the commit statuses"
review_state=$(jq -r '
  [ (.statuses // [])[] | select(.context == "agent-review") ]
  | if length == 0 then "" else (sort_by(.id) | last | .state // "") end
' "$status_json") || fail "cannot parse the commit statuses"
review_description=$(jq -r '
  [ (.statuses // [])[] | select(.context == "agent-review") ]
  | if length == 0 then "" else (sort_by(.id) | last | .description // "" | gsub("[[:cntrl:]]+"; " ")) end
' "$status_json") || fail "cannot parse the commit statuses"
[ "$review_state" = success ] \
  || die "the agent-review status on the head is ${review_state:-missing}, not success"
[ -n "$review_description" ] \
  || die "the agent-review status has no description; it must name the reviewer vendor/model and tier"
review_lc=$(printf '%s' "$review_description" | tr 'A-Z' 'a-z')
# One whole word tier=<n>: two of them, or "tier=2pending", say nothing certain.
review_tier=$(tr -s '[:space:]' '\n' <<<"$review_lc" | grep '^tier=' || true)
[[ "$review_tier" =~ ^tier=[012]$ ]] || die "the agent-review description does not name tier=0, tier=1 or tier=2"
review_tier=${review_tier#tier=}
grep -Eq '(^|[[:space:]])reviewer=[^[:space:]/]+/[^[:space:]]+' <<<"$review_lc" \
  || die "the agent-review description does not name reviewer=<vendor>/<model>"
if grep -Eq '(^|[^a-z0-9_-])verdict=blocking([^a-z0-9_-]|$)' <<<"$review_lc"; then
  die "the agent-review status is a success, but its description says verdict=blocking"
fi
[ "$review_tier" -ge "$tier_floor" ] \
  || die "the agent-review tier $review_tier is below the computed floor $tier_floor ($sensitive_hits sensitive path(s))"
echo "agent-review: $review_description"

# 6. Merge, pinned to the head, with the audit trailer.
[ -n "$head_label" ] || head_label="${R%%/*}:$head_ref"
head_label=${head_label/:/\/}
commit_title="Merge pull request #$N from $head_label"
msg=$(printf '%s\n\nReview: %s\nMerged-under: merge_policy=%s' "$title" "$review_description" "$merge_policy")
merge=$(gh api -X PUT "repos/$R/pulls/$N/merge" \
  -f merge_method=merge -f sha="$head" -f commit_title="$commit_title" -f commit_message="$msg") || fail "the merge call failed"
jq -e 'type == "object" and (.merged | type == "boolean")' <<<"$merge" >/dev/null 2>&1 \
  || fail "cannot parse the merge response; read the PR before retrying"
merged=$(jq -r '.merged // false' <<<"$merge")
merge_sha=$(jq -r '.sha // ""' <<<"$merge")
[ "$merged" = true ] || die "GitHub did not merge: $(jq -r '.message // "no message"' <<<"$merge")"
[ -n "$merge_sha" ] || { echo "ERROR: the merge response has no sha" >&2; exit 3; }
echo "merged as $merge_sha"

# 7. Post-merge: two parents, branch deleted, main CI green.
parents=$(gh api "repos/$R/commits/$merge_sha" | jq -r '.parents | length') \
  || fail "cannot read the merge commit"
[ "$parents" = 2 ] || { echo "ERROR: the merge commit has $parents parents, not 2" >&2; exit 3; }
echo "merge commit parents: 2"
# Branch names may contain `%` or `#`; encode them so the ref URL cannot be truncated at a fragment.
head_ref_url=${head_ref//%/%25}
head_ref_url=${head_ref_url//#/%23}
# GitHub deletes merged branches asynchronously, so a 404 on the first probe can be a false failure.
ref_err=""
branch_exists=0
for i in $(seq 1 "$BRANCH_DELETE_POLLS"); do
  if ref_err=$(gh api "repos/$R/git/ref/heads/$head_ref_url" 2>&1 >/dev/null); then
    branch_exists=1
  else
    branch_exists=0
  fi
  if [ "$branch_exists" -eq 0 ] && [ "$ref_err" = 'gh: Not Found (HTTP 404)' ]; then break; fi
  [ "$i" -lt "$BRANCH_DELETE_POLLS" ] && sleep "$BRANCH_DELETE_SLEEP"
done
if [ "$branch_exists" -eq 1 ]; then
  echo "ERROR: the branch $head_ref still exists" >&2; exit 3
fi
if [ "$ref_err" = 'gh: Not Found (HTTP 404)' ]; then
  echo "branch deleted: $head_ref"
else
  echo "ERROR: cannot verify the branch was deleted: $ref_err" >&2; exit 3
fi

main_status=""
for i in $(seq 1 "$MAIN_CI_POLLS"); do
  main_status=$(gh api --paginate "repos/$R/commits/$merge_sha/check-runs" \
    | jq -s -r '[ .[] | (.check_runs // [])[] | select(.name == "ci-gate" and (.app.id // 0) == 15368) ]
                | sort_by(.id) | last
                | if . == null then "none" else "\(.status) \(.conclusion)" end') \
    || fail "cannot read main CI"
  echo "main ci-gate: $main_status"
  case "$main_status" in
    "completed success") break ;;
    "completed "*) echo "ERROR: main ci-gate is $main_status" >&2; exit 3 ;;
  esac
  [ "$i" -lt "$MAIN_CI_POLLS" ] && sleep "$MAIN_CI_SLEEP"
done
[ "$main_status" = "completed success" ] || { echo "ERROR: main ci-gate did not finish green" >&2; exit 3; }

echo "DONE: #$N merged as $merge_sha, branch deleted, main ci-gate green"
