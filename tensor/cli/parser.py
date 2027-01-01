
import argparse

from pathlib import Path

from ..models import (
    BaseOption,
    BuildOption,
    CleanOption,
    PackageOption,
    TestOption,
    ArgCommand,
    CPythonDownloadMethod,
    PackageFormat,
    EnumList,
    WindowsOption,
    LinuxOption,
    MacOSOption,
    AndroidOption,
    IOSOption,
    PythonOption,
    Arch,
    Manylinux,
    Platform,
    PositiveInt,
    UserPath
)
from ..configs import (
    ANDROID_API,
    ANDROID_ARCHITECTURES,
    ANDROID_NDK,
    APPLE_ARCHITECTURES,
    LINUX_ARCHITECTURES,
    WINDOWS_ARCHITECTURES,
    OPTIMIZE_LEVEL,
    OPTIMIZATION_MAP,
    CACHE_DIR,
    TOOLCHAIN_DIR,
    PYPROJECT_FILE,
    CROSS_BUILD_DIR,
    CPYTHON_TAG_MAP,
    LIMITED_API_TAG_MAP,
    PYTHON_DEFAULT_VERSION,
    PYTHON_LIMITED_API_MIN_VERSION,
    PYTHON_PLATFORM_MIN_VERSIONS
)
from ..python import check_inplace_python, get_inplace_arch, get_inplace_version
from ..utils import detect_platform, load_project


#: The architectures that each platform supports.
_ARCHITECTURES = {
    Platform.Windows: WINDOWS_ARCHITECTURES,
    Platform.Linux: LINUX_ARCHITECTURES,
    Platform.Android: ANDROID_ARCHITECTURES,
    **APPLE_ARCHITECTURES
}


def add_platform_subparser(platform: argparse._SubParsersAction, name: str) -> argparse.ArgumentParser:
    """
    Adds a subparser for a specific platform to the given subparsers action.

    :param platform:
        The subparsers action to which the new subparser will be added.
    :param name:
        The name of the platform for which the subparser is being added.

    :return:
        The newly created subparser for the specified platform.
    """

    return platform.add_parser(name, help=f"Build Python C extensions for {name}", 
                               description=f"Build, test and package Python C extensions for {name}.")

def add_arch_argument(parser: argparse.ArgumentParser, help: str) -> None:
    """
    Adds an architecture argument to the given argument parser.

    :param parser:
        The argument parser to which the architecture argument will be added.
    :param help:
        The help text for the architecture argument.
    """

    parser.add_argument(
        "-a", "--arch", nargs="+", type=Arch, default=None, metavar="ARCH", help=help
    )


def add_build_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds build options to the given argument parser.

    :param parser:
        The argument parser to which the build options will be added.
    """

    parser.add_argument(
        "-m", "--module", nargs="+", type=str, default=None, metavar="MODULE", help="Extension modules to build. All of them by default."
    )

    add_arch_argument(parser, "Architectures for which to build extensions.")

    parser.add_argument(
        "--cpython-version", type=str, choices=CPYTHON_TAG_MAP, default=None, metavar="VERSION", help=f"CPython version to build for. {PYTHON_DEFAULT_VERSION} by default, or the first one that the platform supports."
    )
    parser.add_argument(
        "--python-inplace", action="store_true", help="Build with the Python that runs this tool, instead of downloading and building CPython. Only for the platform and architecture of that Python."
    )
    parser.add_argument(
        "--cpython-source", type=CPythonDownloadMethod, default=CPythonDownloadMethod.Git, metavar="METHOD", help="Method to download the CPython source code."
    )
    parser.add_argument(
        "--cpython-dest", type=UserPath, default=CACHE_DIR, metavar="PATH", help="Destination path for the downloaded CPython source code."
    )
    parser.add_argument(
        "--optimize", type=str, choices=OPTIMIZATION_MAP, default=OPTIMIZE_LEVEL, metavar="LEVEL", help="Optimization level to use for compilation."
    )
    parser.add_argument(
        "-j", "--jobs", type=PositiveInt, default=None, metavar="N", help="Number of parallel jobs to use for building."
    )
    parser.add_argument(
        "-g", "--debug", action="store_true", help="Enable debug information."
    )
    parser.add_argument(
        "--perf", action="store_true", help="Enable performance profiling."
    )
    parser.add_argument(
        "-D", "--define", action="append", default=[], metavar="MACRO", help="Define a macro for the build process."
    )
    parser.add_argument(
        "-U", "--undefine", action="append", default=[], metavar="MACRO", help="Undefine a macro for the build process."
    )
    parser.add_argument(
        "-I", "--include-dirs", action="append", default=[], metavar="PATH", help="Directories to be searched for header files."
    )
    parser.add_argument(
        "-E", "--exclude", action="append", default=[], metavar="PATH", help="Pattern of source files or directories to exclude."
    )
    parser.add_argument(
        "--py-limited-api", nargs="?", choices=LIMITED_API_TAG_MAP, const=PYTHON_LIMITED_API_MIN_VERSION, default=None, metavar="VERSION", help=f"Build with the limited API, to support this Python version and later. Without a version, {PYTHON_LIMITED_API_MIN_VERSION} is used."
    )


def add_clean_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds clean options to the given argument parser.

    :param parser:
        The argument parser to which the clean options will be added.
    """

    add_arch_argument(parser, "Architectures for which to clean build artifacts.")


def add_package_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds package options to the given argument parser.

    :param parser:
        The argument parser to which the package options will be added.
    """

    add_arch_argument(parser, "Architectures for which to package the built extensions.")

    parser.add_argument(
        "--package-dest", type=UserPath, default=None, metavar="PATH", help="Destination path for the created package."
    )
    parser.add_argument(
        "--manylinux", type=Manylinux, default=None, metavar="MANYLINUX", help="Linux standard that the package must comply with. By default, the oldest one it supports is used."
    )
    parser.add_argument(
        "--format", type=PackageFormat, default=PackageFormat.Wheel, metavar="FORMAT", help="Format for packaging the built extensions (e.g., wheel, tar.gz, zip)."
    )


def add_test_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds test options to the given argument parser.

    :param parser:
        The argument parser to which the test options will be added.
    """

    add_arch_argument(parser, "Architectures for which to run tests.")


def add_platform_options(parser: argparse.ArgumentParser, name: str) -> argparse._SubParsersAction:
    """
    Adds platform-specific options to the given argument parser.

    :param parser:
        The argument parser to which the platform-specific options will be added.
    :param name:
        The name of the platform for which the options are being added.

    :return:
        The subparsers action of the commands, to add those of one platform.
    """

    command = parser.add_subparsers(title=f"{name} Options", description=f"Select the command to execute for building Python C extensions on {name}.",
                                    dest="command", metavar="COMMAND", required=True)

    for cmd, msg, add_options in [(ArgCommand.Build, f"Build Python C extensions for {name}", add_build_options),
                                  (ArgCommand.Clean, f"Clean build artifacts for {name}", add_clean_options),
                                  (ArgCommand.Package, f"Create a distribution package for {name}", add_package_options),
                                  (ArgCommand.Test, f"Run tests for the built Python C extensions on {name}", add_test_options)]:
        subparser = command.add_parser(cmd.value, help=msg)
        add_options(subparser)

    return command


def add_windows_options(parser: argparse._SubParsersAction, name: str) -> None:
    """
    Adds Windows-specific options to the given subparser.

    :param parser:
        The subparser to which the Windows-specific options will be added.
    """

    windows = add_platform_subparser(parser, name)

    windows.add_argument(
        "--vswhere", type=UserPath, default=None, metavar="PATH", help="Path to the vswhere executable."
    )

    add_platform_options(windows, name)


def add_linux_options(parser: argparse._SubParsersAction, name: str) -> None:
    """
    Adds Linux-specific options to the given subparser.

    :param parser:
        The subparser to which the Linux-specific options will be added.
    """

    linux = add_platform_subparser(parser, name)

    linux.add_argument(
        "--sysroot", type=UserPath, default=None, metavar="PATH", help="Path to the sysroot directory."
    )

    command = add_platform_options(linux, name)
    command.add_parser(ArgCommand.AptRestore.value, help="Restore the apt settings after a build for another architecture was interrupted")


def add_macos_options(parser: argparse._SubParsersAction, name: str) -> None:
    """
    Adds macOS-specific options to the given subparser.

    :param parser:
        The subparser to which the macOS-specific options will be added.
    """

    macos = add_platform_subparser(parser, name)

    macos.add_argument(
        "--sdk", type=UserPath, default=None, metavar="SDK", help="Path to the macOS SDK."
    )
    macos.add_argument(
        "--deployment-target", type=str, default=None, metavar="VERSION", help="Minimum macOS version to target for building Python C extensions."
    )

    add_platform_options(macos, name)


def add_android_options(parser: argparse._SubParsersAction, name: str) -> None:
    """
    Adds Android-specific options to the given subparser.

    :param parser:
        The subparser to which the Android-specific options will be added.
    """

    android = add_platform_subparser(parser, name)

    android.add_argument(
        "--android-ndk", type=UserPath, default=None, metavar="PATH", help="Path to the Android NDK. It is downloaded if omitted."
    )
    android.add_argument(
        "--android-api", type=PositiveInt, default=ANDROID_API, metavar="API", help="Android API level to target."
    )

    add_platform_options(android, name)


def add_ios_options(parser: argparse._SubParsersAction, name: str) -> None:
    """
    Adds iOS-specific options to the given subparser.

    :param parser:
        The subparser to which the iOS-specific options will be added.
    """

    ios = add_platform_subparser(parser, name)

    ios.add_argument(
        "--sdk", type=UserPath, default=None, metavar="SDK", help="Path to the iOS SDK."
    )
    ios.add_argument(
        "--deployment-target", type=str, default=None, metavar="VERSION", help="Minimum iOS version to target for building Python C extensions."
    )
    ios.add_argument(
        "--simulator", action="store_true", help="Build for the iOS simulator instead of a physical device."
    )

    add_platform_options(ios, name)


platform_options = {
    "Windows": add_windows_options,
    "Linux": add_linux_options,
    "macOS": add_macos_options,
    "Android": add_android_options,
    "iOS": add_ios_options,
}


def create_parser() -> argparse.ArgumentParser:
    """
    Creates an argument parser for the command line.

    :return:
        A :class:`argparse.ArgumentParser` instance configured with the necessary arguments and 
        subparsers for building, testing, and packaging Python C extensions.
    """

    parser = argparse.ArgumentParser(
        prog="tensor",
        description=(
            "tensor - build tool for Python C extensions.\n\n"
            "Build, test and package Python C extensions for multiple platforms \n"
            "and architectures."
        ), 
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        "-C", "--config-path", type=UserPath, default=PYPROJECT_FILE, metavar="PATH", help="Path to the pyproject.toml file of the project."
    )
    parser.add_argument(
        "--cross-build-dir", type=UserPath, default=CROSS_BUILD_DIR, metavar="PATH", help="Path to the cross-build directory."
    )
    parser.add_argument(
        "--cache-dir", type=UserPath, default=CACHE_DIR, metavar="PATH", help="Path to the cache directory."
    )
    parser.add_argument(
        "--toolchain-dir", type=UserPath, default=TOOLCHAIN_DIR, metavar="PATH", help="Path to the toolchain directory."
    )
    parser.add_argument(
        "--clean", action="store_true", help="Clean build artifacts before building. Only for the build command."
    )
    parser.add_argument(
        "-v", "--verbose", type=PositiveInt, default=0, help="Verbosity level for logging output. Higher values produce more detailed output."
    )

    platform = parser.add_subparsers(title="Platforms", description="Select the target platform for building Python C extensions.",
                                     dest="platform", metavar="PLATFORM", required=True)

    for name, add_options in platform_options.items():
        add_options(platform, name)

    return parser


def parse_args(argv: list[str] | None = None) -> BaseOption:
    """
    Parses the command-line arguments for the command line.

    :param argv:
        A list of command-line arguments to parse. If None, the arguments from sys.argv will be used.

    :return:
        A :class:`BaseOption` instance containing the parsed arguments.
    """

    parser = create_parser()
    args = parser.parse_args(argv)
    options = vars(args)

    _get = options.get
    _pop = options.pop
    _update = options.update

    config_path = _pop("config_path")

    platform = _get("platform")
    command = _get("command")

    #: The other commands need the artifacts, or have none to remove.
    if args.clean and command != ArgCommand.Build:
        parser.error("--clean can only be used with the 'build' command")
    if command == ArgCommand.AptRestore and detect_platform() != Platform.Linux:
        parser.error(f"{command} can only be used on Linux")

    requested = _pop("arch", None)
    arch = EnumList.normalize(requested or Arch.All, Arch.All)

    _update({ "platform": Platform(platform) })
    _update({ "command": ArgCommand(command) })
    _update({ "arch": arch })

    if platform == Platform.Windows:
        platform_options = WindowsOption(_pop("vswhere"))
    elif platform == Platform.Linux:
        platform_options = LinuxOption(_pop("sysroot"))
    elif platform == Platform.macOS:
        platform_options = MacOSOption(_pop("sdk"),
                                       _pop("deployment_target"))
    elif platform == Platform.Android:
        #: Without a path, the NDK is downloaded to the toolchain directory.
        platform_options = AndroidOption(_pop("android_ndk") or Path(args.toolchain_dir, ANDROID_NDK.name),
                                         _pop("android_api"))
    elif platform == Platform.iOS:
        platform_options = IOSOption(_pop("sdk"),
                                     _pop("deployment_target"),
                                     _pop("simulator"))

    supported = _ARCHITECTURES[platform][Arch.All]
    hint = ""
    if platform == Platform.iOS:
        if platform_options.simulator:
            supported = (Arch.x86_64, Arch.arm64)
        else:
            hint = " without --simulator"

    def _check_archs(label: str, arch: Arch | tuple[Arch, ...]) -> None:
        for name in () if arch == Arch.All else arch:
            if name not in supported:
                parser.error(f"{label}: '{name.value}' is not supported for {platform}{hint} "
                             f"(choose from {', '.join(a.value for a in supported)})")

    _check_archs("argument -a/--arch", arch)

    if command == ArgCommand.Build:
        cls = BuildOption

        python_inplace = _pop("python_inplace")
        if python_inplace:
            if platform != detect_platform():
                parser.error(f"--python-inplace cannot build for {platform} on {detect_platform()}")
            try:
                check_inplace_python()
            except ValueError as e:
                parser.error(f"--python-inplace: {e}")

            version, python_arch = get_inplace_version(), get_inplace_arch()
            if args.cpython_version not in (None, version):
                parser.error(f"--python-inplace uses Python {version}, not {args.cpython_version}")
            if requested is not None and arch != (python_arch, ):
                parser.error(f"--python-inplace can only build for {python_arch.value}")

            args.cpython_version = version
            #: Also instead of the architectures in `pyproject.toml`.
            requested = (python_arch, )
            _update({ "arch": requested })

        #: The versions are in ascending order.
        versions = list(CPYTHON_TAG_MAP)
        min_version = PYTHON_PLATFORM_MIN_VERSIONS.get(platform, versions[0])
        if args.cpython_version is None:
            args.cpython_version = max(PYTHON_DEFAULT_VERSION, min_version, key=versions.index)
        elif versions.index(args.cpython_version) < versions.index(min_version):
            parser.error(f"building for {platform} needs --cpython-version {min_version} or later")

        py_limited_api = _pop("py_limited_api")
        if py_limited_api:
            #: The header files do not have the API of later versions.
            versions = list(LIMITED_API_TAG_MAP)
            if versions.index(py_limited_api) > versions.index(args.cpython_version):
                parser.error(f"--py-limited-api {py_limited_api} needs --cpython-version {py_limited_api} or later")

        _update({ "py_options": PythonOption(py_limited_api, python_inplace) })

    elif command == ArgCommand.Clean:
        cls = CleanOption
    elif command == ArgCommand.Package:
        cls = PackageOption
    elif command == ArgCommand.Test:
        cls = TestOption
    elif command == ArgCommand.AptRestore:
        #: It changes the machine, so it needs no project or platform options.
        return BaseOption(**options)

    #: The other commands do not need a project.
    if command in (ArgCommand.Build, ArgCommand.Package, ArgCommand.Test):
        try:
            project = load_project(config_path, Platform(platform), options.pop("exclude", ()))
            _update({ "project": project })
            if command == ArgCommand.Build:
                _update({ "module": project.select(_pop("module")) })
            #: The `test` command uses the architecture of this machine.
            if requested is None and project.archs and command != ArgCommand.Test:
                arch = EnumList.normalize(project.archs, Arch.All)
                _check_archs(f"'arch' in [tool.tensor.{platform.lower()}]", arch)
                _update({ "arch": arch })
        except (ValueError, OSError) as e:
            parser.error(str(e))

    _update({ "platform_options": platform_options })

    return cls(**options)