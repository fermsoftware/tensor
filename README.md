<div align="center">
    <h2>tensor</h2>
</div>

<p align="center">A cross-platform tool for building, testing, and packaging your own Python C extensions.</p>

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

To build for another architecture on Ubuntu 24.04, run the build through the installer script:

```bash
ARCH=arm64 bash /path/to/tensor/shells/installers/install-linux-cross-dependencies.sh \
tensor Linux build --arch arm64
```

`ARCH` can be `x86`, `armv7a` or `arm64`. The script installs the cross-compiler and the required libraries, runs the build, and then restores your original `apt` settings, even if the build fails.

> [!NOTE]
> If the computer is turned off during the build, run the script with `--restore` to restore the settings.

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
pip install tensor
```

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

Paths are relative to the directory containing `pyproject.toml`. `sources`, `exclude` and `include-dirs` accept patterns such as `src/**/*.c`. Only `.c` files can be compiled.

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

- **One extension module:** `[[tool.tensor.extensions]]` needs `name` and `sources`, and also accepts `include-dirs`, `define-macros`, `libraries` and `library-dirs`.
- **One platform:** `[tool.tensor.windows]`, `linux`, `macos`, `android` and `ios` add to `sources`, `exclude`, `include-dirs`, `define-macros`, `libraries` and `library-dirs`.
- **Other files:** `[tool.tensor.package-data]` maps a file or directory to its path in the package, such as `"data" = "mypkg/data"`.
- **Version from a header:** set `dynamic = ["version"]` in `[project]`, then:

```toml
[tool.tensor.version]
file = "include/version.h"
pattern = 'MYPKG_VERSION "([^"]+)"'
```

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
| `--clean`                  | Clean build artifacts before running tasks          |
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

| Command   | Description                                                        |
| --------- | ------------------------------------------------------------------ |
| build     | Build Python C extensions                                          |
| clean     | Clean build artifacts                                              |
| configure | Configure the build environment                                    |
| package   | Create a distribution package                                      |
| test      | Check that the built Python C extensions can be imported           |
| ci        | Run continuous integration tasks for the built Python C extensions |
| env       | Set up the environment for building Python C extensions            |

> [!WARNING]
> - The `configure`, `ci` and `env` commands do not work yet.
> - The `test` command is not available for Android.
> - These options have no effect yet: `--clean`, `--windows-sdk`, `--vswhere`, `--sysroot` and `--sdkroot`.

#### Platform Options

The following options are available for specific platforms:

**Windows**

| Option               | Description                      |
| -------------------- | -------------------------------- |
| `--windows-sdk PATH` | Path to the Windows SDK          |
| `--vswhere     PATH` | Path to the `vswhere` executable |

**Linux**

| Option           | Description                     |
| ---------------- | ------------------------------- |
| `--sysroot PATH` | Path to the `sysroot` directory |

**macOS**

| Option                        | Description                     |
| ----------------------------- | ------------------------------- |
| `--sdk               SDK`     | Path to the macOS SDK           |
| `--sdkroot           PATH`    | Path to the SDK root directory  |
| `--deployment-target VERSION` | Minimum supported macOS version |

**Android**

| Option              | Description                 |
| ------------------- | --------------------------- |
| `--android-api API` | Android API level to target |

**iOS**

| Option                        | Description                    |
| ----------------------------- | ------------------------------ |
| `--sdk               SDK`     | Path to the iOS SDK            |
| `--sdkroot           PATH`    | Path to the SDK root directory |
| `--deployment-target VERSION` | Minimum supported iOS version  |
| `--simulator`                 | Build for the iOS simulator    |

#### Command Options

The following options are available for each command.

##### Build Options

The following options are available for the `build` command:

| Option                      | Description                                                    |
| --------------------------- | -------------------------------------------------------------- |
| `-m`, `--module MODULE`     | Extension modules to build, such as `_core`                    |
| `-a`, `--arch ARCH`         | Target architectures: `x86`, `x86_64`, `armv7a` or `arm64`     |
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
| `--py-min-version VERSION`  | Minimum Python version                                         |
| `--py-max-version VERSION`  | Maximum Python version                                         |
| `--py-limited-api`          | Build with Python Limited API support                          |

> [!NOTE]
> If the `--module` option is not specified, all available extension modules 
> are built by default.

##### Clean Options

The following options are available for the `clean` command:

| Option              | Description                   |
| ------------------- | ----------------------------- |
| `-a`, `--arch ARCH` | Target architectures to clean |

> [!NOTE]
> `clean` also deletes the CPython build of the target, so the next build takes a long time again.

##### Configure Options

The following options are available for the `configure` command:

| Option              | Description                       |
| ------------------- | --------------------------------- |
| `-a`, `--arch ARCH` | Target architectures to configure |

##### Package Options

The following options are available for the `package` command:

| Option                     | Description                                        |
| -------------------------- | -------------------------------------------------- |
| `-a`, `--arch   ARCH`      | Target architectures to package                    |
| `--package-dest PATH`      | Destination path for the created package           |
| `--manylinux    MANYLINUX` | Linux standard to target, such as `manylinux_2_28` |
| `--format       FORMAT`    | Package format: `wheel`, `zip` or `tar`            |

Example:

```bash
tensor --verbose 3 Linux package --arch x86_64 --format wheel --manylinux manylinux_2_28
```

##### Test Options

The following options are available for the `test` command:

| Option              | Description                                             |
| ------------------- | ------------------------------------------------------- |
| `-a`, `--arch ARCH` | Target architecture to test. It must match this machine |

##### CI Options

The following options are available for the `ci` command:

| Option              | Description                       |
| ------------------- | --------------------------------- |
| `-a`, `--arch ARCH` | Target architectures for CI tasks |

##### Environment Options

The following options are available for the `env` command:

| Option              | Description                    |
| ------------------- | ------------------------------ |
| `-a`, `--arch ARCH` | Target architectures to set up |

> [!NOTE]
> The `--arch` option is available for all commands. If it is not specified, `test` uses the architecture 
> of this machine, and the other commands apply to all architectures of the target platform.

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

The license of tensor has not been chosen yet. The bundled `progressbar` library in `tensor/lib/progressbar` is licensed under the LGPL.
