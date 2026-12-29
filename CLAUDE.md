# tensor

A build tool for Python C extensions. The goal is that developers `pip install tensor` and use it to build, test and package their own CPython C API projects.

- **Targets:** Windows, Linux, macOS, Android, iOS
- **Output:** wheel, zip, tar
- **Python:** 3.12 or later (run on 3.12 and 3.14)

## Commands

```bash
pip install -r requirements.txt    # required, even for --help
python -m tensor --help
python -m tensor --verbose 3 Linux build --arch x86_64
python -m unittest discover tests
python .claude/skills/verify-changes/smoke.py
```

`python -m tensor` works from the repository root. In another directory, set `PYTHONPATH` to the root.

Argument order: `tensor [GLOBAL] PLATFORM [PLATFORM OPTIONS] COMMAND [COMMAND OPTIONS]`

## Rules

- Run experiments from an empty temporary directory. Commands create and delete files in the current directory, even with `--config-path`.
- Ask before starting a real build. It is slow and downloads CPython.
- Never run `tensor/shells/installers/` scripts without asking. They use `sudo` and edit apt sources until the given command ends.
- Do not edit `tensor/lib/progressbar/`. It is a vendored LGPL library.
- Do not add anything specific to Skins Diffusion, the project this code came from.
- Do not fix the known bugs below as a side effect of other work. Mention them instead.
- Never add `Co-Authored-By` or other AI attribution to commits.

## Skills

| Task | Skill |
|---|---|
| Add, rename or remove a CLI option | `change-cli-option` |
| Check a change | `verify-changes` |
| Review, branch, commit or push | `git-review-commit-push` |

## Architecture

`__main__.py` parses the arguments, then dispatches by command and platform.

| Path in `tensor/` | Responsibility |
|---|---|
| `cli/` | Argument parser; produces an option dataclass |
| `models/` | Enums and dataclasses |
| `configs/` | Constants: paths, hosts, URLs, dependency versions |
| `windows/`, `linux/`, `android/` | Build, clean, pack and test steps (Android has no test) |
| `apple/` | The same steps for macOS and iOS |
| `platforms/` | Per-target directories, ABI and wheel tags |
| `compilers/` | MSVC, GCC, Apple Clang and NDK Clang commands |
| `common/` | Shared compile and link pipeline |
| `python/`, `deps/` | Get and build CPython; download target dependencies |
| `shells/env/` | Toolchain environment scripts for Linux, Android and Apple |
| `shells/installers/` | Installs Linux cross-compilers, runs a build, then restores the apt settings |
| `utils/` | Commands, downloads, archives, logging, packaging, reading `pyproject.toml` |

`parse_args` loads the user's `pyproject.toml` (`utils/project.py`) into `options.project` for `build`, `test` and `package`. Everything specific to a project comes from there; the README lists the keys.

`build` writes `.extensions/<Platform>/<host>/manifest.json`, and `package` reads it. Run `build` first.

To add a platform, change:

1. `Platform` in `models/platform.py`
2. The constants in `configs/`
3. `SUPPORTED_PLATFORMS` in both `platforms/` and `compilers/`
4. The dispatch dicts in `__main__.py`
5. `cli/parser.py`

## Watch out

- **`clean`:** it also deletes the target's CPython build.
- **`options.arch`:** it is `Arch.All` or a tuple, never a single `Arch`.
- **`Manifest()`:** instances share their nested default dicts.

## Work left before release

### Make it installable

- Add `pyproject.toml`, a `tensor` command and a licence.
- Include the `.sh` files as package data.
- The README already says `pip install tensor`. Publish the package before the README, and check that the name is free on PyPI.

## Known bugs

Checked 2026-12-29. Remove each one when it is fixed.

- `--android-ndk` and `--toolchain-dir` are ignored when building CPython for Android: `setup-android-env.sh` always uses `.toolchains/`.
- `--sdk` is ignored when building CPython for macOS and iOS: `setup-apple-env.sh` always asks `xcrun`.
