---
paths:
  - "tests/**/*.py"
---

# Test conventions

Follow the style of CPython's `Lib/test/test_unicodedata.py`, with plain `unittest`.

## Structure

- One file per area, named `test_<area>.py`. Start it with a docstring that says what it covers.
- One test method per function or feature, not one per case.
- Put normal, edge and invalid values in the same method, as flat assertions:

```python
self.assertEqual(version("1.0"), "1.0")
# Normalized, because it is used in the file name of the wheel
self.assertEqual(version("1.0-RC1"), "1.0rc1")

self.assertRaisesRegex(ValueError, "Invalid version", version, "abc")
```

- Use `subTest` only to loop over similar values.
- Do not add type annotations or long docstrings. Comment only the reason behind a case.

## Shared code and files

- Shared code belongs in `tests/support/`. Use `ProjectTestCase` for a temporary project, and `PlatformTestCase` for code that uses the extension or cross-build directory.
- `self.write()` returns the path it wrote. Use that instead of building the path again.
- Keep shell scripts and system files as real files in `tests/data/`. Short C and TOML snippets may stay in the test.

## Behaviour

- Never write to or delete from the repository. Use the temporary directory.
- Skip a test that needs another system or a missing compiler; do not let it fail.
- Never weaken an assertion to make a test pass. Mark a known bug with `expectedFailure` and report it.
