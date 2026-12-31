# Unreleased

These changes are in the `main` branch, but not on PyPI yet.

## Added

- [`0aac4b4`][0aac4b4] Build with the Python that runs tensor instead of downloading CPython, with `--python-inplace`. It works on Windows, Linux and macOS, for the architecture of that Python.
- [`804bc2c`][804bc2c] Choose the oldest Python version that a package supports with `--py-limited-api VERSION`, from 3.9. It can be older than `--cpython-version`.

  ```bash
  tensor Linux build --cpython-version 3.14 --py-limited-api 3.9
  ```

- [`0cce41c`][0cce41c] Use source and license files outside of the directory of `pyproject.toml`, such as `sources = ["../../src/*.c"]`.

## Changed

- [`804bc2c`][804bc2c] Support Python 3.9 and later with `--py-limited-api` alone, instead of `--cpython-version` and later.
- [`76aa9f7`][76aa9f7] Stop when a Linux package does not comply with the standard in `--manylinux`.

## Fixed

- [`0aac4b4`][0aac4b4] Let `clean` on Windows work if CPython was never downloaded.
- [`76aa9f7`][76aa9f7] Tag Linux packages with the oldest `manylinux` standard they support. They were always tagged `manylinux_2_28`, so pip could install a package that failed on import because it needs a newer glibc.

## Upgrading

- If your C code needs a later limited API than the one of Python 3.9, add the version, such as `--py-limited-api 3.14`.
- The file names of Linux packages can change, such as from `manylinux_2_28` to `manylinux_2_38`. To support older distributions, build on one.
- Linux packages can only be created on Linux, because auditwheel checks them.

[0aac4b4]: https://github.com/fermsoftware/tensor/commit/0aac4b4bd4d2b7118552889af09b5bd4917c38d7
[804bc2c]: https://github.com/fermsoftware/tensor/commit/804bc2c181dbc0b2813e0620bef7af47b1e244af
[0cce41c]: https://github.com/fermsoftware/tensor/commit/0cce41c8d37968a75815832866953cb1431d50a3
[76aa9f7]: https://github.com/fermsoftware/tensor/commit/76aa9f7106ee29900735befafc27e17969b0a9a1
