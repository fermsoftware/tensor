from ..models import Platform


#: The stable ABI version for Python extensions.
PYTHON_STABLE_ABI = 3

#: The minimum supported Python version.
PYTHON_MIN_VERSION = "3.12"

#: The maximum supported Python version. It is still in development, so its
#: source code is in the `main` branch of CPython.
PYTHON_MAX_VERSION = "3.16"

#: The Python version to build for by default.
PYTHON_DEFAULT_VERSION = "3.14"

#: The oldest Python version that extensions built with the limited API can support.
#: It is also the default.
PYTHON_LIMITED_API_MIN_VERSION = "3.9"

#: The first CPython version that can be built for each platform, if it is not
#: `PYTHON_MIN_VERSION`. For iOS, older ones have another directory layout.
PYTHON_PLATFORM_MIN_VERSIONS = {
    Platform.Android: "3.13",
    Platform.iOS: "3.15"
}

#: The stable ABI tag for Python extensions.
PYTHON_STABLE_ABI_TAG = f"abi{PYTHON_STABLE_ABI}"

def _split_python_version(version: str) -> int:
    return int(version.split(".")[1])

_PY_MIN_VER_MINOR = _split_python_version(PYTHON_MIN_VERSION)
_PY_MAX_VER_MINOR = _split_python_version(PYTHON_MAX_VERSION)

#: Mapping of Python versions to their corresponding 
#: CPython tags for wheel generation.
#: 
#: Supported Python versions range from 3.12 to 3.16 for
#: CPython tags.
CPYTHON_TAG_MAP  = {
    f"{PYTHON_STABLE_ABI}.{minor}": f"cp{PYTHON_STABLE_ABI}{minor}"
    for minor in range(_PY_MIN_VER_MINOR, _PY_MAX_VER_MINOR + 1)
}

#: The same mapping for extensions built with the limited API, which can support
#: older versions than the CPython they are built with.
LIMITED_API_TAG_MAP = {
    f"{PYTHON_STABLE_ABI}.{minor}": f"cp{PYTHON_STABLE_ABI}{minor}"
    for minor in range(_split_python_version(PYTHON_LIMITED_API_MIN_VERSION), _PY_MAX_VER_MINOR + 1)
}

#: The URL to clone the CPython source code repository.
CPYTHON_CLONE_URL = "https://github.com/python/cpython.git"

#: The URL to download the CPython source code archive of a branch.
CPYTHON_ARCHIVE_URL = "https://github.com/python/cpython/archive/refs/heads/%s.zip"