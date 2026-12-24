# Place: a folder without Git

There is no branch, commit, pull request, status or CI.

- **Unit:** one deliverable, a file or a folder of files. Where a rule says pull request, read deliverable. Sources are read-only. One builder writes one deliverable at a time; several builders at once each work in their own copy.
- **Version:** the SHA-256, always given with the name. For one file that is no link: `shasum -a 256 FILE`. For a folder: the SHA-256 of its manifest, made with the recipe below. Any edit makes a new version. Where a rule says head or SHA, read this.
- **Kept copies:** before the build, copy what is there. Of large sources, note the SHA-256 instead. Copy each version that you send to review. The copy must have the same SHA-256. Keep copies and manifests in `<deliverable>.review/` beside the deliverable, not in a temporary folder.
- **Compare:** `diff` against the kept copy. New work has nothing older: compare it with the brief and the sources.
- **Checks:** compute every figure again, trace every claim to its source, name contradictions between sources, test the limits in the brief, look at the finished form where layout matters, and show that the sources did not change.
- **Tier:** set it by the harm if the result is wrong. Normally Tier 1. Money, legal matters, health, personal data, rules for agents, graders or evaluators, and security code are Tier 2. Money means figures that somebody will decide or pay on. In doubt Tier 2, with the concrete risk as the reason. There is no Tier 0 here. No tool computes it: say in one line why you chose it.
- **Tier 2 for a report or a similar document:** the security pass looks for personal data, secrets, instructions hidden in the sources, and text that the people who will read it should not see.
- **Tester and cold reader:** a report's figures and conclusions are its behaviour. A cold reader reads a document only when it tells people or agents what to do, or at `polished`.
- **Units that depend on each other:** a unit that is right only on top of another always waits: deliver the first and report the second as blocked until the owner has taken over the first. If each is right alone, build them side by side from the files as they were, put them together as step 2 says, and report the order.
- **Record:** `<deliverable>.review.md` beside the deliverable, never inside it. The reviewer writes its entry there. It takes the place of the pull request text.
- **Hand back:** the path and always its SHA-256, with the rest of step 10.
- **Undo:** put the kept copy back, or remove the file when there was none before. Name the path of the copy.

## The version of a folder

Put the manifest outside the folder and use a new name for each round: `folder_version FOLDER FOLDER.review/round-1.sha256`. The recipe leaves out only `.DS_Store` and `Thumbs.db`. It stops at a link, a special file, or anything it cannot read: remove the cause or ask, and never name a version from a run that stopped. On Linux, write `sha256sum` for `shasum -a 256`.

```sh
folder_version() (
  stop() { echo "STOP: $1" >&2; exit 1; }
  [ -d "$1" ] && [ ! -L "$1" ] || stop "$1 is not a folder"
  at=$(cd "$(dirname "$2")" && pwd -P) && out=$at/$(basename "$2") || stop "no place for the manifest"
  [ ! -e "$out" ] || stop "$2 exists already: use a new name for each round"
  cd "$1" && here=$(pwd -P) || stop "cannot open $1"
  case $out in "$here"/*) stop "keep the manifest outside the folder" ;; esac
  odd=$(find . ! -type f ! -type d) || stop "a folder cannot be read"
  [ -z "$odd" ] || stop "a link or special file: $odd"
  find . -type f ! -name .DS_Store ! -name Thumbs.db -exec shasum -a 256 {} + > "$out.part" || stop "a file cannot be read"
  [ -s "$out.part" ] || stop "no files"
  ! grep -q '^\\' "$out.part" || stop "a file name with a backslash or line break"
  LC_ALL=C sort -k 2 "$out.part" > "$out" && rm "$out.part" || stop "cannot write the manifest"
  shasum -a 256 "$out"
)
```

## Gates this place lacks

| Gate | What happens |
|---|---|
| The `agent-review` status | Nobody posts one. The verdict stands in the record |
| CI | The checks above, run by the reviewer on the exact version. The evidence is the command and its result. Say that there is no CI |
| The merge policy and the merge guard | Nothing is merged. The work stops at the hand-back. Sending, publishing or putting the result in place of something in use is the owner's step |
| The reviewed-files manifest | The version recipe's manifest, or the file's SHA-256, in the record |
| The landing procedure for a work item | Does not run. The reviewer writes the record and returns the verdict |
| The default branch as a trusted source | Only a trusted installation outside this folder counts for the skill's own files. Rules that stand in the folder and were there before the work are project rules; a file that this work changed is not |
| A reviewer or builder charter | The limits in the brief template hold on their own |
| New tests that fail on the base | Only for a script: run its tests against the kept copy. For a document, the checks above stand in |

Do not send the record or the kept copies along with the deliverable.
