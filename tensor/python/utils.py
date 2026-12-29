
import re
import sys
import subprocess

from pathlib import Path

from ..configs import (
    CPYTHON_DIR,
    CROSS_BUILD_DIR,
    EXTENSION_DIR,
    HOST_PYTHON_DIR,
    PYTHON_MIN_VERSION,
    CPYTHON_TAG_MAP
)


#: Name of the file that marks a finished build. The interpreter cannot, because
#: it exists before the rest of CPython is built and installed.
_BUILT_FILE = "tensor-built"


def is_python_configured(build_dir: Path) -> bool:
    """
    Whether the Python interpreter is already configured in the specified build directory.

    :param build_dir:
        The base directory where the Python interpreter is built.

    :return:
        True if the Python interpreter is already configured, False otherwise.
    """

    return build_dir.joinpath("config.status").is_file()


def get_python_executable(build_dir: Path = HOST_PYTHON_DIR) -> Path | None:
    """
    Returns the path to the built Python executable if it exists.

    CPython may produce `python.exe` on case-insensitive filesystems,
    including macOS by default, to avoid conflicts with the `Python`
    source directory. On other Unix-like systems it normally produces
    `python`.

    Reference:
        https://github.com/python/devguide/blob/main/getting-started/setup-building.rst?plain=true#L235

    :param build_dir:
        The base directory where the Python interpreter is built.

    :return:
        A Path object representing the Python executable if it exists,
        otherwise None.
    """

    for name in ("python.exe", "python"):
        interpreter = build_dir.joinpath(name)
        if interpreter.is_file():
            return interpreter

    return None


def is_python_built(build_dir: Path = HOST_PYTHON_DIR) -> bool:
    """
    Whether the Python interpreter is already built and installed in the specified
    build directory.

    :param build_dir:
        The base directory where the Python interpreter is built.

    :return:
        True if the build and the installation finished, False otherwise.
    """

    if sys.platform == "win32":
        build_dir = get_python_win_interpreter_dir(build_dir)

    return build_dir.joinpath(_BUILT_FILE).is_file()


def mark_python_built(build_dir: Path) -> None:
    """
    Record that the Python interpreter was built and installed successfully.

    :param build_dir:
        The base directory where the Python interpreter is built.
    """

    if sys.platform == "win32":
        build_dir = get_python_win_interpreter_dir(build_dir)

    build_dir.joinpath(_BUILT_FILE).touch()


if sys.platform == "win32":
    def get_python_win_interpreter_dir(build_dir: Path = HOST_PYTHON_DIR) -> Path:
        """
        Get the path to the Python interpreter for Windows.

        :param build_dir:
            The base directory where the Python interpreter is built.

        :return:
            A Path object representing the full path to the Python interpreter.
        """

        from ..models import Arch
        from ..configs import WINDOWS_HOSTS
        from ..utils.detector import detect_arch

        #: CPython stores Windows build artifacts in architecture-specific
        #: subdirectories (e.g. `PCbuild/amd64` or `PCbuild/win32`).
        #: When given the `PCbuild` root directory, resolve it to the
        #: native host architecture's interpreter directory.
        if build_dir.name == "PCbuild":
            arch = Arch(detect_arch())
            host = WINDOWS_HOSTS[arch]
            return build_dir.joinpath(host)

        #: Otherwise, `build_dir` is already architecture-specific 
        #: and can be used directly.
        return build_dir


def get_python_interpreter(build_dir: Path = HOST_PYTHON_DIR) -> str | None:
    """
    Returns the path to the Python interpreter if it exists, otherwise returns None.

    :param build_dir:
        The base directory where the Python interpreter is built.

    :return:
        A string representing the path to the Python interpreter if it exists,
        otherwise None.
    """

    if sys.platform == "win32":
        build_dir = get_python_win_interpreter_dir(build_dir)

    interpreter = get_python_executable(build_dir)
    if interpreter is None:
        return None
    return str(interpreter.absolute())


def get_py_limited_api(version: str) -> str:
    """
    Returns the limited API version string for the given Python version.

    :param version:
        A string representing the Python version (e.g., "3.9").

    :return:
        A string representing the limited API version in the format "0xMMmm0000",
        where `MM` is the major version and `mm` is the minor version in hexadecimal.

    Usage:
    >>> get_py_limited_api("3.9")
    '0x03090000'
    >>> get_py_limited_api("3.10")
    '0x030A0000'
    >>> get_py_limited_api("3.11")
    '0x030B0000'
    """

    major, minor = map(int, version.split(".", 1))
    return f"0x{major:02X}{minor:02X}0000"


def get_python_host_version() -> str:
    """
    Returns the version of the host Python interpreter as a string in 
    the format `major.minor`.

    :return:
        A string representing the host Python version (e.g., "3.9").

    :raise RuntimeError:
        If the command to retrieve the Python version fails.
    """

    from ..utils import run_command

    cmd = [get_python_interpreter(), "-c", "import sys; "
                                            "print('.'.join(map(str, sys.version_info[0:2])))"]
    try:
        result = run_command(cmd, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to retrieve Python version."
        ) from e

    return result.stdout.strip()


def check_cpython_version(version: str) -> None:
    """
    Checks that the CPython in the current directory has the specified version.

    :param version:
        A string representing the required Python version (e.g., "3.14").

    :raise ValueError:
        If another version was already downloaded or built.
    """

    header = CPYTHON_DIR.joinpath("Include", "patchlevel.h")

    #: An interpreter from an unfinished build may not run.
    if is_python_built():
        found = get_python_host_version()
    elif header.is_file():
        numbers = re.findall(r"#define PY_M(?:AJOR|INOR)_VERSION\s+(\d+)", header.read_text(encoding="utf-8"))
        found = ".".join(numbers)
    else:
        return

    if found != version:
        raise ValueError(
            "This directory already has CPython %s, not %s. Build in another directory, or remove "
            "'%s', '%s' and '%s' first." % (found, version, CPYTHON_DIR, CROSS_BUILD_DIR, EXTENSION_DIR)
        )


def get_cpython_tag(version: str = PYTHON_MIN_VERSION) -> str:
    """
    Returns the CPython tag for the specified Python version.

    :param version:
        A string representing the Python version (e.g., "3.9").

    :return:
        A string representing the CPython tag (e.g., "cp39").

    :raise ValueError:
        If the specified version is not supported or does not have a 
        corresponding CPython tag.
    """

    if version not in CPYTHON_TAG_MAP:
        raise ValueError(
            "CPython tag for version %s is not supported." % (version, )
        )
    return CPYTHON_TAG_MAP[version]