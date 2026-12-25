---
when: You want to add an outside package, library, action or image
checked: 2026-12-25
---
# Add an outside package

Can the project do without it? A few lines of your own often cost less than a package that somebody has to keep up to date.

## Look it up first
1. **The exact name**, at the official source: the project's own site or repository links to this package. Names that differ by one letter are a known trap, and so are names a model made up.
2. **A real history:** releases over some time, someone who still answers, no open warning about it.
3. **The licence** fits the project.
4. **Pin the version** where the project lists its packages. If there is no such file yet, use the usual one for the language.
5. In the pull request: what it is for, the version, and what you looked at. In your last message only its name.

## May you add it?
- **All five hold, and it costs nothing:** yes. If the user chose the intensity `hardcore` or `extreme`, ask first.
- **One does not hold, you could not check it, or it costs money:** ask the user and say which one.
- **A newer version of a package that is already there:** read its release notes, then the same list from step 2.
