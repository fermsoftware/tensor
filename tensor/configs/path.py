
import sys

from pathlib import Path


#: The current working directory.
CWD = Path.cwd()

#: The directory where this package is installed.
PACKAGE_DIR = Path(__file__).resolve().parent.parent

#: The directory where the build artifacts are stored.
CACHE_DIR = Path(CWD, ".cache")

#: The directory where the build artifacts are stored.
DEPENDENCIES_DIR = Path("dependencies")

#: The directory where the downloaded dependencies are stored.
ARCHIVES_DIR = Path(DEPENDENCIES_DIR, "archives")

#: The directory where the extracted dependencies are stored.
PACKAGES_DIR = Path(DEPENDENCIES_DIR, "packages")

#: The directory where the toolchains are stored.
TOOLCHAIN_DIR = Path(CWD, ".toolchains")

#: The directory where the CPython source code is stored.
CPYTHON_DIR = Path(CWD, ".cpython")

#: The directory where the cross-build artifacts and the host 
#: Python interpreter are stored.
if sys.platform == "win32":
    CROSS_BUILD_DIR = HOST_PYTHON_DIR = Path(CPYTHON_DIR, "PCbuild")
else:
    CROSS_BUILD_DIR = Path("cross-build")
    HOST_PYTHON_DIR = Path(CROSS_BUILD_DIR, "host-python")

#: The directory where the extension modules are built.
EXTENSION_DIR = Path(CWD, ".extensions")

#: The directory where the built extension modules are stored.
WHEELHOUSE_DIR = Path(CWD, "wheelhouse")

#: The directory where ZIP distributions are stored.
ZIP_DIST_DIR = Path(CWD, "zip-dist")

#: The directory where tarball distributions are stored.
TARBALL_DIST_DIR = Path(CWD, "tarball-dist")

#: The directory where the shell scripts shipped with this package are stored.
SHELLS_DIR = Path(PACKAGE_DIR, "shells")

#: The path to the `pyproject.toml` file of the project to build.
PYPROJECT_FILE = Path(CWD, "pyproject.toml")
