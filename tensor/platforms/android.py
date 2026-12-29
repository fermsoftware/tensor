
from ..models import Platform, Arch
from ..configs import ANDROID_API, ANDROID_HOSTS

from .base import PlatformBase


class AndroidPlatform(PlatformBase):
    name =  Platform.Android
    host_map = ANDROID_HOSTS
    arch_wheel_map = {
        Arch.x86: "x86",
        Arch.x86_64: "x86_64",
        Arch.armv7a: "armeabi_v7a",
        Arch.arm64: "arm64_v8a"
    }

    def __init__(self, arch: Arch, *args, **kwargs):
        self._android_api = kwargs.get("android_api", ANDROID_API)
        super().__init__(arch, *args, **kwargs)

    @property
    def wheel_tag(self) -> str:
        arch_tag = self.arch_wheel_map[self.arch]
        manifest = self.manifest
        tag = manifest["python"]["tag"]
        abi = manifest["python"]["abi"]
        platform_tag = f"android_{manifest['environment']['api']}"
        return f"{tag}-{abi}-{platform_tag}_{arch_tag}"

    def library_suffix(self) -> str:
        return ".so"

    def executable_suffix(self) -> str:
        return ""