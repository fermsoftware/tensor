
import shlex
import sysconfig
import subprocess

from dataclasses import asdict
from pathlib import Path

from ..models import BuildOption, TargetOption, PythonConfig, get_archs
from ..common import build_target
from ..configs import (
    LINUX_ARCHITECTURES,
    CPYTHON_DIR,
    SHELLS_DIR
)
from ..platforms import get_platform
from ..python import (
    is_python_configured,
    is_python_built,
    mark_python_built,
    get_python_interpreter
)
from ..utils import (
    run_command,
    write_manifest,
    Manifest,
    get_workers,
    is_native,
    parse_stdout_env,
    logger
)

from .cross import cross_dependencies


def setup_linux_env(host: str, sysroot: Path | None = None) -> dict[str, str]:
    """
    Set up the Linux environment for building CPython.

    :param host:
        The Linux target host, such as `x86_64-linux-gnu`.
    :param sysroot:
        The sysroot of the target. If omitted, the one of the compiler is used.

    :return:
        A dictionary containing the environment variables required for the
        Linux build.
    
    :raises FileNotFoundError:
        If the Linux environment setup script does not exist.
    :raises RuntimeError:
        If the setup script fails or the environment variables cannot be
        extracted from its output.
    """

    script = Path(SHELLS_DIR, "env", "setup-linux-env.sh")
    if not script.exists():
        raise FileNotFoundError(
            "The Linux setup script '%s' does not exist." % (script, )
        )

    cmd = f"set -eu; HOST={host}"

    if sysroot is not None:
        cmd += f"; SYSROOT={shlex.quote(str(sysroot))}"

    cmd += f"; . {shlex.quote(str(script))}; export -p"

    logger.command(cmd)

    try:
        result = run_command(cmd, shell=True, stdout=subprocess.PIPE, encoding="utf-8")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to setup the Linux environment."
        ) from e

    env = parse_stdout_env(result.stdout)

    if not is_native(host):
        #: Predefine configure check results required for cross-compilation.
        env["ac_cv_file__dev_ptmx"] = "yes"
        env["ac_cv_file__dev_ptc"] = "no"
        env["ac_cv_buggy_getaddrinfo"] = "no"

    logger.env(env)

    return env


def configure_linux(build_dir: Path, host: str, prefix_dir: Path | None = None,
                    env: dict[str, str] | None = None, verbose: bool = False) -> None:
    """
    Configure CPython for the Linux platform.

    :param build_dir:
        The directory where the CPython build will take place.
    :param host:
        The Linux target host, such as `x86_64-linux-gnu`.
    :param prefix_dir:
        The directory containing the dependencies used by the build.
    :param env:
        Environment variables to set for the configure script.
    :param verbose:
        If True, prints the configure command output to the console. Default is False.

    :raise FileNotFoundError:
        If the configure script does not exist.
    :raise RuntimeError:
        If the configure script fails to run successfully.
    """

    if is_python_configured(build_dir):
        logger.success(
            f"{build_dir} is already configured, skipping configuration."
        )
        return

    configure = CPYTHON_DIR.joinpath("configure")
    if not configure.exists():
        raise FileNotFoundError(
            "The configure script '%s' does not exist." % (configure, )
        )

    cmd = ["sh", configure.as_posix(),
           #: Install the cross-built CPython into the specified build directory.
           #: This path must be absolute for CPython's cross-compilation setup.
           f"--prefix={build_dir.as_posix()}",

           #: Do not bootstrap pip during the build.
           "--without-ensurepip",
           #: Build libpython as a shared library.
           "--enable-shared",
           #: Do not build the static libpython archive.
           "--without-static-libpython",
           #: Skip CPython's test modules, which are unnecessary for the target build.
           "--disable-test-modules"]

    if not is_native(host):
        #: Disable IPv6 to avoid cross-compilation failures during 
        #: `getaddrinfo` checks.
        cmd.append("--disable-ipv6")
        #: Linux target platform.
        cmd.append(f"--host={host}")
        #: The GNU build triplet of the native build machine.
        cmd.append(f"--build={sysconfig.get_config_var('BUILD_GNU_TYPE')}")
        #: The native Python interpreter to run build-time Python tools.
        cmd.append(f"--with-build-python={get_python_interpreter()}")

    logger.command(cmd)

    try:
        run_command(cmd, cwd=build_dir, env=env, verbose=verbose)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to configure the Linux build for '%s'." % (host, )
        ) from e


def make_linux(build_dir: Path, host: str, *, env: dict[str, str] | None = None, jobs: int | None = None,
               verbose: bool = False) -> None:
    """
    Build CPython for the Linux platform.

    :param build_dir:
        The directory where the CPython build will take place.
    :param host:
        The Linux target host, such as `x86_64-linux-gnu`.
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

    make = ["make", "-j", f"{get_workers(jobs)}"]
    install = ["make", "install"]

    for cmd in (make, install):
        logger.command(cmd)
        try:
            run_command(cmd, cwd=build_dir, env=env, verbose=verbose)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "Failed to build Linux CPython for '%s'." % (host, )
            ) from e

    mark_python_built(build_dir)


def build_linux(options: BuildOption) -> None:
    """
    Build the Python C Extension for the Linux platform.

    :param options:
        An instance of :class:`BuildOption` containing the options for
        building extensions for the Linux platform.
    """

    kwargs = asdict(options)

    platform = options.platform
    platform_options = options.platform_options

    archs = get_archs(options.arch, LINUX_ARCHITECTURES)

    cross_build_dir = options.cross_build_dir
    cache_dir = options.cache_dir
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
                prefix_dir = p.prefix_dir(cache_dir=cache_dir)

                manifest["target"]["arch"] = arch.value
                manifest["target"]["triple"] = host

                write_manifest(p.manifest_file, manifest)

                if not python_inplace:
                    with cross_dependencies(arch, host, build_dir, platform_options.sysroot):
                        with logger.section(f"Setup Environment for {arch.value}"):
                            env = setup_linux_env(host, platform_options.sysroot)

                        with logger.section(f"Configure CPython for {platform.value} - {arch.value}"):
                            configure_linux(build_dir, host, prefix_dir=prefix_dir, env=env, verbose=logger.verbose)

                        with logger.section(f"Build libpythonX.X for {platform.value} - {arch.value}"):
                            make_linux(build_dir, host, env=env, jobs=jobs, verbose=logger.verbose)

                with logger.section(f"Build Extension for {platform.value} - {arch.value}"):
                    target_options = TargetOption(**kwargs)
                    build_target(p, build_dir, target_options)