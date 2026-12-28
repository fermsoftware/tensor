
from dataclasses import asdict

from ..models import CleanOption, get_archs
from ..common import clean
from ..configs import ANDROID_ARCHITECTURES


def clean_android(options: CleanOption) -> None:
    """
    Clean the build artifacts for the Android platform.

    :param options:
        An instance of :class:`CleanOption` containing the options for 
        cleaning the build artifacts.
    """

    platform = options.platform
    platform_options = options.platform_options

    cross_build_dir = options.cross_build_dir

    archs = get_archs(options.arch, ANDROID_ARCHITECTURES)

    clean(platform, archs, cross_build_dir, **asdict(platform_options))