
from ..models import PackageOption, get_archs
from ..configs import LINUX_ARCHITECTURES
from ..platforms import get_platform
from ..utils import Packer, logger

from .audit import find_manylinux


def pack_linux(options: PackageOption) -> None:
    """
    Package the Python C extension for Linux platform.

    :param options:
        An instance of :class:`PackageOption` containing the options for 
        the packaging operation for the Linux platform.
    """

    platform = options.platform
    package_format = options.format

    archs = get_archs(options.arch, LINUX_ARCHITECTURES)

    package_dest = options.package_dest

    with logger.phase(f"Create {options.format.value} package for {platform.value}"):
        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value}"):
                p = get_platform(platform, arch)
                manylinux = find_manylinux(p, options.project, options.manylinux)
                packer = Packer(p, options.project, package_format, package_dest, manylinux=manylinux)
                packer.pack()