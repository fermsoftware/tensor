
from ..models import Platform, Arch
from ..configs import APPLE_HOSTS

from .macos import MacOSPlatform


class IOSPlatform(MacOSPlatform):
    name =  Platform.iOS
    host_map = APPLE_HOSTS[name]

    def __init__(self, arch: Arch, *args, **kwargs):
        self.simulator = kwargs.get("simulator", False)
        super().__init__(arch, *args, **kwargs)

    @property
    def host(self) -> str:
        key = (self.arch, self.simulator)
        return self.host_map[key]

    @property
    def wheel_tag(self) -> str:
        manifest = self.manifest
        tag = manifest["python"]["tag"]
        abi = manifest["python"]["abi"]
        sdk = "iphonesimulator" if self.simulator else "iphoneos"
        return f"{tag}-{abi}-ios_{self.deployment_target}_{self.arch.value}_{sdk}"