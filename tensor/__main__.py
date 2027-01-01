
import sys

from dataclasses import asdict

from .cli import parse_args
from .android import build_android, clean_android, pack_android
from .apple import build_apple, clean_apple, pack_apple, test_apple
from .linux import build_linux, clean_linux, pack_linux, restore_apt, test_linux
from .windows import build_windows, clean_windows, pack_windows, test_windows
from .models import (
    ArgCommand,
    BuildOption,
    CleanOption,
    PackageOption,
    TestOption,
    Platform
)
from .configs import CPYTHON_DIR
from .platforms import get_platform
from .python import (
    build_native_python,
    check_cpython_version,
    download_cpython,
    get_python_interpreter,
    is_python_built
)
from .utils import logger, remove_dir


def log_action(action: str, platform: str) -> None:
    """
    Log the action being performed for the specified platform.

    :param action:
        The action being performed (e.g., "Building", "Cleaning", etc.)
    :param platform:
        The platform for which the action is being performed (e.g., "Windows", "Linux", etc.)
    """

    logger.write(f"{action} Python C extensions for {platform}")


def build(options: BuildOption) -> None:
    """
    Build the Python C extension for the specified platform.

    :param options:
        An instance of :class:`BuildOption` containing the command-line options 
        for the build operation.
    """

    platform = options.platform
    python_inplace = options.py_options.python_inplace

    #: Before anything is removed or built.
    if not python_inplace:
        check_cpython_version(options.cpython_version)

    #: This must come first, because on Windows it also removes the interpreter.
    #: The clean script there is a part of CPython, which may not exist yet.
    if options.clean and python_inplace:
        #: Keep the CPython build, because this build does not use it.
        for arch in options.arch:
            p = get_platform(platform, arch, **asdict(options.platform_options))
            remove_dir(p.extension_dir(ensure_dir=False))
    elif options.clean and (platform != Platform.Windows or CPYTHON_DIR.exists()):
        clean(options)

    log_action("Building", platform.value)

    with logger.phase("Prepare Python interpreter"):
        if python_inplace:
            logger.success(f"Using the installed Python at:\n    {sys.executable}")
        elif not is_python_built():
            logger.warning("Python interpreter is not available.")

            with logger.section("Download CPython source code"):
                download_cpython(options.cpython_source, options.cpython_version, options.cpython_dest)
                check_cpython_version(options.cpython_version)

            with logger.section("Build Python Interpreter"):
                build_native_python()
        else:
            logger.success("Python interpreter is available at:")
            logger.info(f"    {get_python_interpreter()}")

    builders = {
        Platform.Windows: build_windows,
        Platform.Linux: build_linux,
        Platform.macOS: build_apple,
        Platform.Android: build_android,
        Platform.iOS: build_apple
    }

    try:
        builder = builders[platform]
    except KeyError:
        raise ValueError(
            "The '%s' platform is not supported for building." % (platform.value, )
        )

    builder(options)


def clean(options: CleanOption) -> None:
    """
    Clean the build artifacts for the specified platform.

    :param options:
        An instance of :class:`CleanOption` containing the command-line options 
        for the clean operation.
    """

    platform = options.platform

    log_action("Cleaning", platform.value)

    cleaners = {
        Platform.Windows: clean_windows,
        Platform.Linux: clean_linux,
        Platform.macOS: clean_apple,
        Platform.Android: clean_android,
        Platform.iOS: clean_apple
    }

    try:
        cleaner = cleaners[platform]
    except KeyError:
        raise ValueError(
            "The '%s' platform is not supported for cleaning." % (platform.value, )
        )

    cleaner(options)


def package(options: PackageOption) -> None:
    """
    Package the build artifacts for the specified platform.

    :param options:
        An instance of :class:`PackageOption` containing the command-line options 
        for the package operation.
    """

    platform = options.platform

    log_action("Packaging", platform.value)

    packers = {
        Platform.Windows: pack_windows,
        Platform.Linux: pack_linux,
        Platform.macOS: pack_apple,
        Platform.Android: pack_android,
        Platform.iOS: pack_apple
    }

    try:
        packer = packers[platform]
    except KeyError:
        raise ValueError(
            "The '%s' platform is not supported for packaging." % (platform.value, )
        )

    packer(options)


def test(options: TestOption) -> None:
    """
    Test the build artifacts for the specified platform.

    :param options:
        An instance of :class:`TestOption` containing the command-line options 
        for the test operation.
    """

    platform = options.platform

    log_action("Testing", platform.value)

    testers = {
        Platform.Windows: test_windows,
        Platform.Linux: test_linux,
        Platform.macOS: test_apple,
        # Platform.Android: test_android,
        # Platform.iOS: test_apple
    }

    try:
        tester = testers[platform]
    except KeyError:
        raise ValueError(
            "The '%s' platform is not supported for testing." % (platform.value, )
        )

    tester(options)


def main() -> None:
    """
    Entry point for the command-line interface of the Python C extension build system.
    """

    context = parse_args()

    #: Set the logger verbosity level based on the command-line arguments.
    logger.set_verbosity(context.verbose)

    #: Dispatch the command to the appropriate function based on 
    #: the parsed command-line arguments.
    dispatch = {
        ArgCommand.Build: build,
        ArgCommand.Clean: clean,
        ArgCommand.Package: package,
        ArgCommand.Test: test,
        ArgCommand.AptRestore: lambda options: restore_apt()
    }

    try:
        action = dispatch[context.command.value]
    except KeyError:
        raise ValueError(
            "The '%s' command is not recognized." % (context.command.value, )
        )

    action(context)

if __name__ == "__main__":
    main()