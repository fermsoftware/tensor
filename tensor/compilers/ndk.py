
from ..models import Arch, Compiler, CompileConfig, LinkConfig
from ..configs import ANDROID_API, ANDROID_NDK

from .gcc import GCCCompiler


class NDKClangCompiler(GCCCompiler):
    name = Compiler.ndk_clang

    def __init__(self, arch: Arch, *args, **kwargs):
        self._android_ndk = kwargs.get("android_ndk", ANDROID_NDK)
        self._android_api = kwargs.get("android_api", ANDROID_API)
        super().__init__(arch, *args, **kwargs)

    @property
    def executable(self) -> str:
        llvm = self._android_ndk.joinpath("toolchains", "llvm", "prebuilt", "linux-x86_64", "bin")
        if self.arch == Arch.x86:
            cc = llvm.joinpath(f"i686-linux-android{self._android_api}-clang")
        elif self.arch == Arch.x86_64:
            cc = llvm.joinpath(f"x86_64-linux-android{self._android_api}-clang")
        elif self.arch == Arch.armv7a:
            cc = llvm.joinpath(f"armv7a-linux-androideabi{self._android_api}-clang")
        elif self.arch == Arch.arm64:
            cc = llvm.joinpath(f"aarch64-linux-android{self._android_api}-clang")
        else:
            raise ValueError(
                "The %s architecture is not supported by the NDK compiler." % self.arch.value
            )
        return cc.as_posix()

    @property
    def cxx_executable(self) -> str:
        return f"{self.executable}++"

    def compile_flags(self, config: CompileConfig):
        flags = ["-fPIC", "-Wall", "-Wextra", "-DNDEBUG", "-fvisibility=hidden",
                 "-Wno-uninitialized", "-Wno-#pragma-messages"]
        if config.options.optimize:
            flags.append(f"-{self.optimization_map[config.options.optimize]}")
        else:
            flags.append("-O2")
        if config.options.debug:
            flags.append("-g")
        if config.options.perf:
            flags.append("-fno-omit-frame-pointer")
        return flags

    def link_flags(self, config: LinkConfig):
        #: Devices with 16 KB pages need this alignment. CPython is linked with it too.
        flags = ["-shared", "-Wl,-z,max-page-size=16384"]
        if config.cxx:
            #: Android has no C++ runtime that apps can use, so each module has its own.
            flags.append("-static-libstdc++")
        return flags