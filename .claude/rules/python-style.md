---
paths:
  - "tensor/**/*.py"
---

# Python conventions

These describe the existing code. `tensor/lib/progressbar/` is vendored and exempt.

## Imports

- Use relative imports inside `tensor/`: `from ..utils import logger` for another package and `from .cmd import run_command` for the same one. Tests use `from tensor.utils import logger`.
- Order: standard library (`import x` before `from x import y`), then other packages (`..utils`), then the same package (`.cmd`).
- Packages re-export their public names in `__init__.py`. Add new public names there.
- `models` and `configs` import each other, and it only works when `models` loads first. Keep the import order in `models/__init__.py`, and keep `from ..models` ahead of `from ..configs`.
- Imports inside functions in `python/`, `models/` and `apple/` are there to break cycles. Do not hoist them.
- Names that exist on one OS only (such as `_win_abi_config`) are defined and imported under `if sys.platform == "win32":`.

## Style

- Annotate signatures with built-in generics and `X | None`.
- Docstrings are reST: a summary, then `:param name:`, `:return:` and `:raise Error:`, each with its description indented on the next line.
- `#:` comments document constants, dataclass fields and steps within functions.
- f-strings for log messages; `%` formatting with a tuple for exception messages:

```python
raise FileNotFoundError(
    "The configure script '%s' does not exist." % (configure, )
)
```

## Paths

- Name a directory once in `configs/path.py` and build other paths from it: `Path(SHELLS_DIR, "env")`. Never repeat `Path(__file__).resolve().parents[N]`.
- Pick `str` or `Path` once and keep it. Avoid stacked conversions such as `str(Path(str(x), "y"))`.
- Reuse a path you already have instead of building it again.

## Behaviour

- Run external programs through `run_command` with a list; call `logger.command(cmd)` first. Shell strings are used only to source the `shells/env` scripts.
- Convert `subprocess.CalledProcessError` to `RuntimeError` with `from e`, naming the target that failed.
- Output goes through `logger`, never `print`. Wrap major steps in `logger.phase` and sub-steps in `logger.section`.
- Create directories with `ensure_dir`.
- Put URLs, versions and host triplets in `configs/`, not in platform code.
- Raise `ValueError` for unsupported platforms, architectures or options.
