
from ..models import TestOption, get_archs
from ..common import test, select_archs
from ..configs import WINDOWS_ARCHITECTURES
from ..platforms import get_platform
from ..utils import logger


def test_windows(options: TestOption) -> None:
    """
    Test the extension modules for the Windows platform.

    :param options:
        An instance of :class:`TestOption` containing the options for 
        the test operation for the Windows platform.
    """

    platform = options.platform

    archs = get_archs(options.arch, WINDOWS_ARCHITECTURES)
    archs = select_archs(platform, options.arch, archs)

    with logger.phase(f"Testing extension modules for {platform.value}"):
        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value}"):
                p = get_platform(platform, arch)
                test(p, options.project, options.cross_build_dir)
