# Unreleased

These changes are in the `main` branch, but not on PyPI yet.

## Added

- [`fc57c01`][fc57c01] Build a project with `pip install .` and `python -m build`, by using tensor as the build backend. CPython is not downloaded, because the project is built for the Python that runs the command.

  ```toml
  [build-system]
  requires = ["tensor-cext>=0.6"]
  build-backend = "tensor.backend"
  ```

- [`fc57c01`][fc57c01] Create a source distribution (sdist) with `python -m build`. It contains the files that Git tracks.

## Known limitations

- Editable installs (`pip install -e .`) are not supported.
- A source distribution cannot contain files outside of the directory of `pyproject.toml`.
- pip cannot pass options such as `--py-limited-api`, or build for other platforms and architectures. Use the `tensor` command for these.

[fc57c01]: https://github.com/fermsoftware/tensor/commit/fc57c01f5e4b19e522e9f1b3c29ef98ab821214d
