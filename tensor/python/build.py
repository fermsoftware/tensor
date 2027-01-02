
import sys
import subprocess

from pathlib import Path

from ..configs import CPYTHON_DIR, HOST_PYTHON_DIR

from .utils import mark_python_built


def build_native_python() -> None:
    """
    Builds the native Python interpreter from source code.

    On Windows, the CPython build script is used to build the 64-bit
    interpreter. On Unix-like systems, the `configure` script is run
    followed by a parallel `make` build.

    :raises FileNotFoundError:
        If the build script or configure script does not exist.
    :raises RuntimeError:
        If the build command fails with a non-zero exit code.
    """

    from ..utils.cmd import run_command, join_command
    from ..utils.cpu import get_workers
    from ..utils.logger import logger
    from ..utils.path import ensure_dir

    def is_build_script_exists(path: Path) -> str:
        """Whether the build script exists and returns the path as a string."""
        if not path.exists():
            raise FileNotFoundError(
                "The build script '%s' does not exist." % (path, )
            )
        if sys.platform == "win32":
            return str(path)
        return path.as_posix()

    #: Create the host Python directory if it does not exist.
    if sys.platform != "win32":
        ensure_dir(HOST_PYTHON_DIR)

    if sys.platform == "win32":
        #: CPython Windows build documentation:
        #: https://web.archive.org/web/20220907075854/https://cpython-core-tutorial.readthedocs.io/en/latest/build_cpython_windows.html
        build_script = CPYTHON_DIR.joinpath("PCbuild", "build.bat")
        build_script = is_build_script_exists(build_script)

        cwd = None
        #: The build script automatically detects the native architecture,
        #: so the '-p <ARCH>' option is not required.
        commands = (["cmd", "/c", build_script, "-e", "-c", "Release"], )
    else:
        configure = CPYTHON_DIR.joinpath("configure")
        configure = is_build_script_exists(configure)

        cwd = HOST_PYTHON_DIR
        #: Build for the native architecture on Unix-like systems.
        commands = (["sh", configure],
                    ["make", "-j", f"{get_workers()}"])

    logger.info(
        "Building native Python interpreter from source code at '%s'.\n"
        "This may take a while depending on your system's performance." % (CPYTHON_DIR, )
    )

    for cmd in commands:
        logger.command(cmd)
        try:
            run_command(cmd, cwd=cwd, verbose=logger.verbose)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "Command '%s' failed with exit code %d." % (join_command(cmd), e.returncode)
            ) from e

    mark_python_built(HOST_PYTHON_DIR)