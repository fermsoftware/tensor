---
name: write-changelog
description: Use when adding, editing or reviewing CHANGELOG.md or a file in changelogs/, after a user-visible change is merged, or when preparing a release.
---

# Write the changelog

Readers are developers who use `tensor-cext`. Write in plain English, and say what they can do now, not how the code changed.

| File | Content |
|---|---|
| `CHANGELOG.md` | Entry point: every version, newest first, with a few short bullets |
| `changelogs/unreleased.md` | Details of what is merged but not on PyPI |
| `changelogs/<version>.md` | Details of one released version |

## 1. Collect the changes

```bash
git log --oneline <last-tag>..origin/main
```

- Include what users notice: features, changed behaviour, and fixes of bugs that a released version had.
- Leave out CI, tests, refactoring and documentation.
- Leave out bugs that never reached a release. Only 0.1.0 lists them, because it covers the whole history before it.
- Check every claim against the code of that version, such as `git show v0.1.0:tensor/...`. Do not copy it from the README or from memory.

## 2. Write the entry in `CHANGELOG.md`

```markdown
## [0.1.0](changelogs/0.1.0.md) - 2026-12-29

First release.

- Build C extensions for Windows, Linux, macOS, Android and iOS.
- Support CPython 3.12 to 3.16, and the stable ABI.
```

- The heading links to the file of the version. `Unreleased` has no date.
- One line for each bullet, about one to four bullets, starting with a verb.
- Start each bullet with its commit, as in the file of the version. The summary of a first release has none.
- No tables, no introduction, no bold labels, and no promises about future versions.

## 3. Write the file of the version

```markdown
# tensor 0.2.0

Released on <date> · [PyPI](...) · [Source code](...)

One sentence that sums up the version.

## Added

- [`3682e6e`][3682e6e] Set the default architectures of a platform with `arch` in `pyproject.toml`.

[3682e6e]: https://github.com/fermsoftware/tensor/commit/<full-hash>
```

- Sections, in this order and only when they have content: `Added`, `Changed`, `Removed`, `Fixed`, `Upgrading`, `Known limitations`.
- One line for each change: the commit first, then a sentence that starts with a verb. Rewrite the commit subject for users; do not copy it.
- Define the links at the end of the file, in the order they appear, with the full hash from `git log --format='%h %H %s' origin/main`. Use the commit on `main`, because a squash merge creates a new one.
- Group a long section by platform: `All platforms`, `Windows`, `Linux`, `macOS and iOS`, `Android`.
- Put options, keys and file names in backticks. Add a short example only if a new feature is unclear without one.
- `unreleased.md` has no date or links. It only says that the changes are not on PyPI yet.
- Leave out what the README already has: install commands, and lists such as the architectures of each platform.

## 4. Find the right length

A bare line such as "Set the default architectures" is too short, because it does not say where or how. A paragraph that explains the changelog itself is too long. Remove every sentence that a user would not miss.

When asked to change one part, change only that part.

## 5. Release a version

1. Rename `unreleased.md` to `<version>.md`, and set its title, date and links.
2. Replace the `Unreleased` entry in `CHANGELOG.md` with the version and date.
3. Create `unreleased.md` and its entry again with the next change, not empty.

Check that every link in `CHANGELOG.md` points to an existing file. Use `git-review-commit-push` to commit.
