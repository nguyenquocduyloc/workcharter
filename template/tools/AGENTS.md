# tools/

- These files come from the template. A change made here can conflict with the next `copier update`: put your own tools in another folder, such as `scripts/`.
- Python standard library only, so that every tool runs without an installation.
- Where agents merge, a second agent looks once at a change to the merge script, what it reads, `check.py` and the hooks, however small (`agents/skills/merge-work/SKILL.md`).
- A tool that writes a shared file holds `file_lock` from `_lib.py`, because several agents may run it at once.
