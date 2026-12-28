
#: The stable ABI version for Python extensions.
PYTHON_STABLE_ABI = 3

#: The minimum supported Python version.
PYTHON_MIN_VERSION = "3.9"

#: The maximum supported Python version.
PYTHON_MAX_VERSION = "3.16"

#: The stable ABI tag for Python extensions.
PYTHON_STABLE_ABI_TAG = f"abi{PYTHON_STABLE_ABI}"

def _split_python_version(version: str) -> int:
    return int(version.split(".")[1])

_PY_MIN_VER_MINOR = _split_python_version(PYTHON_MIN_VERSION)
_PY_MAX_VER_MINOR = _split_python_version(PYTHON_MAX_VERSION)

#: Mapping of Python versions to their corresponding 
#: CPython tags for wheel generation.
#: 
#: Supported Python versions range from 3.9 to 3.16 for 
#: CPython tags.
CPYTHON_TAG_MAP  = {
    f"{PYTHON_STABLE_ABI}.{minor}": f"cp{PYTHON_STABLE_ABI}{minor}"
    for minor in range(_PY_MIN_VER_MINOR, _PY_MAX_VER_MINOR + 1)
}

#: The URL to clone the CPython source code repository.
CPYTHON_CLONE_URL = "https://github.com/wxrayut/cpython.git"

#: The URL to download the CPython source code archive.
CPYTHON_ARCHIVE_URL = "https://github.com/wxrayut/cpython/archive/refs/heads/main.zip"