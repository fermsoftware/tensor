
from ..models import Arch, LinuxDependency


#: A dictionary mapping each architecture to its corresponding
#: Linux host string.
LINUX_HOSTS = {
    Arch.x86: "i686-linux-gnu",
    Arch.x86_64: "x86_64-linux-gnu",
    Arch.armv7a: "arm-linux-gnueabihf",
    Arch.arm64: "aarch64-linux-gnu"
}

#: A dictionary mapping each architecture to its corresponding
#: Linux architecture.
LINUX_ARCHITECTURES = {
    Arch.All: (
        Arch.x86,
        Arch.x86_64,
        Arch.armv7a,
        Arch.arm64
    )
}

#: The URL to download Linux source dependencies.
LINUX_DEPENDENCY_URL = ""

#: A tuple of LinuxDependency objects representing the dependencies
#: required for building Python for Linux.
LINUX_DEPENDENCIES = ()