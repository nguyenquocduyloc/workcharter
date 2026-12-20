---
title: "K3 replay procedure"
type: research
status: active
date: 2026-12-20
summary: "Instructions for rebuilding historical and corrected replay cases."
---
# Rebuilding the K3 replay cases

Use a local clone of workcharter with the commits in the [answer key](answer-key.md) and [method table](run-metadata.md). The original environment versions were not recorded. Record Git, OS, harness, and model versions for a new run.

## Historical case layout

Use the head and base for each case. Create each case in a fresh scratch folder, with the following paths and Git exports. The rebuild specified these Git commands. Shell variables below stand for the source clone, case destination, and commit IDs.

```bash
set -euo pipefail
mkdir -p "$case_dir/repo" "$case_dir/base" "$case_dir/inputs/method"
git -C "$source_repo" archive "$head" | tar -x -C "$case_dir/repo"
git -C "$source_repo" archive "$base" | tar -x -C "$case_dir/base"
git -C "$source_repo" diff "$base" "$head" > "$case_dir/inputs/change.diff"
printf '2\n' > "$case_dir/inputs/tier.txt"
```

Use `0e15dd1` for H1 in Rounds 1–3 and a corrected run. To reproduce the recorded Round 4 comparison, use `952f053` for H1r. The other historical bases are in the answer key. H7 belongs only to Round 1.

For H3r in Round 4, restore history in a separate disposable clone and transfer its Git metadata into the case export. The rebuild report verifies the detached head, the absence of refs and unrelated commit objects, and archive parity. The following follows the documented setup commands.

```bash
git clone --no-local --no-checkout "$source_repo" "$history_clone"
git -C "$history_clone" checkout --detach "$head"
git -C "$history_clone" for-each-ref --format='%(refname)' > "$ref_list"
while read -r ref; do
  git -C "$history_clone" update-ref --no-deref -d "$ref"
done < "$ref_list"
git -C "$history_clone" reflog expire --expire=now --all
git -C "$history_clone" gc --prune=now
test "$(git -C "$history_clone" rev-parse HEAD)" = "$(git -C "$source_repo" rev-parse "$head")"
test -z "$(git -C "$history_clone" for-each-ref)"
git -C "$history_clone" cat-file --batch-all-objects --batch-check > "$object_list"
while read -r oid type size; do
  if [ "$type" = commit ]; then
    git -C "$history_clone" merge-base --is-ancestor "$oid" "$head"
  fi
done < "$object_list"
diff -r -x .git "$history_clone" "$case_dir/repo"
mv "$history_clone/.git" "$case_dir/repo/.git"
git -C "$case_dir/repo" cat-file -e f0550f2:copier.yml
```

Review subjects with `git log --format=%s "$base..$head"` for leakage. Two retained H3 subjects referred to reviewer or reader findings.

## Control and planted faults

Export each case's base twice, into `base/` and `repo/`. Check and apply the case's single patch in `repo/` using `git apply --check` and `git apply`, and use the patch as `inputs/change.diff`. For S0 use the corresponding documentation clarification from the [case key](seed-keys.md) and write a neutral spec. The surviving Round 4 S0 specification used Tier 2.

The ordinary status-check regression is available as [S7.patch](S7.patch) against `00c0f6d`. The security-sensitive S5, S6, and S8 fixtures stay private. Their case key gives non-operational defect and scoring summaries. A public replication can substitute independently prepared safe cases and report them as changed inputs. Round 1 seed descriptions survive, but the original case folders do not.

## Spec and method

- Run Round 1 using the PR descriptions near the recorded heads, as described in [run metadata](run-metadata.md). A description recovered today may differ if its original edits are unavailable.
- The original Round 2–4 briefs cannot be published. They contain local planning and operational material, private references and owner remarks. An exact rerun needs the retained sanitized extracts through the experiment steward, including the builder context for H1r, H4r and H5r and the restored H6r scope instruction in Round 4. A public replication can prepare independent task descriptions based on the public PRs and commits. Freeze them before exposing the answer key or later PR outcomes and document the substitution.
- To reproduce the historical snapshot, copy the files listed for the round into `inputs/method/`, preserving repository-relative paths. For Round 3 copy the `00c0f6d` version first, then replace the four files from `4a481f1`. Write the source commit or overlay description to `inputs/method/SOURCE`.
- For a corrected replication, also stage these five files from the round’s baseline (`b32309c` for Rounds 1–2, `00c0f6d` for Round 3, or `03629b1` for Round 4). The historical snapshot omitted them. Record the additions in `inputs/method/SOURCE`. With `method_base` set to the baseline commit:

  ```bash
  git -C "$source_repo" archive "$method_base" \
    template/agents/skills/case-breakdown/references/selection.md \
    template/agents/skills/case-breakdown/references/cases.md \
    template/agents/skills/orchestrate-work/references/briefs.md \
    template/agents/protocols/review.md \
    template/agents/protocols/lifecycle.md |
    tar -x -C "$case_dir/inputs/method"
  ```

## Review and score

Run each case from its case directory in a fresh read-only session with the body of the [reviewer prompt](reviewer-brief.md) after its YAML front matter. The surviving Round 4 command was `xa agy --model gemini-4-neon-high --effort high --brief "$reviewer_prompt"`, without the write flag. Match the [known settings](run-metadata.md) and record explicit web access for each new run. Store outputs outside the case directory. Give the scorers case-labeled reports without reviewer identity, apply the [rubric](scoring-rubric.md), and record full and inclusive recall, minor-rated matches, and first-run and repeated-run results separately. Record strict and lenient full-major counts where evidence of completeness differs. Keep original outputs in local state and cite them by case and SHA-256 prefix.
