
from dataclasses import asdict

from ..models import PackageOption
from ..configs import get_apple_archs
from ..platforms import get_platform
from ..utils import Packer, logger


def pack_apple(options: PackageOption) -> None:
    """
    Package the Python C extension for Apple platform.

    :param options:
        An instance of :class:`PackageOption` containing the options for 
        the packaging operation for the Apple platform.
    """

    from .utils import validate_apple_options, get_apple_target

    validate_apple_options(options)

    platform = options.platform
    arch = options.arch
    platform_options = options.platform_options
    package_format = options.format

    simulator = getattr(platform_options, "simulator", None)

    target = get_apple_target(platform_options)
    archs = get_apple_archs(platform, arch, simulator)

    package_dest = options.package_dest

    with logger.phase(f"Create {package_format.value} package for {platform.value} {target}"):
        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value} {target}"):
                p = get_platform(platform, arch, **asdict(platform_options))
                packer = Packer(p, options.project, package_format, package_dest)
                packer.pack()