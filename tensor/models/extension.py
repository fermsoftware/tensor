
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Extension:
    """
    Just like a :class:`setuptools.Extension`, but with a few additional 
    fields and some fields removed. This class is used to represent a 
    Python extension module that can be built using a C/C++ compiler.
    """

    #: The name of the extension.
    name: str

    #:
    sources: list[str]

    #:
    include_dirs: list[str] = field(default_factory=list)

    #:
    library_dirs: list[str] = field(default_factory=list)

    #:
    libraries: list[str] = field(default_factory=list)

    #: Define macros for the extension module.
    define_macros: list[tuple[str, str | None]] = field(default_factory=list)

    #: Undefine macros for the extension module.
    undef_macros: list[str] = field(default_factory=list)

    #: Exported symbols for the extension module.
    export_symbols: tuple[str, ...] = field(default_factory=tuple)

    #: Whether to use the limited API for the extension module.
    py_limited_api: bool = False