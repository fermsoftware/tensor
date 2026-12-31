

from __future__ import annotations

from dataclasses import dataclass

from .arch import Arch
from .command import ArgCommand
from .downloader import CPythonDownloadMethod
from .format import PackageFormat
from .manylinux import Manylinux
from .platform import Platform
from .project import ProjectConfig
from .types import PositiveInt, UserPath


@dataclass(slots=True)
class WindowsOption:
    """
    A :class:`WindowsOption` object represents the configuration for building
    extensions on Windows, including the path to the ``vswhere`` executable.
    """

    #: Path to the ``vswhere`` executable.
    vswhere: UserPath | None


@dataclass(slots=True)
class LinuxOption:
    """
    A :class:`LinuxOption` object represents the configuration for building
    extensions on Linux, including the path to the Linux sysroot and the
    manylinux standard to target.
    """

    #: Path to the Linux sysroot.
    sysroot: UserPath | None


@dataclass(slots=True)
class MacOSOption:
    """
    A :class:`MacOSOption` object represents the configuration for building
    extensions on macOS, including the path to the SDK and the minimum
    deployment target.
    """

    #: Path to the macOS SDK.
    sdk: UserPath | None

    #: Minimum macOS deployment target.
    deployment_target: str | None


@dataclass(slots=True)
class AndroidOption:
    """
    A :class:`AndroidOption` object represents the configuration for building
    extensions on Android, including the path to the Android NDK and the
    Android API level to target.
    """

    #: Path to the Android NDK.
    android_ndk: UserPath

    #: Android API level to target.
    android_api: PositiveInt


@dataclass(slots=True)
class IOSOption:
    """
    A :class:`IOSOption` object represents the configuration for building
    extensions on iOS, including the path to the SDK and the minimum
    deployment target.
    """

    #: Path to the iOS SDK.
    sdk: UserPath | None

    #: Minimum iOS deployment target.
    deployment_target: str | None

    #: Whether to build for the iOS simulator.
    simulator: bool


@dataclass(slots=True)
class PythonOption:
    """
    A :class:`PythonOption` object represents the configuration for building
    extensions for Python, such as whether to use the stable ABI.
    """

    #: The oldest Python version to support with the stable ABI, or `None` to
    #: support only the version that the extensions are built with.
    py_limited_api: str | None

    #: Whether to build with the Python that runs this tool, instead of
    #: downloading and building CPython.
    python_inplace: bool


@dataclass(slots=True)
class BaseOption:
    """
    A :class:`BaseOption` object represents the base configuration for building
    extensions, including the paths to various directories, the build options,
    and the target platform and architecture.
    """

    #: The directory for cross-compilation builds.
    cross_build_dir: UserPath

    #: The directory for caching build artifacts.
    cache_dir: UserPath

    #: The directory for the toolchain.
    toolchain_dir: UserPath

    #: Whether to clean build artifacts before building.
    clean: bool

    #: The verbosity level for the build process.
    verbose: PositiveInt

    #: The platform for which to build.
    platform: Platform

    #: The architecture(s) for which to build.
    arch: list[Arch] | Arch

    #: The command to execute.
    command: ArgCommand


@dataclass(slots=True)
class BuildOption(BaseOption):
    """
    A :class:`BuildOption` object represents the configuration for building
    extensions, including the modules to build and the build options.
    """

    #: The project to build, test or package.
    project: ProjectConfig

    #: The full names of the extension modules to build.
    module: list[str]

    #: The CPython version to build for.
    cpython_version: str

    #: The method for downloading CPython source.
    cpython_source: CPythonDownloadMethod

    #: The destination path for the downloaded CPython source code.
    cpython_dest: UserPath

    #: The optimization level for the build.
    optimize: str | None

    #: The number of parallel jobs to use for building.
    jobs: PositiveInt | None

    #: Whether to build in debug mode.
    debug: bool

    #: Whether to build for performance profiling.
    perf: bool

    #: A list of include directories.
    include_dirs: list[str]

    #: A list of preprocessor definitions.
    define: list[str]

    #: A list of preprocessor undefinitions.
    undefine: list[str]

    #: Configuration for Python-specific build options.
    py_options: PythonOption

    #: The platform-specific options.
    platform_options: WindowsOption | LinuxOption | MacOSOption | AndroidOption | IOSOption


@dataclass(slots=True)
class CleanOption(BaseOption):
    """
    A :class:`CleanOption` object represents the configuration for cleaning
    build artifacts, including the architectures for which to clean.
    """

    #: The platform-specific options.
    platform_options: WindowsOption | LinuxOption | MacOSOption | AndroidOption | IOSOption


@dataclass(slots=True)
class PackageOption(BaseOption):
    """
    A :class:`PackageOption` object represents the configuration for packaging
    built extensions, including the architectures for which to package and the
    output package format.
    """

    #: The project to build, test or package.
    project: ProjectConfig

    #: The destination path for the created package.
    package_dest: UserPath

    #: Linux standard that the package must comply with, or `None` to use the
    #: oldest one it supports.
    manylinux: Manylinux | None

    #: Output package format.
    format: PackageFormat

    #: The platform-specific options.
    platform_options: WindowsOption | LinuxOption | MacOSOption | AndroidOption | IOSOption


@dataclass(slots=True)
class TestOption(BaseOption):
    """
    A :class:`TestOption` object represents the configuration for testing
    built extensions, including the architectures for which to run tests and
    the test command to execute.
    """

    #: The project to build, test or package.
    project: ProjectConfig

    #: The platform-specific options.
    platform_options: WindowsOption | LinuxOption | MacOSOption | AndroidOption | IOSOption
