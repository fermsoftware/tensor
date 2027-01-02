
import json
import os
import sys
import functools
import subprocess

from pathlib import Path
from typing import Iterable

from ..models import Arch, Compiler, CompileConfig, LinkConfig
from ..configs import WINDOWS_VSROOT, WINDOWS_VSWHERE

from .base import CompilerBase, is_cxx_source


#: Mapping of target architectures to MSVC architecture strings.
_MSVC_TARGET_ARCH_MAP = {
    Arch.x86: "x86",
    Arch.x86_64: "x64",
    Arch.arm64: "arm64",
}

#: Mapping of target architectures to MSVC vcvarsall architecture strings.
_MSVC_VCVARS_ARCH_MAP = {
    Arch.x86: "x64_x86",
    Arch.x86_64: "x64",
    Arch.arm64: "x64_arm64",
}

#: Invalid paths returned when Visual Studio or MSVC tools cannot be found.
_INVALID_PATHS = (None, None, None, None)


@functools.lru_cache(maxsize=4)
def find_visual_studio(
    arch: Arch,
    vswhere: Path | None = None,
) -> tuple[Path, Path, Path, Path] | tuple[None, None, None, None]:
    """
    Finds the Visual Studio installation and MSVC compiler/linker for the given architecture.

    :param arch:
        The target architecture for which to find the Visual Studio installation.
    :param vswhere:
        The `vswhere.exe` utility. If not provided, `WINDOWS_VSROOT` or the default
        `WINDOWS_VSWHERE` will be used.

    :return:
        A tuple containing the Visual Studio root path, MSVC tools path, compiler path,
        and linker path. If Visual Studio or MSVC tools cannot be found, returns a tuple
        of None values.

    :raise FileNotFoundError:
        If the given `vswhere.exe` does not exist.
    """

    if vswhere is not None:
        if not vswhere.exists():
            raise FileNotFoundError(
                "The vswhere executable '%s' does not exist." % (vswhere, )
            )
        vsroot = None
    else:
        vswhere = WINDOWS_VSWHERE
        if vswhere is None or not vswhere.exists():
            return _INVALID_PATHS
        vsroot = WINDOWS_VSROOT

    if vsroot is None:
        #: Use `vswhere.exe` to locate the latest Visual Studio installation.
        cmd = [str(vswhere),
               "-latest",
               "-products", "*",
               "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
               "-property", "installationPath"]
        try:
            vsroot = subprocess.check_output(cmd)
            vsroot = vsroot.decode("utf-8").strip()
        except subprocess.CalledProcessError:
            return _INVALID_PATHS

        if not vsroot:
            return _INVALID_PATHS

        vsroot = Path(vsroot)

    if not vsroot.exists():
        return _INVALID_PATHS

    msvc_tools = vsroot.joinpath("VC", "Tools", "MSVC")
    if not msvc_tools.exists():
        return _INVALID_PATHS

    versions = msvc_tools.glob("*")
    if not versions:
        return _INVALID_PATHS

    def _version_tuple(name: str) -> tuple[int, ...]:
        return tuple(int(n) for n in name.split("."))

    latest = max(versions, key=lambda p: _version_tuple(p.name))

    # Prefer a 64-bit compiler host in CI/modern Windows environments,
    # but fall back to the 32-bit host if necessary.
    hosts = ("Hostx64", "Hostx86")

    target_arch = _MSVC_TARGET_ARCH_MAP[arch]

    for host in hosts:
        bin_dir = latest.joinpath("bin", host, target_arch)
        if not bin_dir.exists():
            continue
        cl = bin_dir.joinpath("cl.exe")
        linker = bin_dir.joinpath("link.exe")
        if cl.exists() and linker.exists():
            return vsroot, latest, cl, linker

    raise RuntimeError(
        "MSVC compiler and linker not found for architecture '%s' in Visual Studio installation at '%s'." % (arch.value, vsroot)
    )


@functools.lru_cache(maxsize=4)
def find_msvc_compiler(arch: Arch = Arch.x86_64, vswhere: Path | None = None) -> str | None:
    """
    Finds the MSVC compiler executable for the given architecture.

    :param arch:
        The target architecture for which to find the MSVC compiler.
    :param vswhere:
        The `vswhere.exe` utility, passed to :func:`find_visual_studio`.

    :return:
        The path to the MSVC compiler executable as a string, 
        or None if not found.
    """

    _, _, compiler, _ = find_visual_studio(arch, vswhere)
    return str(compiler) if compiler and compiler.is_file() else None


@functools.lru_cache(maxsize=4)
def find_msvc_linker(arch: Arch = Arch.x86_64, vswhere: Path | None = None) -> str | None:
    """
    Finds the MSVC linker executable for the given architecture.

    :param arch:
        The target architecture for which to find the MSVC linker.
    :param vswhere:
        The `vswhere.exe` utility, passed to :func:`find_visual_studio`.

    :return:
        The path to the MSVC linker executable as a string, 
        or None if not found.
    """

    _, _, _, linker = find_visual_studio(arch, vswhere)
    return str(linker) if linker and linker.is_file() else None


@functools.lru_cache(maxsize=4)
def find_vcvarsall(arch: Arch = Arch.x86_64, vswhere: Path | None = None) -> str | None:
    """
    Finds the `vcvarsall.bat` script for the given architecture.

    :param arch:
        The target architecture for which to find the `vcvarsall.bat` script.
    :param vswhere:
        The `vswhere.exe` utility, passed to :func:`find_visual_studio`.

    :return:
        The path to the `vcvarsall.bat` script as a string, 
        or None if not found.
    """

    vsroot, _, _, _ = find_visual_studio(arch, vswhere)
    if vsroot is None:
        return None
    vcvarsall = vsroot.joinpath("VC", "Auxiliary", "Build", "vcvarsall.bat")
    return str(vcvarsall) if vcvarsall.exists() else None


@functools.lru_cache(maxsize=4)
def get_vsvarsall_env(arch: Arch = Arch.x86_64, vswhere: Path | None = None) -> dict[str, str] | None:
    """
    Retrieves the environment variables set by the `vcvarsall.bat` script for 
    the given architecture.
    
    :param arch:
        The target architecture for which to retrieve the environment variables.
    :param vswhere:
        The `vswhere.exe` utility, passed to :func:`find_visual_studio`.

    :return:
        A dictionary containing the environment variables set by `vcvarsall.bat`,
        or None if the script cannot be found or executed.
    """

    vcvarsall = find_vcvarsall(arch, vswhere)
    if vcvarsall is None:
        return None

    cmd = f'"{vcvarsall}" {_MSVC_VCVARS_ARCH_MAP[arch]} && set'
    cwd = os.environ.get("SystemRoot", "C:\\Windows")

    try:
        result = subprocess.check_output(cmd, cwd=cwd, shell=True, text=True)
    except subprocess.CalledProcessError:
        return None

    env = {}

    for line in result.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            env[key] = value

    return env


class MSVCCompiler(CompilerBase):
    name = Compiler.msvc

    def __init__(self, arch, *args, **kwargs):
        self._vswhere = kwargs.get("vswhere")
        super().__init__(arch, *args, **kwargs)

    @property
    def executable(self) -> str:
        return find_msvc_compiler(self.arch, self._vswhere)

    @property
    def cxx_executable(self) -> str:
        return self.executable

    @property
    def linker(self) -> str:
        return find_msvc_linker(self.arch, self._vswhere)

    if sys.platform == "win32":
        @property
        def env(self) -> dict[str, str] | None:
            return get_vsvarsall_env(self.arch, self._vswhere)

    @property
    def object_suffix(self) -> str:
        return ".obj"

    def compile_flags(self, config: CompileConfig) -> list[str]:
        flags = ["/c", "/nologo", "/utf-8", "/W3", "/MD", "/FS",
                 "/D_CRT_SECURE_NO_WARNINGS", "/D_CRT_NONSTDC_NO_WARNINGS"]
        if config.options.debug:
            #: Stored in the object files. `/Zi` would write to the current directory.
            flags.append("/Z7")
        else:
            flags.append("/DNDEBUG")
        if config.options.optimize:
            flags.append(f"/{self.optimization_map[config.options.optimize]}")
        else:
            flags.append("/Od")
        if config.options.perf:
            flags.append("/Oy-")
        return flags

    def cxx_flags(self, config: CompileConfig) -> list[str]:
        std = config.options.project.cxx_std
        #: Without these, exceptions do not call destructors and `__cplusplus` is always 199711L.
        return ["/EHsc", "/Zc:__cplusplus",
                #: MSVC has no final name for C++23 yet.
                "/std:c++latest" if std == "c++23" else f"/std:{std}"]

    def link_flags(self, config: LinkConfig) -> list[str]:
        flags = ["/nologo", "/DLL", "/INCREMENTAL:NO", "/MANIFEST:EMBED,ID=2", "/MANIFESTUAC:NO"]
        if config.options.optimize:
            flags.extend(["/OPT:REF", "/OPT:ICF"])
        if config.options.debug:
            #: Creates a `.pdb` file next to the extension module.
            flags.append("/DEBUG")
        return flags

    def set_include_flag(self, include_dirs: Iterable[str]) -> list[str]:
        return [f"/I{d}" for d in include_dirs]

    def set_define_flag(self, defines: Iterable[tuple[str, str | None]]) -> list[str]:
        flags = []
        for key, value in defines:
            if value is not None:
                flags.append(f"/D{key}={value}")
            else:
                flags.append(f"/D{key}")
        return flags

    def set_undefine_flag(self, undefines: Iterable[str]) -> list[str]:
        return [f"/U{u}" for u in undefines]

    def set_lib_dir_flag(self, library_dirs: Iterable[str]) -> list[str]:
        return [f"/LIBPATH:{d}" for d in library_dirs]

    def set_export_symbol(self, export_symbols: Iterable[str]) -> list[str]:
        return [f"/EXPORT:{symbol}" for symbol in export_symbols]

    def set_lib_flag(self, libraries: Iterable[str]) -> list[str]:
        return [lib if lib.lower().endswith(".lib") else f"{lib}.lib" for lib in libraries]

    def dependency_flags(self, output: Path) -> list[str]:
        return ["/sourceDependencies", str(self.dependency_file(output))]

    def read_dependencies(self, output: Path) -> list[Path]:
        path = self.dependency_file(output)
        if not path.is_file():
            return []

        data = json.loads(path.read_text(encoding="utf-8"))["Data"]
        return [Path(name) for name in (data["Source"], *data["Includes"])]

    def compile_command(self, source: Path, output: Path, config: CompileConfig) -> list[str]:
        cxx = is_cxx_source(source)

        return [self.executable,
                *self.compile_flags(config),
                *(self.cxx_flags(config) if cxx else []),
                *self.set_include_flag(config.include_dirs),
                *self.set_define_flag(config.define_macros),
                *self.set_undefine_flag(config.undef_macros),
                *self.dependency_flags(output),
                f"{'/Tp' if cxx else '/Tc'}{source}",
                f"/Fo{output}"]

    def link_command(self, objects: Iterable[Path], output: Path, config: LinkConfig) -> list[str]:
        return [self.linker,
                *self.link_flags(config),
                *self.set_lib_dir_flag(config.library_dirs),
                *self.set_lib_flag(config.libraries),
                *self.set_export_symbol(config.export_symbols),
                *map(str, objects),
                f"/OUT:{output}",
                f"/IMPLIB:{output.with_suffix('.lib')}"]