
import functools
import subprocess

from ..models import Platform, Arch, Compiler, CompileConfig, LinkConfig, Command
from ..utils import run_command

from .base import CompilerBase


class ClangCompiler(CompilerBase):
    name = Compiler.clang

    def __init__(self, arch: Arch, *args, **kwargs):
        self._platform_name = kwargs.pop("_platform_name")
        self._deployment_target = kwargs.get("deployment_target")
        self._simulator = kwargs.get("simulator")
        self._sdk_path = kwargs.get("sdk") or self.apple_sdk_path
        super().__init__(arch, *args, **kwargs)

    @property
    def executable(self) -> str:
        return "clang"

    @property
    def cxx_executable(self) -> str:
        return "clang++"

    def _run_sdk_command(self, command: Command) -> str:
        return run_command(command, stdout=subprocess.PIPE, encoding="utf-8").stdout.strip()

    @functools.cached_property
    def apple_sdk_name(self) -> str:
        if self._platform_name == Platform.macOS:
            return "macosx"
        if self._platform_name == Platform.iOS:
            return "iphonesimulator" if self._simulator else "iphoneos"

    @functools.cached_property
    def apple_sdk_version(self) -> str:
        return self._run_sdk_command(["xcrun", "--sdk", self.apple_sdk_name, "--show-sdk-version"])

    @functools.cached_property
    def apple_sdk_path(self) -> str:
        return self._run_sdk_command(["xcrun", "--sdk", self.apple_sdk_name, "--show-sdk-path"])

    def base_flags(self, *args) -> list[str]:
        flags = ["-isysroot", self._sdk_path]
        if self._platform_name == Platform.macOS:
            flags += ["-target", f"{self.arch.value}-apple-darwin"]
            if self._deployment_target:
                flags.append(f"-mmacosx-version-min={self._deployment_target}")
        elif self._platform_name == Platform.iOS:
            target = f"{self.arch.value}-apple-ios"
            if self._deployment_target:
                target += self._deployment_target
            if self._simulator:
                target += "-simulator"
            flags += ["-target", target]
        return flags + list(args)

    def compile_flags(self, config: CompileConfig) -> list[str]:
        flags = self.base_flags()
        if config.options.optimize:
            flags.append(f"-{self.optimization_map[config.options.optimize]}")
        else:
            flags.append("-O2")
        if config.options.debug:
            flags.append("-g")
        if config.options.perf:
            flags.append("-fno-omit-frame-pointer")
        return flags

    def link_flags(self, config: LinkConfig) -> list[str]:
        flags = self.base_flags("-shared")
        #: On macOS, Python symbols are resolved from the host Python runtime
        #: when the extension is loaded, so allow unresolved symbols at link time.
        if self._platform_name == Platform.macOS:
            flags.append("-Wl,-undefined,dynamic_lookup")
        return flags