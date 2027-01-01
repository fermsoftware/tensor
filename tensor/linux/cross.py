import os
import platform
import shutil
import subprocess

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from ..models import Arch
from ..configs import SHELLS_DIR
from ..python import is_python_built
from ..utils import is_native, logger, run_command


_INSTALLER = Path(SHELLS_DIR, "installers", "install-linux-cross-dependencies.sh")

_READY = "The cross-compilation packages are ready."


def needs_cross_dependencies(arch: Arch, host: str, build_dir: Path, sysroot: Path | None = None) -> bool:
    """
    Whether the installer must run before building for the target.

    :param arch:
        The target architecture.
    :param host:
        The Linux target host, such as `aarch64-linux-gnu`.
    :param build_dir:
        The directory of the CPython build for the target.
    :param sysroot:
        The sysroot of the target, if the user has one.

    :return:
        True if packages may be missing and the installer supports this
        machine, False otherwise.
    """

    if is_native(host) or sysroot is not None:
        return False

    #: The user runs this build through the installer.
    if os.environ.get("TENSOR_CROSS_ARCH") == arch.value:
        return False

    #: Only the CPython build needs the libraries, which the installer removes again.
    if is_python_built(build_dir) and shutil.which(f"{host}-gcc") and shutil.which(f"{host}-g++"):
        return False

    try:
        system = platform.freedesktop_os_release()
    except OSError:
        return False

    return (
        (system["ID"], system.get("VERSION_ID")) == ("ubuntu", "24.04")
        and Arch.from_machine(platform.machine()) == Arch.x86_64
        and shutil.which("sudo") is not None
    )


@contextmanager
def cross_dependencies(arch: Arch, host: str, build_dir: Path, sysroot: Path | None = None) -> Iterator[None]:
    """
    Keeps the packages for cross-compiling CPython installed inside the `with`
    block, and restores the apt settings of the machine after it.

    The parameters are those of :func:`needs_cross_dependencies`. Nothing is
    done if it returns False.

    :raise RuntimeError:
        If the packages cannot be installed or the settings cannot be restored.
    """

    if not needs_cross_dependencies(arch, host, build_dir, sysroot):
        yield
        return

    logger.warning(
        f"Building for {arch.value} may install packages with sudo and change the apt settings until CPython is built."
    )

    #: The installer restores the settings when this command ends. `cat` ends when
    #: its input is closed, which also happens if this process is killed.
    cmd = ["bash", str(_INSTALLER), "sh", "-c", f"echo '{_READY}'; exec cat"]
    logger.command(cmd)

    installer = subprocess.Popen(cmd, env={**os.environ, "ARCH": arch.value}, encoding="utf-8",
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for line in installer.stdout:
            if line.rstrip() == _READY:
                break
            if logger.verbose:
                logger.write(line.rstrip())
        else:
            raise RuntimeError(
                "Failed to install the cross-compilation packages for '%s'." % (arch.value, )
            )
        yield
    finally:
        #: Closes the input and waits for the installer.
        installer.communicate()

    if installer.returncode != 0:
        raise RuntimeError(
            "Failed to restore the apt settings. Try again with: tensor Linux apt-restore"
        )


def restore_apt() -> None:
    """
    Restore the apt settings of the machine after a build that did not finish.

    :raise RuntimeError:
        If the settings cannot be restored, or if a build is using them.
    """

    cmd = ["bash", str(_INSTALLER), "--restore"]
    logger.command(cmd)

    try:
        run_command(cmd, verbose=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError("Failed to restore the apt settings.") from e
