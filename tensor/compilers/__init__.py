
from typing import Iterable
from ..models import Platform, Arch

from .base import CompilerBase, is_cxx_source
from .clang import ClangCompiler
from .gcc import GCCCompiler
from .msvc import MSVCCompiler
from .ndk import NDKClangCompiler


#: A mapping of supported platforms to their corresponding platform classes.
SUPPORTED_PLATFORMS = {
    Platform.Android: NDKClangCompiler,
    Platform.iOS: ClangCompiler,
    Platform.Linux: GCCCompiler,
    Platform.macOS: ClangCompiler,
    Platform.Windows: MSVCCompiler,
}


def get_compiler(platform: Platform, arch: Arch, *args, **kwargs) -> CompilerBase:
    """
    Returns the compiler class corresponding to the given platform.
    
    :param platform:
        The platform for which to retrieve the corresponding
        compiler class.
    :param arch:
        The architecture for which to retrieve the corresponding
        compiler class.
    :param android_api:
        The Android API level (if applicable).
    :param version:
        The version of the platform (if applicable).
    :param simulator:
        Whether the platform is a simulator (if applicable).

    :return:
        An instance of :class:`CompilerBase` corresponding to 
        the given platform.
        
    :raises ValueError:
        If the specified platform is not supported or if the version is
        required but not provided for platforms that require it.
    """

    compiler = SUPPORTED_PLATFORMS.get(platform)
    if compiler is None:
        raise ValueError(
            "The compiler for the '%s' platform is not supported." % (platform.value, )
        )
    return compiler(arch, *args, **kwargs)


def parse_defines(defines: Iterable[str]) -> list[tuple[str, str | None]]:
    """
    Parse a list of defines into a list of tuples containing the define name and value.

    :param defines:
        An iterable of strings representing the defines to parse.

    :return:
        A list of tuples containing the define name and value. If a define does not 
        have a value, the value will be None.
    """

    result = []

    for define in defines:
        if "=" in define:
            key, value = define.split("=", 1)
        else:
            key, value = define, None
        result.append((key, value))
    return result


def parse_undefines(undefines: Iterable[str]) -> list[str]:
    """
    Parse a list of undefines into a list of strings.

    :param undefines:
        An iterable of strings representing the undefines to parse.

    :return:
        A list of strings containing the undefine names.
    """

    return undefines