
import re
import sys

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable

from ..models import Arch, Compiler, CompileConfig, LinkConfig
from ..configs import CXX_SUFFIXES, OPTIMIZE_LEVEL, OPTIMIZATION_MAP


def is_cxx_source(source: Path | str) -> bool:
    """
    Whether the source file is written in C++.

    :param source:
        The path to the source file.

    :return:
        True for a C++ file, False for a C file.
    """

    return Path(source).suffix in CXX_SUFFIXES


class CompilerBase(ABC):
    name: Compiler
    """The name of compiler."""

    optimization_level: str = OPTIMIZE_LEVEL
    """The optimization level for the compiler."""

    optimization_map: dict[str, str] = OPTIMIZATION_MAP
    """A mapping of optimization levels to compiler-specific flags."""

    def __init__(self, arch: Arch, *args, **kwargs) -> None:
        self.arch = arch

    @property
    @abstractmethod
    def executable(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def cxx_executable(self) -> str:
        raise NotImplementedError

    @property
    def linker(self) -> str:
        return self.executable

    if sys.platform == "win32":
        @property
        def env(self) -> dict[str, str] | None:
            raise NotImplementedError

    @property
    def object_suffix(self) -> str:
        return ".o"

    @abstractmethod
    def compile_flags(self, config: CompileConfig) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def link_flags(self, config: LinkConfig) -> list[str]:
        raise NotImplementedError

    def cxx_flags(self, config: CompileConfig) -> list[str]:
        return [f"-std={config.options.project.cxx_std}"]

    def set_include_flag(self, include_dirs: Iterable[str]) -> list[str]:
        return [f"-I{d}" for d in include_dirs]

    def set_define_flag(self, defines: Iterable[tuple[str, str | None]]) -> list[str]:
        flags = []
        for key, value in defines:
            if value is not None:
                flags.append(f"-D{key}={value}")
            else:
                flags.append(f"-D{key}")
        return flags

    def set_undefine_flag(self, undefines: Iterable[str]) -> list[str]:
        return [f"-U{u}" for u in undefines]

    def set_lib_dir_flag(self, library_dirs: Iterable[str]) -> list[str]:
        return [f"-L{d}" for d in library_dirs]

    def set_lib_flag(self, libraries: Iterable[str]) -> list[str]:
        return [f"-l{d}" for d in libraries]

    def dependency_file(self, output: Path) -> Path:
        """
        Returns the path of the file in which the compiler lists the headers used by an object file.

        :param output:
            The path to the object file.

        :return:
            The path to the dependency file.
        """

        return output.with_name(f"{output.name}.d")

    def dependency_flags(self, output: Path) -> list[str]:
        return ["-MMD", "-MF", str(self.dependency_file(output))]

    def read_dependencies(self, output: Path) -> list[Path]:
        """
        Reads the files that were used to compile the specified object file.

        :param output:
            The path to the object file.

        :return:
            The source and header files, or an empty list if they are unknown.
        """

        path = self.dependency_file(output)
        if not path.is_file():
            return []

        #: The file is a Makefile rule: `output: source header ...`, where
        #: a backslash escapes spaces and continues lines.
        _, _, names = path.read_text(encoding="utf-8").replace("\\\n", " ").partition(": ")
        return [Path(name.replace("\\ ", " ")) for name in re.split(r"(?<!\\)\s+", names.strip())]

    def compile_command(self, source: Path, output: Path, config: CompileConfig) -> list[str]:
        cxx = is_cxx_source(source)

        return [self.cxx_executable if cxx else self.executable,
                *self.compile_flags(config),
                *(self.cxx_flags(config) if cxx else []),
                *self.set_include_flag(config.include_dirs),
                *self.set_define_flag(config.define_macros),
                *self.set_undefine_flag(config.undef_macros),
                *self.dependency_flags(output),
                "-c", str(source),
                "-o", str(output)]

    def link_command(self, objects: Iterable[Path], output: Path, config: LinkConfig) -> list[str]:
        #: The C compiler does not link the C++ runtime.
        return [self.cxx_executable if config.cxx else self.linker,
                *self.link_flags(config),
                #: GNU ld takes from a library only what the files before it need.
                *map(str, objects),
                *self.set_lib_dir_flag(config.library_dirs),
                *self.set_lib_flag(config.libraries),
                "-o", str(output)]