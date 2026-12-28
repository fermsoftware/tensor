
import os

from pathlib import Path

from ..models import Arch, WindowsDependency


#: The path to the Visual Studio installation directory.
_WINDOWS_VSROOT_ALIAS = os.environ.get("VSINSTALLDIR")
WINDOWS_VSROOT = Path(_WINDOWS_VSROOT_ALIAS) if _WINDOWS_VSROOT_ALIAS else None

#: The path to the `vswhere.exe` utility, which is used to 
#:locate Visual Studio installations on Windows.
_WINDOWS_VSWHERE_ALIAS = os.environ.get("VSWHERE", r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
WINDOWS_VSWHERE = Path(_WINDOWS_VSWHERE_ALIAS) if _WINDOWS_VSWHERE_ALIAS else None

#: A dictionary mapping each architecture to its corresponding
#: Windows host string.
WINDOWS_HOSTS = {
    Arch.x86: "win32",
    Arch.x86_64: "amd64",
    Arch.arm64: "arm64",
}

#: A dictionary mapping each architecture to its corresponding
#: Windows architecture string used in the CPython build script.
WINDOWS_ARCH_ALIASES = {
    "win32": "Win32",
    "amd64": "x64",
    "arm64": "ARM64",
}

#: A dictionary mapping each architecture to its corresponding
#: Windows architecture.
WINDOWS_ARCHITECTURES = {
    Arch.All: (
        Arch.x86,
        Arch.x86_64,
        Arch.arm64
    )
}

#: The URL to download Windows source dependencies.
WINDOWS_DEPENDENCY_URL = ""

#: A tuple of WindowsDependency objects representing the dependencies
#: required for building Python for Windows.
WINDOWS_DEPENDENCIES = ()