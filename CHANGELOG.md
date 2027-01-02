# Changelog

## [Unreleased](changelogs/unreleased.md)

- [`0652604`][0652604] Install a project in editable mode with `pip install -e .`, so that changes to `.py` files take effect without installing again.
- [`14bc4cb`][14bc4cb] Check the SHA-256 of the Android tools and the dependencies of CPython before they are used.

## [0.6.0](changelogs/0.6.0.md) - 2027-01-02

- [`fc57c01`][fc57c01] Build projects with `pip install .` and `python -m build`, by using tensor as the build backend.

## [0.5.0](changelogs/0.5.0.md) - 2027-01-02

- [`ded55b3`][ded55b3] Build extension modules from C++ files, and choose the standard with `cxx-std`.

## [0.4.0](changelogs/0.4.0.md) - 2027-01-02

- [`9480980`][9480980] Build for another Linux architecture with one command on Ubuntu 24.04. The cross-compiler is installed during the build.
- [`1785246`][1785246] Restore the `apt` settings after an interrupted build with `tensor Linux apt-restore`.

## [0.3.1](changelogs/0.3.1.md) - 2026-12-31

- [`4705104`][4705104] Create wheels that pass `twine check`.
- [`a31eb60`][a31eb60] Leave hidden files, such as `.env`, out of packages.
- [`1e29ef0`][1e29ef0] Never run a part of a directory name as a shell command in Android, macOS and iOS builds.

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

[0652604]: https://github.com/fermsoftware/tensor/commit/06526043aabdef4631969b3a07d9d5d8c8e8ce18
[14bc4cb]: https://github.com/fermsoftware/tensor/commit/14bc4cb79f4db68f81903e1d16c1068bf70169d0
[fc57c01]: https://github.com/fermsoftware/tensor/commit/fc57c01f5e4b19e522e9f1b3c29ef98ab821214d
[ded55b3]: https://github.com/fermsoftware/tensor/commit/ded55b33ca24d22ab050404d957d392e9f4a39e5
[9480980]: https://github.com/fermsoftware/tensor/commit/948098007ce2aadfa6748d2a41df1b18d49f6c21
[1785246]: https://github.com/fermsoftware/tensor/commit/17852467be8b123003ac52a3784f62b2ddbc16ea
[4705104]: https://github.com/fermsoftware/tensor/commit/4705104a2665dbd4fd9040ae80119535743a2fbb
[a31eb60]: https://github.com/fermsoftware/tensor/commit/a31eb60a6927778fdd19f548bd34ed2c660da324
[1e29ef0]: https://github.com/fermsoftware/tensor/commit/1e29ef077acbb131cb526fa704759a758943e4a0
[0aac4b4]: https://github.com/fermsoftware/tensor/commit/0aac4b4bd4d2b7118552889af09b5bd4917c38d7
[804bc2c]: https://github.com/fermsoftware/tensor/commit/804bc2c181dbc0b2813e0620bef7af47b1e244af
[0cce41c]: https://github.com/fermsoftware/tensor/commit/0cce41c8d37968a75815832866953cb1431d50a3
[76aa9f7]: https://github.com/fermsoftware/tensor/commit/76aa9f7106ee29900735befafc27e17969b0a9a1
[3682e6e]: https://github.com/fermsoftware/tensor/commit/3682e6e2db19b289b73f44691f1c5425bce94cf6
