
from dataclasses import asdict

from ..models import CleanOption
from ..common import clean
from ..configs import get_apple_archs


def clean_apple(options: CleanOption) -> None:
    """
    Clean the build artifacts for the Apple platform.

    :param options:
        An instance of :class:`CleanOption` containing the options for 
        cleaning the build artifacts.
    """

    platform = options.platform
    arch = options.arch
    platform_options = options.platform_options

    cross_build_dir = options.cross_build_dir

    simulator = getattr(platform_options, "simulator", False)

    archs = get_apple_archs(platform, arch, simulator)

    clean(platform, archs, cross_build_dir, **asdict(platform_options))