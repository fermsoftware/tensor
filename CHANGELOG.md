# Changelog

## [0.3.0](changelogs/0.3.0.md) - 2026-12-31

- [`0aac4b4`][0aac4b4] Build with the installed Python instead of downloading CPython, with `--python-inplace`.
- [`804bc2c`][804bc2c] Choose the oldest supported Python version with `--py-limited-api VERSION`. Without a version, it is now 3.9.
- [`0cce41c`][0cce41c] Use source and license files outside of the directory of `pyproject.toml`.
- [`76aa9f7`][76aa9f7] Tag Linux packages with the `manylinux` standard they support, instead of always `manylinux_2_28`.

## [0.2.0](changelogs/0.2.0.md) - 2026-12-30

- [`3682e6e`][3682e6e] Set the default architectures of each platform with `arch` in `pyproject.toml`.

## [0.1.0](changelogs/0.1.0.md) - 2026-12-29

First release.

- Build C extensions for Windows, Linux, macOS, Android and iOS.
- Support CPython 3.12 to 3.16 (3.15 on Windows), and the stable ABI.
- Test that the built extensions can be imported.
- Package them as a wheel, zip or tar file.

[0aac4b4]: https://github.com/fermsoftware/tensor/commit/0aac4b4bd4d2b7118552889af09b5bd4917c38d7
[804bc2c]: https://github.com/fermsoftware/tensor/commit/804bc2c181dbc0b2813e0620bef7af47b1e244af
[0cce41c]: https://github.com/fermsoftware/tensor/commit/0cce41c8d37968a75815832866953cb1431d50a3
[76aa9f7]: https://github.com/fermsoftware/tensor/commit/76aa9f7106ee29900735befafc27e17969b0a9a1
[3682e6e]: https://github.com/fermsoftware/tensor/commit/3682e6e2db19b289b73f44691f1c5425bce94cf6
