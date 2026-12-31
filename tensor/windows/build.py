
import sys
import subprocess

from dataclasses import asdict
from pathlib import Path

from ..models import BuildOption, TargetOption, PythonConfig, get_archs
from ..common import build_target
from ..configs import (
    WINDOWS_ARCHITECTURES,
    WINDOWS_ARCH_ALIASES,
    CPYTHON_DIR,
    CROSS_BUILD_DIR
)
from ..platforms import get_platform
from ..python import is_python_built, mark_python_built
from ..utils import (
    run_command,
    write_manifest,
    Manifest,
    logger
)


def make_windows(build_dir: Path, host: str, *, env: dict[str, str] | None = None, jobs: int | None = None,
                 verbose: bool = False) -> None:
    """
    Build CPython for the Windows platform.

    :param build_dir:
        The directory where the CPython build will take place.
    :param host:
        The Windows target host, such as `win32`.
    :param env:
        Environment variables to set for the build commands.
    :param jobs:
        The number of parallel jobs to use for the build.
    :param verbose:
        If True, prints the build command output to the console. Default is False.

    :raise RuntimeError:
        If the build commands fail to run successfully.
    """

    if is_python_built(build_dir):
        logger.success(
            f"{build_dir} is already built, skipping build."
        )
        return

    build_script = CPYTHON_DIR.joinpath("PCbuild", "build.bat")
    if not build_script.exists():
        raise FileNotFoundError(
            "The build script '%s' does not exist." % (build_script, )
        )

    #: Get the architecture alias for the specified host.
    #: 
    #: This is necessary because the build script expects 
    #: architecture names in a specific format (e.g., "Win32"
    #: instead of "win32").
    ms_arch = WINDOWS_ARCH_ALIASES[host]

    cmd = ["cmd.exe", "/d", "/c", str(build_script),
           #: Download and install the required dependencies.
           "-e",
           #: Build for the specified architecture.
           "-p", ms_arch,
           #: Build the release version.
           "-c", "Release"]

    logger.command(cmd)

    try:
        run_command(cmd, cwd=build_script.parent, env=env, verbose=verbose)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to build Windows CPython for '%s'." % (ms_arch, )
        ) from e

    mark_python_built(build_dir)


def build_windows(options: BuildOption) -> None:
    """
    Build the Python C Extension for the Windows platform.

    :param options:
        An instance of :class:`BuildOption` containing the options for
        building extensions for the Windows platform.
    """

    kwargs = asdict(options)

    platform = options.platform
    platform_options = options.platform_options

    archs = get_archs(options.arch, WINDOWS_ARCHITECTURES)

    cross_build_dir = options.cross_build_dir

    #: `PCbuild/build.bat` always writes to the `PCbuild` directory.
    if cross_build_dir.resolve() != CROSS_BUILD_DIR.resolve():
        raise ValueError(
            "The '--cross-build-dir' option is not supported when building for Windows."
        )

    jobs = options.jobs

    python_config = PythonConfig(**kwargs["py_options"])
    python_inplace = options.py_options.python_inplace

    manifest = Manifest()

    manifest["python"]["version"] = python_config.version
    manifest["python"]["tag"] = python_config.cpython_tag
    manifest["python"]["abi"] = python_config.soabi_tag
    #: The `test` command needs it.
    manifest["python"]["executable"] = python_config.executable

    manifest["target"]["platform"] = platform.value

    with logger.phase(f"Build {platform.value}"):
        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value}"):
                p = get_platform(platform, arch, python_inplace=python_inplace, **asdict(platform_options))

                host = p.host
                #: An empty directory would look like a CPython that was downloaded.
                build_dir = p.extension_dir() if python_inplace else p.build_dir(build_dir=cross_build_dir)

                manifest["target"]["arch"] = arch.value

                write_manifest(p.manifest_file, manifest)

                with logger.section(f"Setup Environment for {arch.value}"):
                    env = p.compiler.env if sys.platform == "win32" else None

                if not python_inplace:
                    with logger.section(f"Build pythonX.lib and pythonXYZ.lib for {platform.value} - {arch.value}"):
                        make_windows(build_dir, host, env=env, jobs=jobs, verbose=logger.verbose)

                with logger.section(f"Build Extension for {platform.value} - {arch.value}"):
                    target_options = TargetOption(**kwargs)
                    build_target(p, build_dir, target_options)
