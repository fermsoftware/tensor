
from ..models import Platform, Arch
from ..configs import LINUX_HOSTS

from .base import PlatformBase


class LinuxPlatform(PlatformBase):
    name =  Platform.Linux
    host_map = LINUX_HOSTS
    arch_wheel_map = {
        Arch.x86: "i686",
        Arch.x86_64: "x86_64",
        Arch.armv7a: "armv7l",
        Arch.arm64: "aarch64"
    }

    def __init__(self, arch: Arch, *args, **kwargs):
        super().__init__(arch, *args, **kwargs)

    @property
    def wheel_tag(self) -> str:
        arch_tag = self.arch_wheel_map[self.arch]
        manifest = self.manifest
        tag = manifest["python"]["tag"]
        abi = manifest["python"]["abi"]
        return f"{tag}-{abi}-{{manylinux}}_{arch_tag}"

    def library_suffix(self) -> str:
        return ".so"

    def executable_suffix(self) -> str:
        return ""