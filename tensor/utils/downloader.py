
import time
import httpx
import hashlib
import subprocess

from pathlib import Path

from ..lib import (
    ProgressBar,
    Percentage,
    Bar,
    ETA,
    FileTransferSpeed
)

from .cmd import run_command
from .logger import logger
from .path import ensure_dir


def make_part(output: Path) -> Path:
    """
    Create a `.part` file path based on the provided output path.

    :param output:
        The final output path for the downloaded file.

    :return:
        The path to the `.part` file.
    """

    if output.suffix:
        return output.with_name(output.name + ".part")
    return output.with_name(output.name + ".part")


def check_sha256(path: Path, sha256: str) -> None:
    """
    Check that a downloaded file is the expected one, and remove it if it is not.

    :param path:
        The path to the downloaded file.
    :param sha256:
        The expected SHA-256 of the file, in lowercase hexadecimal.

    :raises RuntimeError:
        If the file has another SHA-256.
    """

    with path.open("rb") as fp:
        actual = hashlib.file_digest(fp, "sha256").hexdigest()

    if actual != sha256:
        #: An existing file is not downloaded again, so the next run would fail too.
        path.unlink()
        raise RuntimeError(
            "The SHA-256 of '%s' is %s, but %s was expected. The file was removed." % (path, actual, sha256)
        )


def download_curl(url: str, dest: Path, *, timeout: int = 300, verbose: bool = False) -> Path:
    """
    Downloads a file from the specified URL to the given destination path.

    :param url:
        The URL of the file to download.
    :param dest:
        The destination path where the file will be saved.
    :param timeout:
        The maximum time in seconds allowed for the download.
    :param verbose:
        If True, prints the download progress to the console. Default is False.

    :return: 
        The destination path where the file was saved.

    :raises subprocess.TimeoutExpired:
        If the download command times out.
    """

    if dest.exists():
        return dest

    #: An incomplete file must not count as downloaded by the next run.
    part = make_part(dest)

    cmd = [
        "curl", "-Lf", "--retry", "5", "--retry-all-errors", "-o", part, url
    ]

    logger.command(cmd)

    try:
        run_command(cmd, timeout=timeout, verbose=verbose)
        part.replace(dest)
    except subprocess.TimeoutExpired as e:
        raise TimeoutError(
            "Timeout expired while downloading: %s" % (url, )
        ) from e
    finally:
        part.unlink(missing_ok=True)

    return dest


def download_httpx(url: str, dest: Path, *, timeout: int = 30, chunk_size: int = 1024 * 64,
                  retries: int = 3, verbose: bool = False) -> Path:
    """
    Downloads a file from the specified URL to the given destination path.

    :param url:
        The URL of the file to download.
    :param dest:
        The path where the downloaded file should be saved.
    :param chunk_size:
        The size of each chunk to download at a time.
    :param timeout:
        The maximum time in seconds allowed for the download.
    :param retries:
        The number of times to retry the download if it fails.
    :param verbose:
        If True, prints the download progress to the console. Default is False.

    :return:
        The destination path where the file was saved.

    :raises IOError:
        If the download fails after the specified number of retries.
    :raises httpx.HTTPError:
        If an HTTP error occurs during the download.
    :raises OSError:
        If a file system error occurs during the download.
    """

    ensure_dir(dest.parent)

    #: The .part file is the source of truth for an interrupted download.
    part = make_part(dest)

    #: Current size of the .part file, used to determine if we are resuming 
    #: or starting over.
    current = part.stat().st_size if part.exists() else 0

    if dest.exists() and not part.exists():
        return dest

    headers  = {}
    headers["Accept-Encoding"] = "identity"
    headers["Range"] = f"bytes={current}-"

    exc = None
    widgets = None

    if verbose:
        class MyBar(Bar):
            __slots__ = ("width",)

            def __init__(self, width: int = 44, **kwargs):
                super().__init__(**kwargs)
                self.width = width

            def update(self, pbar: ProgressBar, width: int):
                return super().update(pbar, self.width)

        widgets = [
            "Downloading: ", Percentage(), " ", MyBar(), " ", ETA(), " ", FileTransferSpeed()
        ]

    for attempt in range(1, retries + 1):
        try:
            with httpx.Client(follow_redirects=True, timeout=timeout) as client:
                with client.stream("GET", url, headers=headers) as response:
                    if current > 0:
                        if response.status_code == 206:
                            resumed = True

                            content_range = response.headers.get("Content-Range")
                            if not content_range:
                                raise IOError(
                                    "Expected Content-Range header, but got none"
                                )

                            #: Parse the `Content-Range` header to determine the start 
                            #: and total sizes.
                            rv, tv = content_range.split("/", 1)
                            start, _ = rv.removeprefix("bytes ").split("-", 1)

                            start = int(start)
                            if start != current:
                                raise IOError(
                                    "Expected start position %d, but got %d" % (current, start)
                                )

                            total = int(tv)
                        elif response.status_code == 200:
                            resumed = False

                            #: The server does not support resuming downloads, 
                            #: so we need to start over.
                            current = 0
                            part.unlink(missing_ok=True)

                            total = int(response.headers.get("Content-Length", "0"))
                        elif response.status_code == 416:
                            #: Nothing comes after the .part file, so it is complete
                            #: if it has the size of the whole file.
                            if response.headers.get("Content-Range") == f"bytes */{current}":
                                part.replace(dest)
                                return dest

                            part.unlink()
                            raise IOError(
                                "The incomplete file '%s' does not belong to %s" % (part, url)
                            )
                        else:
                            response.raise_for_status()
                    else:
                        resumed = False

                        #: Raise an error if the server does not support resuming downloads 
                        #: and the file already exists.
                        response.raise_for_status()

                        total = int(response.headers.get("Content-Length", "0"))

                    #: Determine the mode for writing to the .part file 
                    #: based on whether we are resuming or starting over.
                    mode = "ab" if resumed else "wb"

                    #: Initialize the progress bar if verbose and total else None.
                    pbar = None

                    # If verbose output is enabled and the total size is known, create a progress bar.
                    if verbose and total:
                        pbar = ProgressBar(total, widgets)
                        pbar.start()
                        pbar.update(current)

                    with part.open(mode) as fp:
                        for chunk in response.iter_bytes(chunk_size):
                            if not chunk:
                                continue
                            fp.write(chunk)
                            fp.flush()
                            size = len(chunk)
                            current += size
                            if pbar:
                                pbar.update(current)

                    downloaded = part.stat().st_size
                    if total and downloaded != total:
                        raise IOError(
                            "Downloaded size %d does not match expected size %d" % (downloaded, total)
                        )

                    #: Finish the progress bar if it was initialized.
                    if pbar:
                        pbar.finish()

                    #: If the download was successful, replace the .part file 
                    #: with the final output file.
                    if dest.exists():
                        dest.unlink()
                    part.replace(dest)
                    return dest
        except (httpx.HTTPError, OSError) as e:
            exc = e

            if attempt >= retries:
                raise e

            time.sleep(min(2 ** (attempt - 1), 5))

            #: Reset the current size and headers for the next attempt.
            current = part.stat().st_size if part.exists() else 0

            headers = {}
            headers["Accept-Encoding"] = "identity"
            headers["Range"] = f"bytes={current}-"

    raise IOError(
        "Failed to download file after %d attempts: %s" % (retries, url)
    ) from exc