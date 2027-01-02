
import os

from pathlib import Path
from shutil import rmtree
from typing import Iterable

from ..configs import CWD


def ensure_dir(path: str | Path, *parts: str | Path) -> Path:
    """
    Ensures that the specified directory exists.

    :param path:
        The path to the directory to ensure.
    :param parts:
        More parts of the path, which are joined to it.

    :return:
        The path to the directory.
    """

    path = Path(path, *parts)
    path.mkdir(parents=True, exist_ok=True)
    return path


def ensure_file(path: Path) -> Path:
    """
    Ensures that the specified file exists.

    :param path:
        The path to the file to ensure.

    :return:
        The path to the file.
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    return path


def remove_dir(path: Path) -> None:
    """
    Removes the specified directory and its contents.

    :param path:
        The path to the directory to remove.
    """

    if path.exists() and path.is_dir():
        rmtree(path)


def remove_file(path: Path) -> None:
    """
    Removes the specified file.

    :param path:
        The path to the file to remove.
    """

    if path.exists() and path.is_file():
        path.unlink()


def is_up_to_date(sources: Path | Iterable[Path], output: Path) -> bool:
    """
    Returns whether the output file is up to date with respect to the source files.

    :param sources:
        The path or paths to the source files.
    :param output:
        The path to the output file.

    :return:
        True if the output file is up to date, False otherwise.
    """

    if isinstance(sources, Path):
        sources = [sources]
    if not output.exists():
        return False
    output_mtime = output.stat().st_mtime
    return all(source.exists() and output_mtime >= source.stat().st_mtime for source in sources)


def join_path(base: Path, path: Path | str) -> Path:
    """
    Joins two paths and removes the `..` parts, so that equal paths compare equal.

    :param base:
        The absolute path of the base directory.
    :param path:
        The path relative to the base directory. It can point outside of it.

    :return:
        The absolute path.
    """

    return Path(os.path.normpath(base.joinpath(path)))


def relative_path(path: Path, base: Path) -> Path:
    """
    Returns the path relative to the base directory.

    :param path:
        The path to convert.
    :param base:
        The absolute path of the base directory.

    :return:
        The relative path. It only starts with `..` if the path is outside of
        the base directory, and has no other `..` parts.
    """

    return Path(os.path.relpath(path, base))


def short_path(path: Path, base: Path = CWD) -> str:
    """
    Returns a shortened version of the specified path relative to the base path.

    :param path:
        The path to shorten.
    :param base:
        The base path to which the path should be relative.

    :return:
        A string representing the shortened path.
    """

    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)

