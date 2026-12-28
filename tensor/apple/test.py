
from ..models import TestOption
from ..common import test, select_archs
from ..configs import get_apple_archs
from ..platforms import get_platform
from ..utils import logger


def test_apple(options: TestOption) -> None:
    """
    Test the extension modules for the Apple platform.

    :param options:
        An instance of :class:`TestOption` containing the options for 
        the test operation for the Apple platform.
    """

    from .utils import validate_apple_options, get_apple_target

    validate_apple_options(options)

    platform = options.platform
    arch = options.arch
    platform_options = options.platform_options

    simulator = getattr(platform_options, "simulator", None)

    target = get_apple_target(platform_options)
    archs = get_apple_archs(platform, arch, simulator)
    archs = select_archs(platform, options.arch, archs)

    with logger.phase(f"Testing extension modules for {platform.value} {target}"):
        for arch in archs:
            with logger.section(f"{platform.value} - {arch.value} {target}"):
                p = get_platform(platform, arch)
                test(p, options.project, options.cross_build_dir)
