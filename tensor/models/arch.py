
from __future__ import annotations

import enum

from typing import Any

from .platform import Platform


class Arch(str, enum.Enum):
    """
    An enumeration of the supported architectures for 
    which extensions can be built.
    """

    All = "all"
    x86 = "x86"
    x86_64 = "x86_64"
    armv7a = "armv7a"
    arm64 = "arm64"

    @classmethod
    def from_machine(cls, machine: str) -> Arch:
        """
        Determines the architecture from a machine architecture name.

        :param machine:
            The machine architecture name, such as `x86_64`, `aarch64`,
            or `armv7a`.

        :return:
            The corresponding :class:`Arch` member.
        """

        from ..utils import detect_arch

        arch = detect_arch(machine)
        return Arch(arch)

    @classmethod
    def from_host(cls, host: str)-> Arch:
        """
        Determines the architecture from a target host triplet.

        :param host:
            The target host triplet, such as `x86_64-linux-gnu` or
            `aarch64-linux-android`.
            
        :return:
            The corresponding :class:`Arch` member.
        """

        if host.startswith(("i386", "i486", "i586", "i686")):
            return cls.x86
        if host.startswith(("x86_64", "amd64")):
            return cls.x86_64
        if host.startswith(("aarch64", "arm64")):
            return cls.arm64
        if host.startswith(("arm", "armv7")):
            return cls.armv7a


def get_archs(arch: Arch, architectures: dict[Arch, Any], *,
              platform: Platform | None = None) -> Arch | list[Arch]:
    """
    Resolve an architecture name using the given architecture mapping.

    If a platform is specified, the platform-specific architecture mapping
    is selected first. If no mapping exists for the architecture, the
    original architecture name is returned.

    :param arch:
        The architecture name to resolve.
    :param architectures:
        The architecture mapping to use for resolution. It may be either
        a direct architecture mapping or a platform-specific mapping.
    :param platform:
        The platform name used to select a platform-specific architecture
        mapping.

    :return:
        The resolved architecture value, or the original architecture name
        if no mapping is found.
    """

    if platform is not None:
        architectures = architectures.get(platform.value, {})
    return architectures.get(arch, arch)