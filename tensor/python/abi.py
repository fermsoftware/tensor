
import sys
import subprocess

from pathlib import Path

from .utils import get_python_interpreter


if sys.platform == "win32":
    #: The extension suffix for Python extension modules on Windows.
    PYTHON_WIN_EXT_SUFFIX = ".pyd"

    def _win_abi_config(build_dir: Path) -> tuple[str, str]:
        """
        Retrieves the ABI configuration for Windows platforms by running a Python
        command that imports the `sysconfig` module and retrieves the `EXT_SUFFIX`
        and `SOABI` configuration variables.

        :param build_dir:
            The directory containing the Python build.

        :return:
            A tuple containing the `EXT_SUFFIX` and `SOABI` values.
        """

        from ..utils.cmd import run_command

        interpreter = get_python_interpreter(build_dir)

        cmd = [interpreter, "-c", "import sysconfig; "
                                  "print(sysconfig.get_config_var('EXT_SUFFIX') or '');"
                                  "print(sysconfig.get_config_var('SOABI') or '')"]
        try:
            result = run_command(cmd, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "Failed to retrieve Python ABI for Windows platform."
            ) from e

        lines = result.stdout.splitlines()
        if len(lines) != 2:
            return ("", "")

        return (lines[0], lines[1])
else:
    def _unix_abi_config(lib_dir: Path) -> tuple[str, str]:
        """
        Retrieves the ABI configuration for Unix-like platforms by importing 
        the `_sysconfigdata_*.py` module.

        :param lib_dir:
            The directory containing the Python library files.

        :return:
            A tuple containing the `EXT_SUFFIX` and `SOABI` values.
        """

        from ..utils.importer import import_module

        if not isinstance(lib_dir, Path):
            lib_dir = Path(lib_dir)

        syscfg = next(lib_dir.rglob("_sysconfigdata_*.py"), None)
        if syscfg is None:
            return ("", "")

        module = import_module("syscfg", syscfg)
        if module is None:
            return ("", "")

        return (module.build_time_vars["EXT_SUFFIX"], \
                module.build_time_vars["SOABI"])