""" The build backend (PEP 517), which `pip install .` and `python -m build` use. """

import io
import subprocess
import sys
import tarfile

from pathlib import Path
from tempfile import TemporaryDirectory

from wheel.wheelfile import WheelFile

from .models import Platform, ProjectConfig
from .configs import PYPROJECT_FILE
from .python import get_inplace_arch
from .utils import detect_platform, ensure_dir, load_project, logger, run_command
from .utils.metadata import make_entry_points, make_metadata


#: The module of an editable install that finds the C extension modules, because
#: Python only searches the source directory for the modules of the package.
_EDITABLE_FINDER = '''\
import sys

from pathlib import Path

MODULES = %r


class Finder:

    @staticmethod
    def find_spec(name, path=None, target=None):
        if name in MODULES:
            from importlib.util import spec_from_file_location
            return spec_from_file_location(name, Path(__file__).parent.joinpath(MODULES[name]))


sys.meta_path.insert(0, Finder)
'''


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


#: An editable wheel has the same metadata.
prepare_metadata_for_build_editable = prepare_metadata_for_build_wheel


def build_editable(wheel_directory: str, config_settings: dict | None = None, metadata_directory: str | None = None) -> str:
    """
    Builds a wheel for `pip install -e` (PEP 660). It contains the C extension
    modules, and a link to the directory with the Python files.

    :param wheel_directory:
        The directory to create the wheel in.
    :param config_settings:
        The settings of the frontend. They are not used.
    :param metadata_directory:
        The prepared metadata. It is not used.

    :return:
        The file name of the wheel.

    :raise ValueError:
        If the package cannot be imported from its directory.
    """

    project = load_project(PYPROJECT_FILE, Platform(detect_platform()))

    #: Without Python files, there is nothing to link to.
    if project.package_dir is None:
        return build_wheel(wheel_directory)

    parts = project.package.split(".")
    if list(project.package_dir.parts[-len(parts):]) != parts:
        raise ValueError(
            "'package-dir' must end with '%s' for an editable install, but it is '%s'. Rename the directory, or use "
            "'pip install .'." % ("/".join(parts), project.package_dir)
        )

    source_dir = str(project.package_dir.parents[len(parts) - 1])
    finder = "_editable_" + project.release.partition("-")[0]
    names = project.select()
    modules = {}

    dest = ensure_dir(wheel_directory)

    with TemporaryDirectory(dir=dest) as directory:
        name = build_wheel(directory)

        with WheelFile(Path(directory, name)) as source, WheelFile(dest.joinpath(name), "w") as whl:
            for file in source.namelist():
                module = file.partition(".")[0].replace("/", ".")
                if file.endswith((".pyd", ".so")) and module in names:
                    modules[module] = file
                #: The other files of the package are used from the source directory.
                elif file.startswith("/".join(parts) + "/") or file == source.record_path:
                    continue
                whl.writestr(file, source.read(file))

            whl.writestr(f"{finder}.py", _EDITABLE_FINDER % (modules, ))

            #: IDEs understand a plain path, but its encoding depends on the version of Python.
            link = source_dir if source_dir.isascii() else f"import sys; sys.path.append({source_dir!a})"
            whl.writestr(f"{finder}.pth", f"{link}\nimport {finder}\n")

    return name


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
