import json
import re
import subprocess
import sys

from pathlib import Path
from tempfile import TemporaryDirectory

from ..models import Manylinux, PackageFormat, ProjectConfig
from ..platforms import PlatformBase
from ..utils import Packer, logger, run_command


#: The glibc versions of the standards that are named by year.
_LEGACY_GLIBC = {
    Manylinux.Manylinux2010: (2, 12),
    Manylinux.Manylinux2014: (2, 17)
}


def _glibc_version(manylinux: str) -> tuple[int, int] | None:
    """
    Returns the glibc version of a Linux standard.

    :param manylinux:
        The Linux standard, such as `manylinux_2_28`.

    :return:
        The glibc version, or `None` for the plain `linux` tag.
    """

    if manylinux in _LEGACY_GLIBC:
        return _LEGACY_GLIBC[manylinux]
    match = re.fullmatch(r"manylinux_(\d+)_(\d+)", manylinux)
    return (int(match[1]), int(match[2])) if match else None


def _audit(platform: PlatformBase, project: ProjectConfig) -> dict:
    """
    Checks the files of the package with auditwheel.

    :param platform:
        The platform for which the project is being packaged.
    :param project:
        The project to package.

    :return:
        The report of auditwheel.

    :raise RuntimeError:
        If auditwheel fails.
    """

    with TemporaryDirectory() as directory:
        #: auditwheel only reads wheels. It ignores the version in this tag, but
        #: needs one to know that the wheel is for glibc.
        packer = Packer(platform, project, PackageFormat.Wheel, Path(directory),
                        manylinux=Manylinux.Manylinux_2_17.value)
        packer.pack()

        #: `-P` keeps the modules of the project from replacing those of auditwheel.
        cmd = [sys.executable, "-P", "-m", "auditwheel", "show", "--json", str(packer.package_dest)]
        logger.command(cmd)

        try:
            result = run_command(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "Failed to check the Linux package for '%s' with auditwheel: %s" % (platform.arch.value, (e.stdout + e.stderr).strip())
            ) from e

    return json.loads(result.stdout)


def find_manylinux(platform: PlatformBase, project: ProjectConfig, manylinux: Manylinux | None = None) -> str:
    """
    Finds the Linux standard that the built extension modules comply with.

    :param platform:
        The platform for which the project is being packaged.
    :param project:
        The project to package.
    :param manylinux:
        The Linux standard that was requested. If omitted, the oldest one that
        the extension modules support is used.

    :return:
        The Linux standard to use in the package tag, or `linux` if the
        extension modules do not comply with any.

    :raise RuntimeError:
        If the extension modules do not comply with the requested standard.
    """

    with logger.section("Checking the Linux compatibility"):
        report = _audit(platform, project)

    supported = report["overall_tag"].removesuffix(f"_{platform.arch_wheel_map[platform.arch]}")
    version = _glibc_version(supported)

    needs = ", ".join([*(f"{name} ({', '.join(versions)})" for name, versions in report["versioned_symbols"].items()),
                       *report["external_libs"]])

    if manylinux is not None:
        if version is None or version > _glibc_version(manylinux.value):
            raise RuntimeError(
                "The extension modules do not comply with '%s', only with '%s'. They need: %s. "
                "Build on an older Linux distribution, or leave out --manylinux." % (manylinux.value, supported, needs)
            )
        return manylinux.value

    if version is None:
        logger.warning(
            f"The package does not comply with any manylinux standard, so PyPI does not accept it. It needs: {needs}"
        )
    else:
        logger.info(f"The package supports {supported} and later")

    return supported
