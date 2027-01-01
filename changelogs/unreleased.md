# Unreleased

These changes are in the `main` branch, but not on PyPI yet.

## Added

- [`1785246`][1785246] Restore the `apt` settings with `tensor Linux apt-restore`, if the computer was turned off during a build for another architecture.

## Changed

- [`9480980`][9480980] Install the cross-compiler and the required libraries during `tensor Linux build` on Ubuntu 24.04 (x86_64), instead of with a separate script. This uses `sudo` and changes the `apt` settings until CPython is built for the target.

  ```bash
  tensor Linux build --arch arm64
  ```

## Upgrading

- You no longer need to run `install-linux-cross-dependencies.sh` before a build. Commands that still do keep working.
- If only the cross-compiler is installed, a build for another architecture now also asks for `sudo` to install the libraries. With passwordless `sudo`, such as in CI, it installs them without asking.

[1785246]: https://github.com/fermsoftware/tensor/commit/17852467be8b123003ac52a3784f62b2ddbc16ea
[9480980]: https://github.com/fermsoftware/tensor/commit/948098007ce2aadfa6748d2a41df1b18d49f6c21
