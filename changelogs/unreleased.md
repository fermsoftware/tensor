# Unreleased

These changes are in the `main` branch, but not on PyPI yet.

## Added

- [`3682e6e`][3682e6e] Set the default architectures of a platform with `arch` in `pyproject.toml`. `build` and `package` use them when `--arch` is not given.

  ```toml
  [tool.tensor.linux]
  arch = ["x86_64", "arm64"]
  ```

## Upgrading

- Existing projects work without changes.
- Version 0.1.0 reports `arch` as an unknown key, so upgrade tensor before you add it.

[3682e6e]: https://github.com/fermsoftware/tensor/commit/3682e6e2db19b289b73f44691f1c5425bce94cf6
