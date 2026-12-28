
from ..models import Platform, Arch
from ..compilers import get_compiler

from .base import PlatformBase
from .android import AndroidPlatform
from .ios import IOSPlatform
from .linux import LinuxPlatform
from .macos import MacOSPlatform
from .windows import WindowsPlatform


#: A mapping of supported platforms to their corresponding platform classes.
SUPPORTED_PLATFORMS = {
    Platform.Android: AndroidPlatform,
    Platform.iOS: IOSPlatform,
    Platform.Linux: LinuxPlatform,
    Platform.macOS: MacOSPlatform,
    Platform.Windows: WindowsPlatform,
}


def get_platform(platform: Platform, arch: Arch, *args, **kwargs) -> PlatformBase:
    """
    Returns the platform class corresponding to the given platform.

    :param platform:
        The platform for which to retrieve the corresponding
        platform class.
    :param arch:
        The architecture for which to retrieve the corresponding
        platform class.
    :param android_api:
        The Android API level (if applicable).
    :param version:
        The version of the platform (if applicable).
    :param simulator:
        Whether the platform is a simulator (if applicable).

    :return:
        An instance of the corresponding platform class.

    :raises ValueError:
        If the specified platform is not supported or if the version is
        required but not provided for platforms that require it.
    """

    if "compiler" not in kwargs:
        kwargs["_platform_name"] = platform
        kwargs["compiler"] = get_compiler(platform, arch, *args, **kwargs)

    plat = SUPPORTED_PLATFORMS.get(platform)
    if plat is None:
        raise ValueError(
            "The '%s' platform is not supported." % (platform.value, )
        )
    return plat(arch, *args, **kwargs)