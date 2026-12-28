
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from ..models import Dependency
from ..configs import DEPENDENCIES_DIR, ARCHIVES_DIR, PACKAGES_DIR
from ..utils import get_workers, download_curl, extract_archive

from .host import make_dep_host


def download_dependencies(url: str, host: str, dependencies: list[Dependency], *, 
                          cache_dir: Path = DEPENDENCIES_DIR, jobs: int | None = None) -> None:
    """
    Download and extract dependencies for a given host platform.

    :param url:
        The base URL for downloading dependencies.
    :param host:
        The target host identifier used to select the dependency archives 
        (e.g., 'x86_64-linux-android', 'aarch64-linux-android').
    :param dependencies: 
        A list of Dependency objects to download.
    :param cache_dir:
        The cache directory where dependencies will be stored.
    """

    dep_host = make_dep_host(host)

    archives = cache_dir.joinpath(ARCHIVES_DIR)
    packages = cache_dir.joinpath(PACKAGES_DIR)

    for path in (archives, packages):
        path.mkdir(parents=True, exist_ok=True)

    extract_dir = packages.joinpath(host)

    for dependency in dependencies:
        tarball = dependency.tarball(dep_host)
        if not tarball:
            continue
        archive = archives.joinpath(tarball)
        path = download_curl(f"{url}/{dependency.release}/{tarball}", archive)
        extract_archive(path, extract_dir, method="tar")