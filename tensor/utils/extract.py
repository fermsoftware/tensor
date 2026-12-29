
import shutil
import subprocess

from pathlib import Path
from tempfile import TemporaryDirectory

from .cmd import run_command
from .downloader import make_part
from .logger import logger
from .path import ensure_dir, remove_dir


def extract_archive(archive: Path, dest: Path, method: str = "shutil", *,
                    strip_components: int = 0, exist_ok: bool = False) -> None:
    """
    Extracts an archive file to the specified destination directory.

    :param archive:
        The path to the archive file to extract.
    :param dest:
        The directory where the archive contents will be extracted.
    :param method:
        The method to use for extraction ('shutil', 'tar' or 'unzip').
    :param strip_components:
        The number of leading path components to remove from archive members.
    :param exist_ok:
        Whether to ignore if the destination directory already exists.
    """

    if exist_ok:
        if dest.exists():
            return

        #: An existing directory counts as extracted, so it must be complete.
        part = make_part(dest)
        remove_dir(part)
        extract_archive(archive, part, method, strip_components=strip_components)
        part.replace(dest)
        return

    ensure_dir(dest)

    if method not in ("shutil", "tar", "unzip"):
        raise ValueError(
            "'%s' is not a valid extraction method. Choose from 'shutil', 'tar', or 'unzip'." % method
        )

    try:
        if method == "shutil":
            if strip_components > 0:
                with TemporaryDirectory() as temp:
                    tempdir = Path(temp)
                    shutil.unpack_archive(archive, tempdir)
                    for path in tempdir.rglob("*"):
                        relative = path.relative_to(tempdir)
                        if len(relative.parts) <= strip_components:
                            continue
                        target = dest.joinpath(*relative.parts[strip_components:])
                        if path.is_dir():
                            ensure_dir(target)
                        else:
                            ensure_dir(target.parent)
                            shutil.move(path, target)
            else:
                shutil.unpack_archive(archive, dest)
        elif method == "tar":
            cmd = ["bsdtar", "-xpf", archive, "-C", dest]

            if strip_components:
                cmd.append(f"--strip-components={strip_components}")

            logger.command(cmd)
            run_command(cmd)
        elif method == "unzip":
            cmd = ["unzip", "-q", "-o", archive, "-d", dest]

            logger.command(cmd)
            run_command(cmd)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to extract '%s' to '%s'" % (archive, dest)
        ) from e
