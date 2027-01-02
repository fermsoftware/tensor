# Unreleased

These changes are in the `main` branch, but not on PyPI yet.

## Added

- [`14bc4cb`][14bc4cb] Check the SHA-256 of the Android command line tools, the Android NDK and the dependencies of CPython for Android, macOS and iOS before they are extracted. A file that does not match is removed, and the build stops.

## Known limitations

- The source code of CPython is not checked, because it is downloaded from a branch that changes.

[14bc4cb]: https://github.com/fermsoftware/tensor/commit/14bc4cb79f4db68f81903e1d16c1068bf70169d0
