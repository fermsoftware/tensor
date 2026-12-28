
from ..models import TestOption, get_archs
from ..common import test, select_archs
from ..configs import LINUX_ARCHITECTURES
from ..platforms import get_platform
from ..utils import logger


def test_linux(options: TestOption) -> None:
    """
    Test the extension modules for the Linux platform.

    :param options:
        An instance of :class:`TestOption` containing the options for 
        the test operation for the Linux platform.
    """

    platform = options.platform

    archs = get_archs(options.arch, LINUX_ARCHITECTURES)
    archs = select_archs(platform, options.arch, archs)

    with logger.phase(f"Testing extension modules for {platform.value}"):
        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value}"):
                p = get_platform(platform, arch)
                test(p, options.project, options.cross_build_dir)
