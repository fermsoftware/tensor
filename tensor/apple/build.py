
import shlex
import sysconfig
import subprocess

from dataclasses import asdict
from pathlib import Path

from ..models import Platform, BuildOption, TargetOption, PythonConfig
from ..common import build_target
from ..configs import (
    APPLE_DEPENDENCY_URLS,
    APPLE_DEPENDENCIES,
    APPLE_DEPLOYMENT_TARGETS,
    CPYTHON_DIR,
    SHELLS_DIR,
    get_apple_archs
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
    is_native,
    parse_stdout_env,
    logger
)


def setup_apple_env(platform: Platform, host: str | None = None, prefix_dir: Path | None = None,
                    deployment_target: str | None = None, sdk: Path | None = None) -> dict[str, str]:
    """
    Set up the Apple environment for building CPython.

    :param platform:
        The Apple platform to build for, such as macOS or iOS.
    :param host:
        The Apple target host, such as `arm64-apple-ios`.
    :param prefix_dir:
        The directory containing the dependencies used by the build.
        If omitted, the default prefix configured by the setup script is used.
    :param deployment_target:
        The minimum supported version of the target platform.
    :param sdk:
        The path to the Apple SDK. If omitted, `xcrun` locates it.

    :return:
        A dictionary containing the environment variables required for the
        Apple build.

    :raises FileNotFoundError:
        If the iOS environment setup script does not exist.
    :raises RuntimeError:
        If the setup script fails or the environment variables cannot be
        extracted from its output.
    """

    script = Path(SHELLS_DIR, "env", "setup-apple-env.sh")
    if not script.exists():
        raise FileNotFoundError(
            "The Apple setup script '%s' does not exist." % (script, )
        )

    cmd = f"set -eu; PLATFORM={platform.value} HOST={host} PREFIX={shlex.quote(str(prefix_dir))}"

    if deployment_target:
        cmd += f" APPLE_DEPLOYMENT_TARGET={shlex.quote(deployment_target)}"

    if sdk is not None:
        cmd += f" APPLE_SDK_PATH={shlex.quote(str(sdk))}"

    cmd += f" . {shlex.quote(str(script))}; export -p"

    logger.command(cmd)

    try:
        result = run_command(cmd, shell=True, stdout=subprocess.PIPE, encoding="utf-8")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to setup the iOS environment."
        ) from e

    env = parse_stdout_env(result.stdout)

    if not is_native(host):
        #: Predefine configure check results required for cross-compilation.
        env["ac_cv_file__dev_ptmx"] = "no"
        env["ac_cv_file__dev_ptc"] = "no"
        env["ac_cv_func_sendfile"] = "no"

    logger.env(env)

    return env


def configure_apple(build_dir: Path, platform: Platform, host: str, *, prefix_dir: Path | None = None,
                    env: dict[str, str] | None = None, verbose: bool = False) -> None:
    """
    Configure CPython for the Apple platform.

    :param build_dir:
        The directory where the CPython build will take place.
    :param platform:
        The Apple platform to build for, such as macOS or iOS.
    :param host:
        The Apple target host, such as `arm64-apple-ios`.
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
           #: Do not bootstrap pip during the build.
           "--without-ensurepip",
           #: Do not build the static libpython archive.
           "--without-static-libpython",
           #: Skip CPython's test modules, which are unnecessary for the target build.
           "--disable-test-modules",
           #: Disable remote debugging, which requires target-specific
           #: platform APIs that cannot be probed during cross-compilation.
           "--without-remote-debug"]

    #: macOS
    if platform == Platform.macOS:
        if is_native(host):
            #: Enable compiler optimizations for the build.
            # cmd.append("--enable-optimizations")
            ...
        else:
            #: Disable IPv6 to avoid cross-compilation failures during 
            #: `getaddrinfo` checks.
            cmd.append("--disable-ipv6")
            #: macOS target platform.
            cmd.append(f"--host={host}")
            #: The GNU build triplet of the native build machine.
            cmd.append(f"--build={sysconfig.get_config_var('BUILD_GNU_TYPE')}")
            #: The native Python interpreter to run build-time Python tools.
            cmd.append(f"--with-build-python={get_python_interpreter()}")

        #: Build libpython as a shared library.
        cmd.append("--enable-shared")
        #: Install the built CPython into the specified build directory.
        #: This path must be absolute for CPython's build configuration.
        cmd.append(f"--prefix={build_dir.as_posix()}")

        if prefix_dir is not None:
            #: The OpenSSL installation provided by the Android dependencies.
            cmd.append(f"--with-openssl={prefix_dir.as_posix()}")

    #: iOS
    elif platform == Platform.iOS:
        #: iOS target platform.
        cmd.append(f"--host={host}")
        #: The GNU build triplet of the native build machine.
        cmd.append(f"--build={sysconfig.get_config_var('BUILD_GNU_TYPE')}")
        #: The native Python interpreter to run build-time Python tools.
        cmd.append(f"--with-build-python={get_python_interpreter()}")
        #: Build Python as an iOS framework.
        cmd.append("--enable-framework")

        if prefix_dir is not None:
            #: The OpenSSL installation provided by the Android dependencies.
            cmd.append(f"--with-openssl={prefix_dir.as_posix()}")

            #: Specify the include directory for the liblzma headers.
            cmd.append(f"LIBLZMA_CFLAGS=-I{prefix_dir}/include")
            #: Specify the library directory and library name for liblzma.
            cmd.append(f"LIBLZMA_LIBS=-L{prefix_dir}/lib -llzma")

            #: Specify the include directory for the libffi headers.
            cmd.append(f"LIBFFI_CFLAGS=-I{prefix_dir}/include")
            #: Specify the library directory and library name for libffi.
            cmd.append(f"LIBFFI_LIBS=-L{prefix_dir}/lib -lffi")

            #: Specify the include directory for the libmpdec headers.
            cmd.append(f"LIBMPDEC_CFLAGS=-I{prefix_dir}/include")
            #: Specify the library directory and library name for libmpdec.
            cmd.append(f"LIBMPDEC_LIBS=-L{prefix_dir}/lib -lmpdec")

            #: Specify the include directory for the libzstd headers.
            cmd.append(f"LIBZSTD_CFLAGS=-I{prefix_dir}/include")
            #: Specify the library directory and library name for libzstd.
            cmd.append(f"LIBZSTD_LIBS=-L{prefix_dir}/lib -lzstd")

    logger.command(cmd)

    try:
        run_command(cmd, cwd=build_dir, env=env, verbose=verbose)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to configure the %s build for '%s'." % (platform.value, host, )
        ) from e


def make_apple(build_dir: Path, host: str, *, env: dict[str, str] | None = None, jobs: int | None = None,
               verbose: bool = False) -> None:
    """
    Build CPython for the Apple platform.

    :param build_dir:
        The directory where the CPython build will take place.
    :param host:
        The Apple target host, such as `arm64-apple-ios`.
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
                "Failed to build Apple CPython for '%s'." % (host, )
            ) from e

    mark_python_built(build_dir)


def build_apple(options: BuildOption) -> None:
    """
    Build extension for the Apple platform.

    :param options:
        An instance of :class:`BuildOption` containing the options for
        building extensions for the Apple platform.
    """

    from .utils import get_apple_target

    kwargs = asdict(options)

    platform = options.platform
    platform_options = options.platform_options

    simulator = getattr(platform_options, "simulator", False)

    archs = get_apple_archs(platform, options.arch, simulator)

    cross_build_dir = options.cross_build_dir
    cache_dir = options.cache_dir
    jobs = options.jobs

    python_config = PythonConfig(**kwargs["py_options"])
    python_inplace = options.py_options.python_inplace

    target = get_apple_target(platform_options)

    manifest = Manifest()

    manifest["python"]["version"] = python_config.version
    manifest["python"]["tag"] = python_config.cpython_tag
    manifest["python"]["abi"] = python_config.soabi_tag
    #: The `test` command needs it.
    manifest["python"]["executable"] = python_config.executable

    manifest["target"]["platform"] = platform.value

    with logger.phase(f"Build {platform.value} {target}"):
        for arch in archs:
            #: Always build for an explicit version, so that the binaries match
            #: the version in the wheel tag.
            deployment_target = platform_options.deployment_target or APPLE_DEPLOYMENT_TARGETS[platform][arch]
            manifest["environment"]["deployment_target"] = deployment_target

            p = get_platform(platform, arch, python_inplace=python_inplace,
                             **{**asdict(platform_options), "deployment_target": deployment_target})

            host = p.host

            #: For iOS, CPython and Clang read the deployment target from the
            #: host triplet, such as `arm64-apple-ios15.0-simulator`.
            cpython_host = host
            if platform == Platform.iOS:
                cpython_host = host.replace("-ios", f"-ios{deployment_target}")

            #: An empty directory would look like a CPython that was downloaded.
            build_dir = p.extension_dir() if python_inplace else p.build_dir(build_dir=cross_build_dir)
            prefix_dir = p.prefix_dir(cache_dir=cache_dir, ensure_dir=False)

            manifest["target"]["arch"] = arch.value
            manifest["target"]["triple"] = host

            write_manifest(p.manifest_file, manifest)

            if not python_inplace:
                with logger.section(f"Prepare Dependencies for {arch.value} {target}"):
                    download_dependencies(APPLE_DEPENDENCY_URLS[platform], host, APPLE_DEPENDENCIES[platform],
                                          cache_dir=cache_dir, jobs=jobs)

                with logger.section(f"Setup Environment for {arch.value} {target}"):
                    env = setup_apple_env(platform, cpython_host, prefix_dir, deployment_target,
                                          sdk=platform_options.sdk)

                with logger.section(f"Configure CPython for {platform.value} - {arch.value} {target}"):
                    configure_apple(build_dir, platform, cpython_host, prefix_dir=prefix_dir, env=env, verbose=logger.verbose)

                with logger.section(f"Build libpythonX.X for {platform.value} - {arch.value} {target}"):
                    make_apple(build_dir, host, env=env, jobs=jobs, verbose=logger.verbose)

            with logger.section(f"Build Extension for {platform.value} - {arch.value} {target}"):
                    target_options = TargetOption(**kwargs)
                    build_target(p, build_dir, target_options)