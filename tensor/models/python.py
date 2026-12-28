
import sys

from ..configs import (
    PYTHON_MIN_VERSION,
    PYTHON_MAX_VERSION,
    PYTHON_STABLE_ABI_TAG
)


class PythonConfig:
    """
    A :class:`PythonConfig` instance represents the configuration of Python.
    """

    def __init__(self, py_min_version: str = PYTHON_MIN_VERSION, py_max_version: str = PYTHON_MAX_VERSION, *,
                 py_limited_api: bool = False):
        """
        Initializes a :class:`PythonConfig` instance.

        :param py_min_version:
            The minimum Python version supported by the C extension.
        :param py_max_version:
            The maximum Python version supported by the C extension.
        :param py_limited_api:
            Whether the C extension is built with the limited API.
        :param build_dir:
            The directory where the host Python interpreter are stored.
        """

        self.py_min_version = py_min_version
        self.py_max_version = py_max_version
        self.py_limited_api = py_limited_api

    @property
    def version(self):
        """
        Returns the version of the host Python interpreter.
        """

        from ..python.utils import get_python_host_version

        return get_python_host_version()

    @property
    def cpython_tag(self) -> str:
        """
        Returns the CPython tag for the host Python interpreter.
        """

        from ..python.utils import get_cpython_tag

        if self.py_limited_api:
            #: Stable ABI builds use the minimum supported Python version
            #: to generate the CPython compatibility tag.
            return get_cpython_tag(self.py_min_version)

        return get_cpython_tag(self.version)

    @property
    def soabi_tag(self) -> str:
        """
        Returns the `SOABI` tag for the host Python interpreter.
        """

        return PYTHON_STABLE_ABI_TAG if self.py_limited_api else self.cpython_tag