import subprocess

from pathlib import Path
from typing import Iterable

from ..models import Arch, Platform, ProjectConfig
from ..platforms import PlatformBase
from ..python import get_python_interpreter
from ..utils import detect_platform, detect_arch, run_command, logger


#: Imports the extension module given by its name and path.
_IMPORT_SCRIPT = """
import sys
from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location(*sys.argv[1:])
spec.loader.exec_module(module_from_spec(spec))
"""


def test(platform: PlatformBase, project: ProjectConfig, cross_build_dir: Path) -> None:
    """
    Test the extension modules for the specified platform.

    Each one is imported by the CPython interpreter it was built for, because
    the interpreter running this tool can be a different version.

    :param platform:
        An instance of :class:`PlatformBase` representing the target platform.
    :param project:
        The project that the extension modules belong to.
    :param cross_build_dir:
        The directory containing the CPython builds.

    :raise RuntimeError:
        If nothing was built, or if an extension module cannot be imported.
    """

    target = f"{platform.name.value} ({platform.arch.value})"

    build_dir = platform.build_dir(build_dir=cross_build_dir, ensure_dir=False)
    manifest = platform.manifest if platform.manifest_file.is_file() else {}
    #: Only set if the extension modules were built with an installed Python.
    executable = manifest.get("python", {}).get("executable")
    interpreter = executable or get_python_interpreter(build_dir)
    if interpreter is None:
        raise RuntimeError(
            "No CPython build was found for %s in '%s'. Run the 'build' command first." % (target, build_dir)
        )

    paths = platform.find_extensions(project)
    if not paths:
        raise RuntimeError(
            "No built extension modules were found for %s. Run the 'build' command first." % (target, )
        )

    #: On Linux, the interpreter and the extension modules need the shared
    #: libpython from the same build.
    env = None if executable else {"LD_LIBRARY_PATH": platform.python_library_dir(cross_build_dir)}

    for path in paths:
        name = path.name.split(".", 1)[0]
        cmd = [interpreter, "-I", "-c", _IMPORT_SCRIPT, name, str(path)]

        try:
            run_command(cmd, env=env)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "Failed to import '%s' from '%s'." % (name, path)
            ) from e

        logger.success(
            f"Imported {name} from {path}"
        )


def select_archs(platform: Platform, arch: Arch | tuple[Arch, ...], archs: Iterable[Arch]) -> list[Arch]:
    """
    Selects the architectures that can be tested on this machine.

    The others are skipped, unless they were requested.

    :param platform:
        The platform to test.
    :param arch:
        The architectures given on the command line, or :attr:`Arch.All`.
    :param archs:
        The architectures to choose from.

    :return:
        The architectures to test.

    :raise ValueError:
        If the platform or a requested architecture cannot be tested.
    """

    host_platform, host_arch = detect_platform(), detect_arch()
    selected = [a for a in archs if a == host_arch]

    if platform != host_platform or not selected or (arch != Arch.All and len(selected) != len(archs)):
        raise ValueError(
            "This machine can only test extension modules for %s (%s)." % (host_platform, host_arch)
        )

    return selected
