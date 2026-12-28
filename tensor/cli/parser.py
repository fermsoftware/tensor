
import argparse

from ..models import (
    BaseOption,
    BuildOption,
    CleanOption,
    ConfigureOption,
    PackageOption,
    TestOption,
    CIOption,
    ArgCommand,
    CPythonDownloadMethod,
    PackageFormat,
    EnumList,
    WindowsOption,
    LinuxOption,
    MacOSOption,
    AndroidOption,
    IOSOption,
    EnvOption,
    PythonOption,
    Arch,
    Manylinux,
    Platform,
    PositiveInt,
    UserPath
)
from ..configs import (
    ANDROID_API,
    ANDROID_SDK,
    ANDROID_NDK,
    OPTIMIZE_LEVEL,
    OPTIMIZATION_MAP,
    CACHE_DIR,
    TOOLCHAIN_DIR,
    PYPROJECT_FILE,
    CROSS_BUILD_DIR,
    PYTHON_MIN_VERSION,
    PYTHON_MAX_VERSION
)
from ..utils import load_project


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
        "-a", "--arch", nargs="+", type=Arch, default=Arch.All, metavar="ARCH", help=help
    )


def add_ci_argument(parser: argparse.ArgumentParser, help: str = "") -> None:
    """
    Adds a CI mode argument to the given argument parser.

    :param parser:
        The argument parser to which the CI mode argument will be added.
    :param help:
        The help text for the CI mode argument.
    """

    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--fast-ci", action="store_const", dest="ci_mode", const="fast", help="Run fast continuous integration tasks."
    )
    group.add_argument(
        "--slow-ci", action="store_const", dest="ci_mode", const="slow", help="Run slow continuous integration tasks."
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
        "--py-min-version", type=str, default=PYTHON_MIN_VERSION, metavar="VERSION", help="Minimum Python version to target for building extensions."
    )
    parser.add_argument(
        "--py-max-version", type=str, default=PYTHON_MAX_VERSION, metavar="VERSION", help="Maximum Python version to target for building extensions."
    )
    parser.add_argument(
        "--py-limited-api", action="store_true", help="Build Python C extensions with limited API support."
    )


def add_clean_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds clean options to the given argument parser.

    :param parser:
        The argument parser to which the clean options will be added.
    """

    add_arch_argument(parser, "Architectures for which to clean build artifacts.")


def add_configure_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds configure options to the given argument parser.

    :param parser:
        The argument parser to which the configure options will be added.
    """

    add_arch_argument(parser, "Architectures for which to configure the build environment.")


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
        "--manylinux", type=Manylinux, default=Manylinux.Manylinux_2_28, metavar="MANYLINUX", help="Linux standard to target for building Python C extensions."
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


def add_ci_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds CI options to the given argument parser.

    :param parser:
        The argument parser to which the CI options will be added.
    """

    add_arch_argument(parser, "Architectures for which to run CI tasks.")
    add_ci_argument(parser)


def add_env_options(parser: argparse.ArgumentParser) -> None:
    """
    Adds environment options to the given argument parser.

    :param parser:
        The argument parser to which the environment options will be added.
    """

    add_arch_argument(parser, "Architectures for which to set up the environment.")


def add_platform_options(parser: argparse.ArgumentParser, name: str) -> None:
    """
    Adds platform-specific options to the given argument parser.

    :param parser:
        The argument parser to which the platform-specific options will be added.
    :param name:
        The name of the platform for which the options are being added.
    """

    command = parser.add_subparsers(title=f"{name} Options", description=f"Select the command to execute for building Python C extensions on {name}.",
                                    dest="command", metavar="COMMAND", required=True)

    for cmd, msg, add_options in [(ArgCommand.Build, f"Build Python C extensions for {name}", add_build_options),
                                  (ArgCommand.Clean, f"Clean build artifacts for {name}", add_clean_options),
                                  (ArgCommand.Configure, f"Configure the build environment for {name}", add_configure_options),
                                  (ArgCommand.Package, f"Create a distribution package for {name}", add_package_options),
                                  (ArgCommand.Test, f"Run tests for the built Python C extensions on {name}", add_test_options),
                                  (ArgCommand.CI, f"Run continuous integration tasks for the built Python C extensions on {name}", add_ci_options),
                                  (ArgCommand.Env, f"Set up the environment for building Python C extensions on {name}", add_env_options)]:
        subparser = command.add_parser(cmd.value, help=msg)
        add_options(subparser)


def add_windows_options(parser: argparse._SubParsersAction, name: str) -> None:
    """
    Adds Windows-specific options to the given subparser.

    :param parser:
        The subparser to which the Windows-specific options will be added.
    """

    windows = add_platform_subparser(parser, name)

    windows.add_argument(
        "--windows-sdk", type=UserPath, default=None, metavar="PATH", help="Path to the Windows SDK."
    )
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

    add_platform_options(linux, name)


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
        "--sdkroot", type=UserPath, default=None, metavar="PATH", help="Path to the SDK root directory."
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
        "--android-home", type=UserPath, default=TOOLCHAIN_DIR, metavar="PATH", help="Path to the Android home directory."
    )
    android.add_argument(
        "--android-sdk", type=UserPath, default=ANDROID_SDK, metavar="PATH", help="Path to the Android SDK."
    )
    android.add_argument(
        "--android-ndk", type=UserPath, default=ANDROID_NDK, metavar="PATH", help="Path to the Android NDK."
    )
    android.add_argument(
        "--android-api", type=PositiveInt, default=ANDROID_API, metavar="API", help="Android API level to target."
    )
    android.add_argument(
        "--emulator", action="store_true", help="Build for the Android emulator instead of a physical device."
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
        "--sdk", type=str, default=None, metavar="SDK", help="Path to the iOS SDK."
    )
    ios.add_argument(
        "--sdkroot", type=UserPath, default=None, metavar="PATH", help="Path to the SDK root directory."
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
        "--clean", action="store_true", help="Clean build artifacts before running tasks."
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

    arch = EnumList.normalize(_pop("arch"), Arch.All)

    _update({ "platform": Platform(platform) })
    _update({ "command": ArgCommand(command) })
    _update({ "arch": arch })

    if platform == Platform.Windows:
        platform_options = WindowsOption(_pop("windows_sdk"),
                                         _pop("vswhere"))
    elif platform == Platform.Linux:
        platform_options = LinuxOption(_pop("sysroot"))
    elif platform == Platform.macOS:
        platform_options = MacOSOption(_pop("sdk"),
                                       _pop("sdkroot"),
                                       _pop("deployment_target"))
    elif platform == Platform.Android:
        platform_options = AndroidOption(_pop("android_ndk"),
                                         _pop("android_sdk"),
                                         _pop("android_home"),
                                         _pop("android_api"),
                                         _pop("emulator"))
    elif platform == Platform.iOS:
        platform_options = IOSOption(_pop("sdk"),
                                     _pop("sdkroot"),
                                     _pop("deployment_target"),
                                     _pop("simulator"))

    if command == ArgCommand.Build:
        cls = BuildOption

        _update({ "py_options": PythonOption(_pop("py_min_version"),
                                             _pop("py_max_version"),
                                             _pop("py_limited_api")) })

    elif command == ArgCommand.Clean:
        cls = CleanOption
    elif command == ArgCommand.Configure:
        cls = ConfigureOption
    elif command == ArgCommand.Package:
        cls = PackageOption
    elif command == ArgCommand.Test:
        cls = TestOption
    elif command == ArgCommand.CI:
        cls = CIOption
    elif command == ArgCommand.Env:
        cls = EnvOption

    #: The other commands do not need a project.
    if command in (ArgCommand.Build, ArgCommand.Package, ArgCommand.Test):
        try:
            project = load_project(config_path, Platform(platform), options.pop("exclude", ()))
            _update({ "project": project })
            if command == ArgCommand.Build:
                _update({ "module": project.select(_pop("module")) })
        except (ValueError, OSError) as e:
            parser.error(str(e))

    _update({ "platform_options": platform_options })

    return cls(**options)