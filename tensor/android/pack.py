
from dataclasses import asdict

from ..models import PackageOption, get_archs
from ..configs import ANDROID_ARCHITECTURES
from ..platforms import get_platform
from ..utils import Packer, logger


def pack_android(options: PackageOption) -> None:
    """
    Package the Python C extension for Android platform.

    :param options:
        An instance of :class:`PackageOption` containing the options for 
        the packaging operation for the Android platform.
    """

    platform = options.platform
    platform_options = options.platform_options
    package_format = options.format

    archs = get_archs(options.arch, ANDROID_ARCHITECTURES)

    package_dest = options.package_dest

    with logger.phase(f"Create {options.format.value} package for {platform.value}"):
        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value}"):
                p = get_platform(platform, arch, **asdict(platform_options))
                packer = Packer(p, options.project, package_format, package_dest)
                packer.pack()