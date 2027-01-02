<div align="center">
    <h2>tensor</h2>
</div>

<p align="center">A cross-platform tool for building, testing, and packaging your own Python C/C++ extensions.</p>

### 💻 Supported Platforms

- Windows
- Linux
- macOS
- Android
- iOS

### 📋 Prerequisites

#### Basic Requirements

- Python 3.12 or later (https://www.python.org/)
- C/C++ compiler
- Git (https://git-scm.com/)
- curl (https://curl.se/)

**Windows**

- Visual Studio - Build Tools (https://visualstudio.microsoft.com/downloads/)

**Linux**

- build-essential
- pkg-config
- unzip
- libarchive-tools (provides `bsdtar`)

Run the following to install:

```bash
sudo apt update -y && sudo apt install -y build-essential pkg-config unzip libarchive-tools
```

To build for another architecture, pass `x86`, `armv7a` or `arm64`:

```bash
tensor Linux build --arch arm64
```

On Ubuntu 24.04 (x86_64), this uses `sudo` to install the cross-compiler and the required libraries if they are missing. Your original `apt` settings are restored when CPython is built, even if the build fails. On other systems, install them yourself first.

> [!NOTE]
> If the computer is turned off during the build, run `tensor Linux apt-restore` to restore the settings.

**Android**

- Windows Subsystem for Linux
- Linux dependencies listed above

The build system automatically downloads and configures the required Android SDK/NDK toolchains.

**Apple Platforms**

- Xcode Command Line Tools

Run the following to install:

```bash
xcode-select --install
```

### 🛠️ Setup

Create and activate a Python virtual environment:

```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate
```

Install tensor:

```bash
pip install tensor-cext
```

The package is called `tensor-cext`, but the command is `tensor`.

### 📝 Project Configuration

Describe your extension modules in the `pyproject.toml` of your project:

```toml
[project]
name = "mypkg"
version = "1.0.0"

[tool.tensor]
package = "mypkg"

[[tool.tensor.extensions]]
name = "mypkg._core"
sources = ["src/core.c"]
```

Paths are relative to the directory containing `pyproject.toml`. `sources`, `exclude` and `include-dirs` accept patterns such as `src/**/*.c`. Paths can point outside of that directory, such as `../../src/*.c`. C (`.c`) and C++ (`.cpp`, `.cc` and `.cxx`) files can be compiled, also in the same extension module.

| Key in `[tool.tensor]` | Description                                                                          |
| ---------------------- | ------------------------------------------------------------------------------------ |
| `package`              | Import name of the package (required)                                                |
| `package-dir`          | Directory of the Python files. Default: `src/<package>` or `<package>`, if it exists |
| `sources`              | Files compiled once and linked into every extension module                           |
| `exclude`              | Source files or directories to skip                                                  |
| `include-dirs`         | Header search directories                                                            |
| `define-macros`        | Macros, such as `"NAME"` or `"NAME=1"`                                               |
| `libraries`            | Libraries to link against                                                            |
| `library-dirs`         | Library search directories                                                           |
| `cxx-std`              | C++ standard: `c++14`, `c++17` (default), `c++20` or `c++23`                         |

- **One extension module:** `[[tool.tensor.extensions]]` needs `name` and `sources`, and also accepts `include-dirs`, `define-macros`, `libraries` and `library-dirs`.
- **One platform:** `[tool.tensor.windows]`, `linux`, `macos`, `android` and `ios` add to `sources`, `exclude`, `include-dirs`, `define-macros`, `libraries` and `library-dirs`.
- **Architectures:** `arch` in a platform table, such as `arch = ["x86_64", "arm64"]` in `[tool.tensor.linux]`, sets what `build` and `package` use without `--arch`.
- **Other files:** `[tool.tensor.package-data]` maps a file or directory to its path in the package, such as `"data" = "mypkg/data"`.
- **Hidden files:** files and directories in `package-dir` that start with a dot, such as `.env`, are not packaged. Add the ones you need to `package-data`.
- **C++ on Android:** the C++ runtime is linked into every extension module, because Android has none for apps.
- **Version from a header:** set `dynamic = ["version"]` in `[project]`, then:

```toml
[tool.tensor.version]
file = "include/version.h"
pattern = 'MYPKG_VERSION "([^"]+)"'
```

<details>
<summary><b>Example that uses most of the keys</b></summary>

```toml
[project]
name = "mypkg"                       # Required
dynamic = ["version"]                # Or version = "1.0.0"
description = "Fast math written in C"
readme = "README.md"
requires-python = ">=3.14"
license = "MIT"
license-files = ["LICENSE"]
authors = [{ name = "Your Name", email = "you@example.com" }]
keywords = ["math", "c extension"]
classifiers = ["Programming Language :: C"]
dependencies = ["packaging>=25.0"]

[project.optional-dependencies]
image = ["pillow>=11"]

[project.urls]
Homepage = "https://example.com/mypkg"

[project.scripts]
mypkg = "mypkg:main"

# Settings for every extension module
[tool.tensor]
package = "mypkg"                    # Required
package-dir = "src/mypkg"
sources = ["csrc/common/**/*.c"]
exclude = ["csrc/tests", "csrc/common/old.c"]
include-dirs = ["include"]
define-macros = ["USE_FAST_MATH", "BUFFER_SIZE=4096"]
library-dirs = ["libs"]
cxx-std = "c++20"                    # Only for C++ files

[tool.tensor.version]
file = "include/version.h"
pattern = 'MYPKG_VERSION "([^"]+)"'

[tool.tensor.package-data]
"data" = "mypkg/data"

# At least one extension module is required
[[tool.tensor.extensions]]
name = "mypkg._core"                 # The C code defines PyInit__core
sources = ["csrc/core.c"]

[[tool.tensor.extensions]]
name = "mypkg._image"
sources = ["csrc/image.c"]
define-macros = ["IMAGE_DEBUG=0"]    # Only for this module

# Added for one platform
[tool.tensor.windows]
sources = ["csrc/windows/*.c"]
libraries = ["user32"]

[tool.tensor.linux]
arch = ["x86_64", "arm64"]           # Used without --arch
sources = ["csrc/posix/*.c"]
libraries = ["m"]
```

</details>

#### Build with pip

To build the project with `pip install .` and `python -m build`, add this to `pyproject.toml`:

```toml
[build-system]
requires = ["tensor-cext>=0.6"]
build-backend = "tensor.backend"
```

- The project is built for the Python that runs the command, so CPython is not downloaded. A C/C++ compiler is required.
- The source distribution (sdist) contains the files that Git tracks, so add new files with `git add` first. It cannot contain files outside of the directory of `pyproject.toml`.
- To build for other platforms and architectures, or with options such as `--py-limited-api`, use the `tensor` command.

To work on the project, install it with `pip install -e .`, which needs `tensor-cext` 0.7 or later. Python uses your `.py` files directly, so changes to them take effect without installing again.

- Run `pip install -e .` again after you change C/C++ files, dependencies, entry points or the version. All C/C++ files are compiled again.
- Files that `package-data` moves into the package, such as `"data" = "mypkg/data"`, are not found. Keep them in the package directory instead.
- `package-dir` must end with the name of the package, such as `python/mypkg`.
- Without a `src` directory, other directories of the project, such as `tests`, can be imported too.

### 🚀 Quick Start

Run these commands in the directory that contains your `pyproject.toml`:

```bash
# Build the extensions for Linux - x86_64
tensor --verbose 1 Linux build --arch x86_64

# Check that the built extensions can be imported
tensor --verbose 1 Linux test

# Create a wheel in the `wheelhouse` directory
tensor --verbose 1 Linux package --arch x86_64
```

> [!NOTE]
> The first build takes a long time, because it also downloads and builds CPython.

### >_ Command-Line Structure

The command-line interface follows this structure:

```text
tensor [GLOBAL OPTIONS] PLATFORM [PLATFORM OPTIONS] COMMAND [COMMAND OPTIONS]
```

For example, `--deployment-target` belongs to the platform, so it comes before the command:

```bash
tensor --verbose 1 macOS --deployment-target 12.0 build --arch arm64
```

### ⚙️ Command-Line Options

#### Global Options

The following options are available globally and can be used with any platform or command:

| Option                     | Description                                         |
| -------------------------- | --------------------------------------------------- |
| `-C`, `--config-path PATH` | Path to the `pyproject.toml` file of the project    |
| `--cross-build-dir PATH`   | Path to the cross-build directory (not for Windows) |
| `--cache-dir       PATH`   | Path to the cache directory                         |
| `--toolchain-dir   PATH`   | Path to the toolchain directory                     |
| `--clean`                  | Clean build artifacts first (only for `build`)      |
| `-v`, `--verbose     N`    | Set the logging verbosity level                     |

#### Platforms

The following target platforms are supported:

| Platform | Description                   |
| -------- | ----------------------------- |
| Windows  | Build for Microsoft Windows   |
| Linux    | Build for Linux distributions |
| macOS    | Build for Apple macOS         |
| Android  | Cross-compile for Android     |
| iOS      | Cross-compile for Apple iOS   |

#### Commands

The following commands are available:

| Command     | Description                                                        |
| ----------- | ------------------------------------------------------------------ |
| build       | Build Python C extensions                                          |
| clean       | Clean build artifacts                                              |
| package     | Create a distribution package                                      |
| test        | Check that the built Python C extensions can be imported           |
| apt-restore | Restore the `apt` settings after an interrupted build (only Linux) |

> [!WARNING]
> The `test` command is not available for Android and iOS.

#### Platform Options

The following options are available for specific platforms:

**Windows**

| Option               | Description                      |
| -------------------- | -------------------------------- |
| `--vswhere     PATH` | Path to the `vswhere` executable |

**Linux**

| Option           | Description                     |
| ---------------- | ------------------------------- |
| `--sysroot PATH` | Path to the `sysroot` directory |

> [!NOTE]
> CPython is not built again when `--sysroot` changes. Add `--clean` to rebuild it.

**macOS**

| Option                        | Description                     |
| ----------------------------- | ------------------------------- |
| `--sdk               SDK`     | Path to the macOS SDK           |
| `--deployment-target VERSION` | Minimum supported macOS version |

> [!NOTE]
> CPython is not built again when `--sdk` changes. Add `--clean` to rebuild it.

**Android**

| Option               | Description                                          |
| -------------------- | ---------------------------------------------------- |
| `--android-ndk PATH` | Path to the Android NDK (downloaded if not provided) |
| `--android-api API`  | Android API level to target                          |

> [!NOTE]
> CPython is not built again when `--android-ndk` changes. Add `--clean` to rebuild it.

**iOS**

| Option                        | Description                    |
| ----------------------------- | ------------------------------ |
| `--sdk               SDK`     | Path to the iOS SDK            |
| `--deployment-target VERSION` | Minimum supported iOS version  |
| `--simulator`                 | Build for the iOS simulator    |

> [!NOTE]
> CPython is not built again when `--sdk` changes. Add `--clean` to rebuild it.

#### Command Options

The following options are available for each command.

##### Build Options

The following options are available for the `build` command:

| Option                      | Description                                                    |
| --------------------------- | -------------------------------------------------------------- |
| `-m`, `--module MODULE`     | Extension modules to build, such as `_core`                    |
| `-a`, `--arch ARCH`         | Target architectures: `x86`, `x86_64`, `armv7a` or `arm64`     |
| `--cpython-version VERSION` | CPython version: `3.12` to `3.16` (default: `3.14`)            |
| `--python-inplace`          | Use the installed Python instead of downloading CPython        |
| `--cpython-source METHOD`   | CPython download method: `git`, `curl` or `httpx`              |
| `--cpython-dest PATH`       | Destination directory for CPython source                       |
| `--optimize LEVEL`          | Optimization level: `O0`, `O1`, `O2`, `O3`, `Osize` or `Ofast` |
| `-j`, `--jobs N`            | Number of parallel build jobs                                  |
| `-g`, `--debug`             | Enable debug information                                       |
| `--perf`                    | Enable performance profiling                                   |
| `-D`, `--define MACRO`      | Define a macro, such as `NAME` or `NAME=1`                     |
| `-U`, `--undefine MACRO`    | Undefine a macro                                               |
| `-I`, `--include-dirs PATH` | Additional header search directories                           |
| `-E`, `--exclude PATTERN`   | Exclude source files or directories                            |
| `--py-limited-api VERSION`  | Support this Python version and later (default: `3.9`)         |

> [!NOTE]
> If the `--module` option is not specified, all available extension modules 
> are built by default.

> [!NOTE]
> - Android needs CPython 3.13 or later. iOS needs 3.15 or later, and builds for 3.15 by default.
> - CPython 3.16 is still in development, and extensions cannot be built for it on Windows yet.
> - A project directory holds one CPython version. To build for another one, use another directory,
>   or remove `.cpython`, `cross-build` and `.extensions` first.

> [!NOTE]
> `--python-inplace` builds with the Python that runs tensor, so nothing is downloaded and the build takes seconds.
> It only works for the platform and architecture of that Python, which needs its header files, such as from `python3-dev` on Ubuntu.
> `test` uses the same Python. `package` does not change.

> [!NOTE]
> `--py-limited-api` builds one package for Python 3.9 and later, whatever `--cpython-version` is. To start from a later version, add it, such as `--py-limited-api 3.12`. Without this option, the package only supports the version it was built with.
> The C code can only use the [limited API](https://docs.python.org/3/c-api/stable.html) of the oldest version.
> `test` only imports the modules with the CPython they were built with, so also try the package with the oldest version.

##### Clean Options

The following options are available for the `clean` command:

| Option              | Description                   |
| ------------------- | ----------------------------- |
| `-a`, `--arch ARCH` | Target architectures to clean |

> [!NOTE]
> `clean` also deletes the CPython build of the target, so the next build takes a long time again.

##### Package Options

The following options are available for the `package` command:

| Option                     | Description                                         |
| -------------------------- | --------------------------------------------------- |
| `-a`, `--arch   ARCH`      | Target architectures to package                     |
| `--package-dest PATH`      | Destination path for the created package            |
| `--manylinux    MANYLINUX` | Linux standard to require, such as `manylinux_2_28` |
| `--format       FORMAT`    | Package format: `wheel`, `zip` or `tar`             |

Example:

```bash
tensor --verbose 3 Linux package --arch x86_64 --format wheel
```

> [!NOTE]
> Linux packages are checked with [auditwheel](https://github.com/pypa/auditwheel) and tagged with the oldest `manylinux` standard they support, so they can only be created on Linux.
> With `--manylinux`, the command fails if the package does not comply with that standard.
> To support older distributions, build on one, such as in a [manylinux container](https://github.com/pypa/manylinux), or with an older `--sysroot`.

##### Test Options

The following options are available for the `test` command:

| Option              | Description                                             |
| ------------------- | ------------------------------------------------------- |
| `-a`, `--arch ARCH` | Target architecture to test. It must match this machine |

> [!NOTE]
> The `--arch` option is available for all commands except `apt-restore`. If it is not specified, `test` uses the architecture
> of this machine, and `build` and `package` use `arch` from `pyproject.toml`. Otherwise, the commands
> apply to all architectures of the target platform.

### 🍃 Build Workflow

A typical build workflow may look like:

```bash
# Build extensions
tensor Linux build --arch x86_64

# Run tests
tensor Linux test

# Create distribution packages
tensor Linux package --arch x86_64
```

### 💤 Logging

Use `-v` or `--verbose` to control the amount of information displayed during execution.

| Level | Description                                                             |
| ----- | ----------------------------------------------------------------------- |
| `0`   | Show only warnings, errors, alerts, and critical messages.              |
| `1`   | Show informational messages, build steps, and results.                  |
| `2`   | Show executed commands and additional build output.                     |
| `3`   | Show debug and trace information, including detailed subprocess output. |

Example:

```bash
tensor --verbose 3 Linux build
```

Higher verbosity levels provide progressively more information about the build process and are useful for diagnosing build failures.

### 💡 Help

Display the main help message:

```bash
tensor --help
```

Display platform help:

```bash
tensor Linux --help
```

Display command help:

```bash
tensor Linux build --help
```

### 📜 License

tensor is licensed under the [MIT License](https://github.com/fermsoftware/tensor/blob/main/LICENSE). The bundled `progressbar` library in `tensor/lib/progressbar` is licensed under the [LGPL 2.1 or later](https://github.com/fermsoftware/tensor/blob/main/LICENSES/LGPL-2.1-or-later.txt).
