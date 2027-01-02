
import os
import shlex
import sysconfig
import subprocess

from dataclasses import asdict
from pathlib import Path

from ..models import BuildOption, TargetOption, PythonConfig, get_archs
from ..common import build_target
from ..configs import (
    ANDROID_ARCHITECTURES,
    ANDROID_CMD_TOOL_SHA256,
    ANDROID_CMD_TOOL_URL,
    ANDROID_NDK,
    ANDROID_NDK_SHA256,
    ANDROID_NDK_URL,
    ANDROID_DEPENDENCY_URL,
    ANDROID_DEPENDENCIES,
    CPYTHON_DIR,
    SHELLS_DIR,
)
from ..deps import download_dependencies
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
    check_sha256,
    download_httpx,
    extract_archive,
    parse_stdout_env,
    logger
)


def setup_android_env(host: str, android_api: int, android_ndk: Path, toolchain_dir: Path,
                      prefix_dir: Path | None = None) -> dict[str, str]:
    """
    Set up the Android environment for building CPython.

    :param host:
        The Android target host, such as `aarch64-linux-android`.
    :param android_api:
        The Android API level to target.
    :param android_ndk:
        The path to the Android NDK.
    :param toolchain_dir:
        The directory containing the Android command-line tools.
    :param prefix_dir:
        The directory containing the dependencies used by the build.
        If omitted, the default prefix configured by the setup script is used.

    :return:
        A dictionary containing the environment variables required for the
        Android build.

    :raises FileNotFoundError:
        If the Android environment setup script does not exist.
    :raises RuntimeError:
        If the setup script fails or the environment variables cannot be
        extracted from its output.
    """

    script = Path(SHELLS_DIR, "env", "setup-android-env.sh")
    if not script.exists():
        raise FileNotFoundError(
            "The Android setup script '%s' does not exist." % (script, )
        )

    android_home = Path(toolchain_dir, "cmdline-tools")

    cmd = f"set -eu; HOST={host} ANDROID_API_LEVEL={android_api}"
    cmd += f" ANDROID_HOME={shlex.quote(str(android_home))} ANDROID_NDK={shlex.quote(str(android_ndk))}"

    if prefix_dir is not None:
        cmd += f" PREFIX={shlex.quote(str(prefix_dir))}"

    cmd += f" . {shlex.quote(str(script))}; export -p"

    logger.command(cmd)

    try:
        result = run_command(cmd, shell=True, stdout=subprocess.PIPE, encoding="utf-8")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to setup the Android environment."
        ) from e

    env = parse_stdout_env(result.stdout)

    logger.env(env)

    return env


def configure_android(build_dir: Path, host: str, *, prefix_dir: Path | None = None,
                      env: dict[str, str] | None = None, verbose: bool = False) -> None:
    """
    Configure CPython for the Android platform.

    :param build_dir:
        The directory where the CPython build will take place.
    :param host:
        The Android target host, such as `aarch64-linux-android`.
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
           #: Android target platform.
           f"--host={host}",
           #: The GNU build triplet of the native build machine.
           f"--build={sysconfig.get_config_var('BUILD_GNU_TYPE')}",
           #: The native Python interpreter to run build-time Python tools.
           f"--with-build-python={get_python_interpreter()}",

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

    if prefix_dir is not None:
        #: The OpenSSL installation provided by the Android dependencies.
        cmd.append(f"--with-openssl={prefix_dir.as_posix()}")

    logger.command(cmd)

    try:
        run_command(cmd, cwd=build_dir, env=env, verbose=verbose)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to configure the Android build for '%s'." % (host, )
        ) from e


def make_android(build_dir: Path, host: str, *, env: dict[str, str] | None = None, jobs: int | None = None,
                 verbose: bool = False) -> None:
    """
    Build CPython for the Android platform.

    :param build_dir:
        The directory where the CPython build will take place.
    :param host:
        The Android target host, such as `aarch64-linux-android`.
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
                "Failed to build Android CPython for '%s'." % (host, )
            ) from e

    mark_python_built(build_dir)


def build_android(options: BuildOption) -> None:
    """
    Build the Python C Extension for the Android platform.

    :param options:
        An instance of :class:`BuildOption` containing the options for
        building extensions for the Android platform.
    """

    kwargs = asdict(options)

    platform = options.platform
    platform_options = options.platform_options

    archs = get_archs(options.arch, ANDROID_ARCHITECTURES)

    cross_build_dir = options.cross_build_dir
    cache_dir = options.cache_dir
    toolchain_dir = options.toolchain_dir
    jobs = options.jobs

    android_api = platform_options.android_api
    android_ndk = platform_options.android_ndk

    python_config = PythonConfig(**kwargs["py_options"])

    manifest = Manifest()

    manifest["python"]["version"] = python_config.version
    manifest["python"]["tag"] = python_config.cpython_tag
    manifest["python"]["abi"] = python_config.soabi_tag

    manifest["target"]["platform"] = platform.value

    manifest["environment"]["api"] = android_api

    with logger.phase(f"Build {platform.value}"):
        with logger.section("Prepare Android Toolchain"):
            tools = [(ANDROID_CMD_TOOL_URL, ANDROID_CMD_TOOL_SHA256, "cmdline-tools")]
            #: An NDK from somewhere else belongs to the user.
            if android_ndk == Path(toolchain_dir, ANDROID_NDK.name):
                tools.append((ANDROID_NDK_URL, ANDROID_NDK_SHA256, ANDROID_NDK.name))

            for url, sha256, dest_name in tools:
                archive_name = os.path.basename(url)
                archive = Path(cache_dir, archive_name)
                download_httpx(url, archive, verbose=logger.verbose)
                check_sha256(archive, sha256)

                dest = Path(toolchain_dir, dest_name)
                extract_archive(archive, dest, method="tar", strip_components=1, exist_ok=True)

        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value}"):
                p = get_platform(platform, arch, **asdict(platform_options))

                host = p.host
                build_dir = p.build_dir(build_dir=cross_build_dir)
                prefix_dir = p.prefix_dir(cache_dir=cache_dir)

                manifest["target"]["arch"] = arch.value
                manifest["target"]["triple"] = host

                write_manifest(p.manifest_file, manifest)

                with logger.section(f"Prepare Dependencies for {arch.value}"):
                    download_dependencies(ANDROID_DEPENDENCY_URL, host, ANDROID_DEPENDENCIES,
                                          cache_dir=cache_dir, jobs=jobs)

                with logger.section(f"Setup Environment for {arch.value}"):
                    env = setup_android_env(host, android_api, android_ndk, toolchain_dir, prefix_dir)

                with logger.section(f"Configure CPython for {platform.value} - {arch.value}"):
                    configure_android(build_dir, host, prefix_dir=prefix_dir, env=env, verbose=logger.verbose)

                with logger.section(f"Build libpythonX.X for {platform.value} - {arch.value}"):
                    make_android(build_dir, host, env=env, jobs=jobs, verbose=logger.verbose)

                with logger.section(f"Build Extension for {platform.value} - {arch.value}"):
                    target_options = TargetOption(**kwargs)
                    build_target(p, build_dir, target_options)