
import os
import sys
import platform

from ..models import Arch


def detect_platform() -> str:
    """
    Detects the current platform based on the operating system and 
    environment variables.

    :return: 
        A string representing the detected platform.

    :raises ValueError:
        If the platform is unsupported.
    """

    if sys.platform == "win32":
        return "Windows"
    if sys.platform == "darwin":
        if any(key in os.environ for key in ("IPHONEOS_DEPLOYMENT_TARGET", 
                                             "IOS", 
                                             "TARGET_OS_SIMULATOR", 
                                             "SIMULATOR_DEVICE_NAME")):
            return "iOS"
        return "macOS"
    if sys.platform == "android":
        return "Android"
    if sys.platform == "linux":
        if any(key in os.environ for key in ("ANDROID_ARGUMENT",
                                             "ANDROID_ROOT")):
            return "Android"
        return "Linux"

    raise ValueError(
        "The '%s' is not supported" % sys.platform
    )


def detect_arch(machine: str | None = None) -> str:
    """
    Detects the architecture of the current machine.

    :param machine:
        An optional string representing the machine architecture name.
        If not provided, the function will use `platform.machine()` to
        determine the architecture.        

    :return:
        A string representing the detected architecture.

    :raises ValueError:
        If the architecture is unsupported.
    """

    if machine is not None:
        machine = machine.lower()
    else:
        machine = platform.machine().lower()

    if machine in ("x86", "i386", "i486", "i586", "i686"):
        return "x86"
    if machine in ("x86_64", "amd64", "x64"):
        return "x86_64"
    if machine in ("armv7", "armv7l"):
        return "armv7a"
    if machine in ("aarch64", "arm64"):
        return "arm64"

    raise ValueError(
        "The '%s' is not supported" % machine
    )


def is_native(host: str) -> bool:
    """
    Whether the host architecture is the same as the machine architecture.

    :param host:
        The target host triplet, such as `x86_64-linux-gnu` or
        `aarch64-linux-android`.

    :return:
        True if the host architecture is the same as the machine architecture,
        False otherwise.
    """
    
    return Arch.from_host(host) == Arch.from_machine(platform.machine())