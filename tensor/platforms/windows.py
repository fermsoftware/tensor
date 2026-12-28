
from ..models import Platform, Arch
from ..configs import WINDOWS_HOSTS

from .base import PlatformBase


class WindowsPlatform(PlatformBase):
    name =  Platform.Windows
    host_map = WINDOWS_HOSTS
    arch_wheel_map = {
        Arch.x86: "win32",
        Arch.x86_64: "win_amd64",
        Arch.arm64: "win_arm64"
    }

    def __init__(self, arch: Arch, *args, **kwargs):
        super().__init__(arch, *args, **kwargs)

    def library_suffix(self) -> str:
        return ".dll"

    def executable_suffix(self) -> str:
        return ".exe"