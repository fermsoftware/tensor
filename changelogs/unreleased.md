# Unreleased

These changes are in the `main` branch, but not on PyPI yet.

## Added

- [`0652604`][0652604] Install a project in editable mode with `pip install -e .`, if tensor is its build backend. Changes to `.py` files take effect without installing again. Run the command again after you change C/C++ files.
- [`14bc4cb`][14bc4cb] Check the SHA-256 of the Android command line tools, the Android NDK and the dependencies of CPython for Android, macOS and iOS before they are extracted. A file that does not match is removed, and the build stops.

## Known limitations

- In an editable install, files that `package-data` moves into the package are not found, and `package-dir` must end with the name of the package.
- The source code of CPython is not checked, because it is downloaded from a branch that changes.

[0652604]: https://github.com/fermsoftware/tensor/commit/06526043aabdef4631969b3a07d9d5d8c8e8ce18
[14bc4cb]: https://github.com/fermsoftware/tensor/commit/14bc4cb79f4db68f81903e1d16c1068bf70169d0
