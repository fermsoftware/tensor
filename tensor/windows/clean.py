
import subprocess

from ..models import CleanOption, get_archs
from ..common import clean
from ..configs import WINDOWS_ARCHITECTURES, WINDOWS_ARCH_ALIASES, CPYTHON_DIR
from ..platforms import get_platform
from ..utils import run_command, logger


def clean_windows(options: CleanOption) -> None:
    """
    Clean the build artifacts for the Windows platform.

    :param options:
        An instance of :class:`CleanOption` containing the options for 
        cleaning the build artifacts.
    """

    archs = get_archs(options.arch, WINDOWS_ARCHITECTURES)

    platform = options.platform
    cross_build_dir = options.cross_build_dir

    #: Use `PCbuild/build.bat` with `-t Clean` to clean the build artifacts 
    #: for each architecture.
    clean_script = CPYTHON_DIR.joinpath("PCbuild", "build.bat")
    #: Without CPython, there are only extension modules, built with `--python-inplace`.
    has_cpython = CPYTHON_DIR.exists()
    if has_cpython and not clean_script.exists():
        raise FileNotFoundError(
            "The clean script '%s' does not exist." % (clean_script, )
        )

    for arch in archs if has_cpython else ():
        p = get_platform(platform, arch)

        #: Get the architecture alias for the specified host.
        #: 
        #: This is necessary because the build script expects 
        #: architecture names in a specific format (e.g., "Win32"
        #: instead of "win32").
        ms_arch = WINDOWS_ARCH_ALIASES[p.host]

        cmd = ["cmd.exe", "/d", "/c", str(clean_script), "-t", "Clean", "-p", ms_arch]

        logger.command(cmd)

        try:
            run_command(cmd, cwd=clean_script.parent, verbose=logger.verbose)
        except subprocess.CalledProcessError:
            logger.info(
                "%s does not have a cleanable build configuration for %s (%s), "
                "skipping clean." % (platform.value, arch.value, ms_arch)
            )

    clean(platform, archs, cross_build_dir)