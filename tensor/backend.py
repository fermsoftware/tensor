""" The build backend (PEP 517), which `pip install .` and `python -m build` use. """

import io
import subprocess
import sys
import tarfile

from pathlib import Path
from tempfile import TemporaryDirectory

from .models import Platform, ProjectConfig
from .configs import PYPROJECT_FILE
from .python import get_inplace_arch
from .utils import detect_platform, ensure_dir, load_project, logger, run_command
from .utils.metadata import make_entry_points, make_metadata


def _run_tensor(*args: str) -> None:
    """
    Runs a command of this tool for the platform of this machine.

    :param args:
        The command and its options, which can follow global options.

    :raise RuntimeError:
        If the command fails.
    """

    #: `-P` keeps the files of the project from replacing the modules of this tool.
    cmd = [sys.executable, "-P", "-m", "tensor", *args]
    logger.command(cmd)

    try:
        run_command(cmd)
    except subprocess.CalledProcessError as e:
        raise RuntimeError("tensor failed to build the project. The error is shown above.") from e


def _find_tracked_files(project: ProjectConfig) -> list[str]:
    """
    Finds the files of the project that Git tracks, so that secrets and build
    artifacts stay out of the source distribution.

    :param project:
        The project to package.

    :return:
        The paths, relative to the project root.

    :raise RuntimeError:
        If Git does not track the project.
    """

    cmd = ["git", "ls-files", "-z", "--recurse-submodules"]
    logger.command(cmd)

    try:
        output = run_command(cmd, cwd=project.root, stdout=subprocess.PIPE, encoding="utf-8").stdout
    except (OSError, subprocess.CalledProcessError):
        output = ""

    files = [file for file in output.split("\0") if file]
    if PYPROJECT_FILE.name not in files:
        raise RuntimeError(
            "Git does not track '%s'. A source distribution contains the files that Git tracks, so add them with "
            "'git add' first. To build only a wheel, use 'python -m build --wheel'." % (PYPROJECT_FILE, )
        )

    #: A deleted file is tracked until the next commit.
    return [file for file in files if project.root.joinpath(file).is_file()]


def _remove_owner(info: tarfile.TarInfo) -> tarfile.TarInfo:
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    return info


def prepare_metadata_for_build_wheel(metadata_directory: str, config_settings: dict | None = None) -> str:
    """
    Creates the metadata of the wheel. Without this, pip builds the project twice.

    :param metadata_directory:
        The directory to create the `.dist-info` directory in.
    :param config_settings:
        The settings of the frontend. They are not used.

    :return:
        The name of the `.dist-info` directory.
    """

    project = load_project(PYPROJECT_FILE, Platform(detect_platform()))
    dist_info = ensure_dir(metadata_directory, f"{project.release}.dist-info")

    dist_info.joinpath("METADATA").write_bytes(make_metadata(project))
    entry_points = make_entry_points(project)
    if entry_points:
        dist_info.joinpath("entry_points.txt").write_text(entry_points, encoding="utf-8")

    return dist_info.name


def build_wheel(wheel_directory: str, config_settings: dict | None = None, metadata_directory: str | None = None) -> str:
    """
    Builds a wheel for the Python that runs this tool.

    :param wheel_directory:
        The directory to create the wheel in.
    :param config_settings:
        The settings of the frontend. They are not used.
    :param metadata_directory:
        The prepared metadata. It is not used.

    :return:
        The file name of the wheel.
    """

    platform = detect_platform()

    #: `--clean` keeps the result independent of earlier builds.
    _run_tensor("--clean", platform, "build", "--python-inplace")

    dest = ensure_dir(wheel_directory)

    with TemporaryDirectory(dir=dest) as directory:
        _run_tensor(platform, "package", "--arch", get_inplace_arch().value, "--package-dest", directory)
        wheel, = Path(directory).glob("*.whl")
        wheel.replace(dest.joinpath(wheel.name))

    return wheel.name


def build_sdist(sdist_directory: str, config_settings: dict | None = None) -> str:
    """
    Creates a source distribution with the files that Git tracks.

    :param sdist_directory:
        The directory to create the source distribution in.
    :param config_settings:
        The settings of the frontend. They are not used.

    :return:
        The file name of the source distribution.
    """

    project = load_project(PYPROJECT_FILE, Platform(detect_platform()))
    files = _find_tracked_files(project)
    metadata = make_metadata(project)

    path = ensure_dir(sdist_directory).joinpath(f"{project.release}.tar.gz")

    with tarfile.open(path, "w:gz", format=tarfile.PAX_FORMAT) as tar:
        for file in files:
            tar.add(project.root.joinpath(file), f"{project.release}/{file}", filter=_remove_owner)

        info = tarfile.TarInfo(f"{project.release}/PKG-INFO")
        info.size = len(metadata)
        tar.addfile(info, io.BytesIO(metadata))

    return path.name
