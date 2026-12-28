
import sys

from pathlib import Path
from typing import Iterable


if sys.platform == "win32":
    from ..configs import CPYTHON_DIR

    def _win_include_dirs(build_dir: Path | None = None) -> Iterable[str]:
        """
        Retrieves the include directories for Windows platforms.

        :param build_dir:
            The directory containing the Python build. If not provided, the default
            CPYTHON_DIR will be used.
        
        :return:
            A list of include directory paths as strings.
        """

        result = []

        for name in ("Include", "PC"):
            path = CPYTHON_DIR.joinpath(name)
            assert path.exists()
            result.append(path)

        return list(map(str, result))
else:
    from sysconfig import get_path

    def _unix_include_dirs(include_dir: Path) -> Iterable[str]:
        """
        Retrieves the include directories for Unix-like platforms.

        :param include_dir:
            The directory containing the Python include files.

        :return:
            A list of include directory paths as strings.
        """

        result = include_dir.glob("python*")
        if not result:
            result = [get_path("include")]
        return list(map(str, result))
