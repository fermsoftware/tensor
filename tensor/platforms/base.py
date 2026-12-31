
import re
import sys
import sysconfig

from abc import ABC, abstractmethod
from pathlib import Path

from ..models import Platform, Arch, ProjectConfig
from ..compilers import CompilerBase
from ..configs import (
    CACHE_DIR,
    PACKAGES_DIR,
    CROSS_BUILD_DIR,
    EXTENSION_DIR,
    PYTHON_STABLE_ABI_TAG
)
from ..utils import (
    ensure_dir as _ensure_dir,
    read_manifest,
)
from ..python import get_inplace_library_dir


if sys.platform == "win32":
    from ..python import _win_abi_config, _win_include_dirs, PYTHON_WIN_EXT_SUFFIX

    _LIB_PYTHON_REGEX = r"\bpython\d{3}\.lib\b" # pythonXYZ.lib
    _LIB_PYTHON_LIMITED_API_REGEX = r"\bpython\d{1}\.lib\b" # pythonX.lib
else:
    from ..python import _unix_abi_config, _unix_include_dirs

    if sys.platform == "darwin":
        from ..configs import APPLE_HOST_ALIASES

        _LIB_PYTHON_REGEX = _LIB_PYTHON_LIMITED_API_REGEX = r"\blibpython\d+\.\d+\.dylib\b" # pythonX.Y.dylib
    else:
        _LIB_PYTHON_REGEX = r"\blibpython\d+\.\d+\.so\b" # pythonX.Y.so
        _LIB_PYTHON_LIMITED_API_REGEX = r"\blibpython\d+\.so\b" # pythonX.so


class PlatformBase(ABC):
    name: Platform
    """The name of the platform."""

    host_map: dict[Arch, str]
    """A mapping of architectures to their corresponding host identifiers."""

    arch_wheel_map: dict[Arch, str]
    """A mapping of architectures to their corresponding wheel tags."""

    def __init__(self, arch: Arch, *args, **kwargs):
        self.arch = arch
        self._compiler = kwargs.pop("compiler")
        self._python_inplace = kwargs.get("python_inplace", False)

    @property
    def compiler(self) -> CompilerBase:
        return self._compiler

    @property
    def host(self) -> str:
        return self.host_map[self.arch]

    @property
    def manifest_file(self) -> Path:
        return self.extension_dir("manifest.json", ensure_dir=False)

    @property
    def manifest(self) -> dict[str, object]:
        return read_manifest(self.manifest_file, {})

    @property
    def supports_parallel_build(self) -> bool:
        return sys.platform != "win32"  # Windows does not support parallel builds in this context

    @property
    def wheel_tag(self) -> str:
        arch_tag = self.arch_wheel_map[self.arch]
        manifest = self.manifest
        tag = manifest["python"]["tag"]
        abi = manifest["python"]["abi"]
        return f"{tag}-{abi}-{arch_tag}"

    def build_dir(self, *args, build_dir: Path = CROSS_BUILD_DIR, ensure_dir: bool = True) -> Path:
        if sys.platform == "win32":
            # <BUILD_DIR>\<ARCH>
            platform = ""
        else:
            # <BUILD_DIR>/<PLATFORM>/<ARCH>
            platform = self.name.value
        path = build_dir.joinpath(platform, self.host, *args).resolve()
        return _ensure_dir(path) if ensure_dir else path

    def extension_dir(self, *args, extension_dir: Path = EXTENSION_DIR, ensure_dir: bool = True) -> Path:
        path = extension_dir.joinpath(self.name.value, self.host, *args).resolve()
        return _ensure_dir(path) if ensure_dir else path

    def prefix_dir(self, *args, cache_dir: Path = CACHE_DIR, ensure_dir: bool = True) -> Path:
        path = cache_dir.joinpath(PACKAGES_DIR, self.host, *args).resolve()
        return _ensure_dir(path) if ensure_dir else path

    def python_include_dir(self, build_dir: Path = CROSS_BUILD_DIR) -> list[str]:
        if self._python_inplace:
            return [sysconfig.get_path("include")]
        if sys.platform == "win32":
            #: CPython 3.13 writes `pyconfig.h` next to the interpreter.
            return [*_win_include_dirs(build_dir), self.python_library_dir(build_dir)]
        if sys.platform == "darwin" and self.name == Platform.iOS:
            # iOS uses a framework-specific Python layout.
            #   <BUILD_DIR>/Platforms/Apple/iOS/Frameworks/<HOST_ALIAS>/include
            include_dir = self.build_dir(
                "Platforms", "Apple", "iOS", "Frameworks", APPLE_HOST_ALIASES[self.name][self.host], "include", build_dir=build_dir
            )
        else:
            # Standard Unix Python include directory.
            #   <BUILD_DIR>/include
            include_dir = self.build_dir("include", build_dir=build_dir)
        return _unix_include_dirs(include_dir)

    def python_library_dir(self, build_dir: Path = CROSS_BUILD_DIR) -> str:
        if self._python_inplace:
            return str(get_inplace_library_dir())
        lib_name = "" if sys.platform == "win32" else "lib"
        if sys.platform == "darwin" and self.name == Platform.iOS:
            # iOS Python framework libraries are stored under the host-specific framework directory.
            #   <BUILD_DIR>/Platforms/Apple/iOS/Frameworks/<HOST_ALIAS>/lib
            lib_dir = self.build_dir(
                "Platforms", "Apple", "iOS", "Frameworks", APPLE_HOST_ALIASES[self.name][self.host], lib_name, build_dir=build_dir
            )
        else:
            # Standard Unix Python library directory.
            #   <BUILD_DIR>/lib
            #
            # Windows libraries are stored directly under the architecture directory.
            #   <BUILD_DIR>/<ARCH>
            lib_dir = self.build_dir(lib_name, build_dir=build_dir)
        return str(lib_dir)

    def python_library(self, build_dir: Path = CROSS_BUILD_DIR, py_limited_api: bool = False) -> str | None:
        lib_dir = self.python_library_dir(build_dir)
        lib_dir = Path(lib_dir)

        if py_limited_api:
            pattern = _LIB_PYTHON_LIMITED_API_REGEX
        else:
            pattern = _LIB_PYTHON_REGEX

        regex = re.compile(pattern)

        for lib in lib_dir.iterdir():
            if lib.is_file() and regex.fullmatch(lib.name):
                return str(lib)

        return None

    def python_library_name(self, build_dir: Path = CROSS_BUILD_DIR, py_limited_api: bool = False) -> str:
        lib_path = self.python_library(build_dir, py_limited_api)
        if lib_path is None:
            if sys.platform == "win32":
                return ""
            return ""
        lib_name = Path(lib_path).stem
        if lib_name.startswith("lib"):
            lib_name = lib_name[3:]
        return lib_name

    def abi_tag(self, build_dir: Path = CROSS_BUILD_DIR, py_limited_api: bool = False) -> str:
        if self._python_inplace:
            suffix, soabi = sysconfig.get_config_var("EXT_SUFFIX"), sysconfig.get_config_var("SOABI")
        elif sys.platform == "win32":
            suffix, soabi = _win_abi_config(build_dir)
            if suffix:
                #: The native interpreter reports its own architecture, such as
                #: `.cp315-win_amd64.pyd`, so replace it with the target one.
                tag, _, _ = suffix.partition("-")
                suffix = f"{tag}-{self.arch_wheel_map[self.arch]}{PYTHON_WIN_EXT_SUFFIX}"
        else:
            lib_dir = self.python_library_dir(build_dir)
            suffix, soabi = _unix_abi_config(lib_dir)
        if suffix and py_limited_api:
            if sys.platform == "win32":
                suffix = suffix.replace(suffix, PYTHON_WIN_EXT_SUFFIX)
            else:
                suffix = suffix.replace(soabi, PYTHON_STABLE_ABI_TAG)
        return suffix

    @abstractmethod
    def library_suffix(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def executable_suffix(self) -> str:
        raise NotImplementedError

    def find_extensions(self, project: ProjectConfig) -> list[Path]:
        """
        Finds the built extension modules of the project.

        Other files in the directory are ignored, such as the import libraries
        written by the MSVC linker and modules that were removed from the project.

        :param project:
            The project that the extension modules belong to.

        :return:
            The paths to the extension modules.
        """

        extension_dir = self.extension_dir("extensions")
        names = project.select()

        def _module_name(path: Path) -> str:
            return ".".join((*path.relative_to(extension_dir).parent.parts, path.name.partition(".")[0]))

        return [path for path in sorted(extension_dir.rglob("*"))
                if path.suffix in (".pyd", ".so") and _module_name(path) in names]
