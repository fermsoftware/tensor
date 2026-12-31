import sys
import sysconfig

from pathlib import Path

from ..models import Arch
from ..configs import CPYTHON_TAG_MAP


def get_inplace_version() -> str:
    """
    Returns the version of the Python that runs this tool.

    :return:
        The version in the format `major.minor`.
    """

    return "%d.%d" % sys.version_info[:2]


def get_inplace_arch() -> Arch:
    """
    Returns the architecture of the Python that runs this tool, which can be
    another one than that of the machine, such as a 32-bit Python on Windows.

    :return:
        The architecture.
    """

    from ..utils.detector import detect_arch

    #: Such as `win32`, `win-amd64`, `linux-x86_64` or `macosx-11.0-universal2`.
    machine = sysconfig.get_platform().rpartition("-")[2]
    if machine == "win32":
        machine = "x86"
    elif machine == "universal2":
        machine = None
    return Arch(detect_arch(machine))


def get_inplace_library_dir() -> Path:
    """
    Returns the directory with the import libraries of the Python that runs this tool.

    :return:
        The path to the directory.
    """

    return Path(sys.base_prefix, "libs" if sys.platform == "win32" else "lib")


def check_inplace_python() -> None:
    """
    Checks that the Python that runs this tool can build extensions.

    :raise ValueError:
        If its version is not supported, or if it has no header files.
    """

    version = get_inplace_version()

    if version not in CPYTHON_TAG_MAP:
        raise ValueError(
            "Python %s is not supported. Supported versions are: %s." % (version, ", ".join(CPYTHON_TAG_MAP))
        )

    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise ValueError("The free-threaded build of Python is not supported.")

    files = [Path(sysconfig.get_path("include"), "Python.h")]
    if sys.platform == "win32":
        files.append(get_inplace_library_dir().joinpath("python%d%d.lib" % sys.version_info[:2]))

    for file in files:
        if not file.is_file():
            raise ValueError(
                "'%s' does not exist. Install the development files of Python %s, such as the package "
                "python%s-dev on Ubuntu." % (file, version, version)
            )
