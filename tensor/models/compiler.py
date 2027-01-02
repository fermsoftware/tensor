
import enum

from dataclasses import dataclass, field
from typing import Iterable

from .target import TargetOption


class Compiler(str, enum.Enum):
    """
    An enumeration of the supported compilers that can be 
    used to build extensions.
    """

    msvc = "msvc"
    gcc = "gcc"
    clang = "clang"
    apple_clang = "apple-clang"
    ndk_clang = "ndk_clang"


@dataclass(frozen=True, slots=True)
class CompileConfig:
    """
    A :class:`CompileConfig` object represents the configuration for compiling
    a C/C++ extension, including the compiler options, include directories,
    and preprocessor macros.
    """

    #: The target options for the compilation process.
    options: TargetOption

    #: The directories to include for header files.
    include_dirs: Iterable[str] = field(default_factory=list)

    #: The preprocessor macros to define.
    define_macros: list[tuple[str, str | None]] = field(default_factory=list)

    #: The preprocessor macros to undefine.
    undef_macros: list[str] = field(default_factory=list)

    #: The environment variables to use during the compilation process.
    env: dict[str, str] | None = field(default=None)


@dataclass(frozen=True, slots=True)
class LinkConfig:
    """
    A :class:`LinkConfig` object represents the configuration for linking
    a C/C++ extension, including the compiler options, library directories,
    libraries, and export symbols.
    """

    #: The target options for the linking process.
    options: TargetOption

    #: The directories to include for library files.
    library_dirs: list[str] = field(default_factory=list)

    #: The libraries to link against.
    libraries: list[str] = field(default_factory=list)

    #: The symbols to export from the shared library.
    export_symbols: tuple[str, ...] = field(default_factory=tuple)

    #: Whether any of the objects was compiled from C++.
    cxx: bool = False

    #: The environment variables to use during the linking process.
    env: dict[str, str] | None = field(default=None)