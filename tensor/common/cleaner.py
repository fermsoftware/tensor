
import sys

from pathlib import Path
from typing import Iterable

from ..models import Arch, Platform
from ..platforms import get_platform
from ..utils import remove_dir, logger


def clean(platform: Platform, archs: Iterable[Arch], cross_build_dir: Path, **kwargs) -> None:
    """
    Clean the build artifacts for the specified platform and architectures.

    :param platform:
        The platform for which the build artifacts should be 
        cleaned (e.g., "Windows", "Linux", etc.)
    :param archs:
        An iterable of architectures for which the build artifacts should be 
        cleaned (e.g., "x86", "arm64", etc.)
    :param cross_build_dir:
        The directory where the cross-build artifacts are located.
    :param kwargs:
        Additional keyword arguments that may be required for platform-specific
        cleaning operations.
    """

    target = ""

    if sys.platform == "darwin":
        from ..apple.utils import get_apple_target
        target = get_apple_target(kwargs)

    with logger.phase(f"Clean {platform.value} {target} build artifacts"):
        for arch in archs:
            p = get_platform(platform, arch, **kwargs)
            build_dir = p.build_dir(build_dir=cross_build_dir, ensure_dir=False)
            extension_dir = p.extension_dir(ensure_dir=False)
            for msg, path in [(f"Removed '{build_dir}' build artifacts.", build_dir), 
                              (f"Removed '{extension_dir}' extension artifacts.", extension_dir)]:
                if path.exists():
                    remove_dir(path)
                    logger.success(msg)