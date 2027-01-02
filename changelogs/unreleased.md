# Unreleased

These changes are in the `main` branch, but not on PyPI yet.

## Added

- [`ded55b3`][ded55b3] Build extension modules from C++ files (`.cpp`, `.cc` and `.cxx`) on every platform, also together with C files. Choose the standard with `cxx-std`, which is `c++17` by default.

  ```toml
  [tool.tensor]
  cxx-std = "c++20"
  ```

## Upgrading

- The first build compiles every source file again, because the names of the object files changed.

## Known limitations

- On Linux, a package with C++ modules can need a newer `manylinux` standard than one with only C. To support older distributions, build on one.
- On Android, every C++ module contains the C++ runtime, so it is larger.

[ded55b3]: https://github.com/fermsoftware/tensor/commit/ded55b33ca24d22ab050404d957d392e9f4a39e5
