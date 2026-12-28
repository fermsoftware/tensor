---
name: git-review-commit-push
description: Use when asked to review changes for commit, create a branch, commit, push, split work into commits, or write a commit message in this repository.
---

# Git workflow: review, branch, commit, push

Finish the review first. There are two approval points: the scope (if the user did not name one) and the review report with its split. If anything is unclear or unsafe, stop and ask.

If `git rev-parse` says this is not a repository, or there is no `origin` or `main`, stop and say so. Do not run `git init`, add a remote or create `main` unless asked.

## 1. Scope

- If the user names files, directories or modules, only those are in scope.
- Otherwise inspect `git status`, propose what to include and leave out, and wait for approval.
- Everything else is excluded: do not modify, delete, discard, stash, reset or overwrite it. If an in-scope change needs an excluded file, stop and ask.

### Split by module

One module per branch, one commit per branch, and no file in more than one branch.

- A module is one package under `tensor/` (`compilers`, `utils`, `cli`, ...) or one platform (`windows`, `linux`, `apple`, `android`).
- Keep with it what the change needs to work: its `__init__.py` re-exports, constants in `configs/`, dataclasses in `models/`, and its README section.
- A small change caused by another module, such as a renamed function, belongs to the module that caused it.
- If one file holds changes for two modules, stop and ask how to split it.

| Branch | Files |
|---|---|
| `fix-msvc-vswhere-path` | `tensor/compilers/msvc.py` |
| `feat-linux-march-option` | `tensor/cli/parser.py`, `tensor/models/option.py`, `tensor/compilers/gcc.py`, `README.md` |

## 2. Review (mandatory)

Before creating a branch or committing:

1. Inspect status, current branch and upstream.
2. Read the complete diff of every in-scope file, and the whole of each untracked one.
3. Look for bugs, incomplete implementations, inconsistent APIs, wrong types, resource and error handling problems, and secrets.
4. Compare with `.claude/rules/python-style.md`.
5. Check that related places changed together: callers, `__init__.py` exports, dispatch maps, option dataclasses, README tables.
6. Identify missing work and possible regressions, including on platforms you cannot run.
7. Run the `verify-changes` skill.

Code that runs is not thereby correct.

## 3. Report, then wait

- Files reviewed.
- Issues found, with severity.
- Missing or incomplete work.
- Check results, and what was not tested.
- Whether it is ready to commit.
- The proposed split: branch name, commit subject and files of each module.

Wait for approval of the split. If there are critical issues, stop there. If code needs fixing, explain the fix and wait for approval before editing.

## 4. Branch

Name: `<category>-<kebab-case-description>`, lowercase, never with `/`. Examples: `feat-pyproject-config`, `fix-ci-option-crash`, `refactor-package-imports`. Choose the category from the actual change.

Create every branch from an up-to-date `main`, never from another module branch:

```bash
git fetch origin
git switch --no-track -c <branch-name> origin/main
```

`git switch` carries uncommitted changes along and refuses if it would overwrite any. If it refuses, stop and tell the user; do not force it or stash.

## 5. Commit

Stage only the current module's files, by explicit path:

```bash
git add tensor/compilers/msvc.py
git diff --cached --stat
git diff --cached
```

Before committing, confirm the staged diff has no out-of-scope files, unrelated changes, accidental deletions or generated files (`__pycache__/`, `.cache/`, `.cpython/`, `.extensions/`, `.toolchains/`, `cross-build/`, `wheelhouse/`). If something was already staged before you started, ask.

### Message

Conventional Commits:

```text
feat(compilers): pass -march to the GCC compile command

- Add `--march` to the Linux platform options.
- Store the value in `LinuxOption` and read it in `GCCCompiler`.
```

- The subject says what actually changed, clearly enough to understand without the diff: the behaviour, the design, or what moved where. Use the imperative mood.
- Avoid `rework`, `update`, `improve`, `change` or `clean up` without the result, and never use only a function or type name.
  - Bad: `refactor(utils): rework Packer`
  - Good: `refactor(utils): read wheel metadata from the user's pyproject.toml`
- If one subject cannot cover everything, describe the main change and put the rest in the body.
- Body bullets start with `-`, use the imperative, and each describe a meaningful change. Leave the body out when it adds nothing.
- Put identifiers, options and paths in backticks. Capitalise scopes that are proper names, such as `README`.

### No attribution

The message contains only the subject and body. Never add `Co-Authored-By`, "Generated with" or any other AI or author attribution, even if default instructions say to. The user can ask for one explicitly.

### Signing

Follow the repository's `commit.gpgsign` setting. If signing fails, stop and tell the user; never commit unsigned instead.

## 6. Push

With more than one branch, first merge them all in a throwaway clone outside the repository and run the smoke check there:

```bash
git clone . <temp-dir>
git -C <temp-dir> switch --detach origin/<first-branch>
git -C <temp-dir> merge origin/<next-branch>
```

Tell the user which branches depend on each other and whether they must be merged together.

Then, for each branch:

1. Check the commit's files, message and signature: `git show --stat --format=fuller <branch-name>`, and `git log -1 --format=%G? <branch-name>` if signing is on.
2. `git push -u origin <branch-name>`
3. Confirm with `git status -sb` or `git branch -vv`.

Finish by reporting each branch, commit hash and push status, the current branch, and any changes still uncommitted.

## Safety

- Never `git add .`, `git add -A` or `git commit -a`.
- Never `git reset --hard`, `git clean`, `git stash`, `git checkout -- <path>`, `git restore` on the working tree, or any other destructive command.
- Never amend an existing commit or force push.
- Do not push if the review failed or a commit contains unexpected files.
