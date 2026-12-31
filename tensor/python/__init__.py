
import sys


if sys.platform == "win32":
    from .abi import _win_abi_config, PYTHON_WIN_EXT_SUFFIX
    from .include import _win_include_dirs
    from .utils import get_python_win_interpreter_dir
else:
    from .abi import _unix_abi_config
    from .include import _unix_include_dirs

from .build import build_native_python
from .downloader import download_cpython
from .inplace import (
    check_inplace_python,
    get_inplace_arch,
    get_inplace_library_dir,
    get_inplace_version
)
from .utils import (
    is_python_configured,
    is_python_built,
    mark_python_built,
    get_python_executable,
    get_python_interpreter,
    get_py_limited_api,
    check_cpython_version,
    get_python_host_version,
    get_cpython_tag
)