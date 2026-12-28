---
name: verify-changes
description: Use after editing any Python file under tensor/, before saying a change works, or when asked to test, check or validate this build tool.
---

# Verify a change

The unit tests cover the command line, the project configuration, the `clean` and `test` commands, packaging, the logger, the names and compiler commands of every platform, and compiling and linking with this machine's compiler. They do not cover building CPython or running anything on other target platforms, and `tests/test_build.py` is skipped if no compiler is found. Run them and the smoke check, exercise the changed code directly, then report what was and was not tested.

## 1. Prepare

- The checks need the packages in `requirements.txt`.
- If they are missing, install them in a virtual environment outside the repository.

## 2. Run the unit tests and smoke check (mandatory)

From the repository root:

```bash
python -m unittest discover tests
python .claude/skills/verify-changes/smoke.py
```

It imports the package and parses every platform and command pair, working in a temporary directory. It prints one line per failure and exits 1 if there are any.

| Result | Meaning |
|---|---|
| 10 failures, all `ci` or `env` | Known bugs; your change broke nothing here |
| Any other failure | New; investigate it |
| 0 failures | Expected only once `ci` and `env` are fixed |

To see how specific arguments are parsed, append them:

```bash
python .claude/skills/verify-changes/smoke.py Linux build --jobs 4
```

## 3. Exercise the changed code

1. Work in an empty temporary directory, because project paths come from the current directory.
2. Set `PYTHONPATH` to the repository root.
3. Import `tensor.models` before any other project package.
4. Call the changed function and check its result.

For a compiler change, print the command instead of running it. This works on any OS:

```python
from tensor.models import Arch, CompileConfig, Platform
from tensor.cli import parse_args
from tensor.compilers import get_compiler

options = parse_args(["Linux", "build"])
compiler = get_compiler(Platform.Linux, Arch.x86_64)
print(compiler.compile_command("a.c", "a.o", CompileConfig(options=options)))
```

## 4. Run a real build (ask first)

A real build is slow and downloads CPython, so get approval before starting one. It needs:

- A C extension project in the layout `tensor/configs/path.py` expects.
- The target's toolchain.

## 5. Report

- What ran, and the result.
- Which platforms were not exercised.
- Any code under `if sys.platform == ...` for another OS: it is untested until it runs there.

## Watch out

| Code | Needs |
|---|---|
| `ClangCompiler` | `xcrun`, unless `sdk` is given |
| `MSVCCompiler` | Visual Studio |
| `build_<platform>()` | A built CPython; otherwise stub `PythonConfig`, the environment, configure and make steps, and `run_command` |
