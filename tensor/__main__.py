
from .cli import parse_args
from .android import build_android, clean_android, pack_android
from .apple import build_apple, clean_apple, pack_apple, test_apple
from .linux import build_linux, clean_linux, pack_linux, test_linux
from .windows import build_windows, clean_windows, pack_windows, test_windows
from .models import (
    ArgCommand,
    BuildOption,
    CleanOption,
    ConfigureOption,
    PackageOption,
    TestOption,
    CIOption,
    Platform
)
from .python import (
    build_native_python,
    download_cpython,
    get_python_interpreter
)
from .utils import logger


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

    log_action("Building", platform.value)

    with logger.phase("Prepare Python interpreter"):
        interpreter = get_python_interpreter()
        if interpreter is None:
            logger.warning("Python interpreter is not available.")

            with logger.section("Download CPython source code"):
                download_cpython(options.cpython_source, options.cpython_dest)

            with logger.section("Build Python Interpreter"):
                build_native_python()
        else:
            logger.success("Python interpreter is available at:")
            logger.info(f"    {interpreter}")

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


def configure(options: ConfigureOption) -> None:
    """
    Configure the build environment for the specified platform.

    :param options:
        An instance of :class:`ConfigureOption` containing the command-line options 
        for the configure operation.
    """

    platform = options.platform

    log_action("Configuring", platform.value)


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

def ci(options: CIOption) -> None:
    """
    Continuous Integration (CI) operation for the specified platform.

    :param options:
        An instance of :class:`CIOption` containing the command-line options 
        for the CI operation.
    """

    platform = options.platform

    log_action("Running CI", platform.value)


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
        ArgCommand.Configure: configure,
        ArgCommand.Package: package,
        ArgCommand.Test: test,
        ArgCommand.CI: ci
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