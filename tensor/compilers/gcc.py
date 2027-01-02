
from ..models import Arch, Compiler, CompileConfig, LinkConfig

from .base import CompilerBase


class GCCCompiler(CompilerBase):
    name = Compiler.gcc

    def __init__(self, arch: Arch, *args, **kwargs):
        self._sysroot = kwargs.get("sysroot")
        super().__init__(arch, *args, **kwargs)

    @property
    def executable(self) -> str:
        if self.arch == Arch.x86:
            name = "i686-linux-gnu"
        elif self.arch == Arch.x86_64:
            name = "x86_64-linux-gnu"
        elif self.arch == Arch.armv7a:
            name = "arm-linux-gnueabihf"
        elif self.arch == Arch.arm64:
            name = "aarch64-linux-gnu"
        else:
            raise ValueError(
                "The %s architecture is not supported by the GCC compiler." % self.arch.value
            )
        return f"{name}-gcc"

    @property
    def cxx_executable(self) -> str:
        return self.executable.removesuffix("gcc") + "g++"

    def compile_flags(self, config: CompileConfig) -> list[str]:
        flags = ["-fPIC", "-Wall", "-Wextra", "-DNDEBUG", "-fvisibility=hidden",
                 "-Wno-maybe-uninitialized"]
        if config.options.optimize:
            flags.append(f"-{self.optimization_map[config.options.optimize]}")
        else:
            flags.append("-O2")
        if config.options.debug:
            flags.append("-g")
        if config.options.perf:
            flags.append("-fno-omit-frame-pointer")
        if self._sysroot:
            flags.append(f"--sysroot={self._sysroot}")
        return flags

    def link_flags(self, config: LinkConfig) -> list[str]:
        flags = ["-shared"]
        if self._sysroot:
            flags.append(f"--sysroot={self._sysroot}")
        return flags