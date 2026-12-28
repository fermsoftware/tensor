
import os

from ..models import Platform, Arch
from ..configs import APPLE_HOSTS, APPLE_DEPLOYMENT_TARGETS

from .base import PlatformBase


class MacOSPlatform(PlatformBase):
    name =  Platform.macOS
    host_map = APPLE_HOSTS[name]
    arch_wheel_map = {
        Arch.x86_64: "x86_64",
        Arch.arm64: "arm64"
    }

    def __init__(self, arch: Arch, *args, **kwargs):
        super().__init__(arch, *args, **kwargs)

    @property
    def deployment_target(self):
        env = self.manifest["environment"]
        target = env.get("deployment_target") or APPLE_DEPLOYMENT_TARGETS[self.name][self.arch]
        return target.replace(".", "_")

    @property
    def wheel_tag(self) -> str:
        arch_tag = self.arch_wheel_map[self.arch]
        manifest = self.manifest
        tag = manifest["python"]["tag"]
        abi = manifest["python"]["abi"]
        return f"{tag}-{abi}-macosx_{self.deployment_target}_{arch_tag}"

    def library_suffix(self) -> str:
        return ".dylib"

    def executable_suffix(self) -> str:
        return ""