
from functools import wraps
from pathlib import Path

from ..models import CPythonDownloadMethod
from ..configs import (
    CACHE_DIR,
    CPYTHON_DIR,
    CPYTHON_CLONE_URL,
    CPYTHON_ARCHIVE_URL
)


#: Name of the downloaded CPython source archive.
_CPYTHON_NAME = "cpython-main.zip"

#: Path to the configure file in the CPython source directory.
_CONFIGURE_FILE = CPYTHON_DIR.joinpath("configure")


def cpython_downloader(func: callable) -> callable:
    """
    A decorator that wraps a function to download the CPython source code
    if it is not already present in the system.

    :param func:
        The function to be wrapped.

    :return:
        The wrapped function.
    """

    @wraps(func)
    def wrapper(dest: Path) -> None:
        from ..utils.extract import extract_archive
        from ..utils.logger import logger

        need_extract = False
    
        #: If the download method is `Git`, the destination is 
        #: the `CPYTHON_DIR`. Otherwise, it is a zip archive in 
        #: the destination directory.
        if func.__name__ == "download_cpython_git":
            archive = CPYTHON_DIR #: Actually, this is the destination directory for Git clone.
        else:
            archive = dest.joinpath(_CPYTHON_NAME)
            need_extract = True

        func(archive, logger.verbose)

        if not _CONFIGURE_FILE.exists():
            if need_extract:
                extract_archive(archive, CPYTHON_DIR, strip_components=1, exist_ok=False)
                need_extract = False
        else:
            #: Assume that the CPython source code is already extracted 
            #: if the configure file exists.
            logger.info(
                f"{_CONFIGURE_FILE.parent} is already extracted, skipping extraction."
            )

    return wrapper


@cpython_downloader
def download_cpython_git(dest: Path, verbose: bool) -> None:
    """
    Download the CPython source code using `Git`.

    :param dest:
        The destination path where the CPython source code will be cloned.
    :param verbose:
        If True, print the Git command being executed.
    """

    from ..utils.git import git_clone

    git_clone(CPYTHON_CLONE_URL, dest, depth=1, exist_ok=True, verbose=verbose)


@cpython_downloader
def download_cpython_curl(dest: Path, verbose: bool) -> None:
    """
    Download the CPython source code using `curl`.

    :param dest:
        The destination path where the CPython source code will be saved.
    :param verbose:
        If True, print the curl command being executed.
    """

    from ..utils.downloader import download_curl

    download_curl(CPYTHON_ARCHIVE_URL, dest, verbose=verbose)


@cpython_downloader
def download_cpython_httpx(dest: Path, verbose: bool) -> None:
    """
    Download the CPython source code using `httpx`.

    :param dest:
        The destination path where the CPython source code will be saved.
    :param verbose:
        If True, print the httpx command being executed.
    """

    from ..utils.downloader import download_httpx

    download_httpx(CPYTHON_ARCHIVE_URL, dest, verbose=verbose)


def download_cpython(method: CPythonDownloadMethod, dest: Path = CACHE_DIR) -> None:
    """
    Downloads the CPython source code using the specified method.

    :param method:
        The method to use for downloading the CPython source code.
    :param dest:
        The destination path where the CPython source code will be saved.

    :raises ValueError:
        If the specified download method is not supported.
    """

    dispatch = {
        CPythonDownloadMethod.Git: download_cpython_git,
        CPythonDownloadMethod.Curl: download_cpython_curl,
        CPythonDownloadMethod.Httpx: download_cpython_httpx
    }

    try:
        action = dispatch[method]
    except KeyError:
        raise ValueError(
            "The '%s' download method is not supported." % (method.value, )
        )

    action(dest)
