
from dataclasses import dataclass
from typing import Iterable

from .option import (
    WindowsOption,
    LinuxOption,
    MacOSOption,
    AndroidOption,
    IOSOption,
    PythonOption
)
from .project import ProjectConfig
from .types import PositiveInt, UserPath, classoption


@dataclass(init=False)
class TargetOption(classoption):
    """
    A :class:`TargetOption` object represents the configuration for building
    extensions for a specific target platform, including options for Python
    and platform-specific settings.
    """

    #: The directory for cross-compilation builds.
    cross_build_dir: UserPath

    #: The project to build.
    project: ProjectConfig

    #: The full names of the extension modules to build.
    module: list[str]

    #: The optimization level for the build.
    optimize: str | None

    #: The number of parallel jobs to use for building.
    jobs: PositiveInt | None

    #: Whether to build in debug mode.
    debug: bool

    #: Whether to build for performance profiling.
    perf: bool

    #: The CPython version to build for.
    cpython_version: str

    #: Configuration for Python-specific build options.
    py_options: PythonOption

    #: A list of include directories.
    include_dirs: Iterable[str]

    #: A list of preprocessor definitions.
    define: list[str]

    #: A list of preprocessor undefinitions.
    undefine: list[str]

    #: The platform-specific options.
    platform_options: WindowsOption | LinuxOption | MacOSOption | AndroidOption | IOSOption
