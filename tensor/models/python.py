
import sys

from ..configs import LIMITED_API_TAG_MAP, PYTHON_STABLE_ABI_TAG


class PythonConfig:
    """
    A :class:`PythonConfig` instance represents the configuration of Python.
    """

    def __init__(self, *, py_limited_api: str | None = None):
        """
        Initializes a :class:`PythonConfig` instance.

        :param py_limited_api:
            The oldest Python version that the C extension supports, or `None`
            if it is not built with the limited API.
        :param build_dir:
            The directory where the host Python interpreter are stored.
        """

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
        Returns the CPython tag of the version that the C extension is built for.
        """

        from ..python.utils import get_cpython_tag

        #: Stable ABI builds support this version and later.
        if self.py_limited_api:
            return LIMITED_API_TAG_MAP[self.py_limited_api]
        return get_cpython_tag(self.version)

    @property
    def soabi_tag(self) -> str:
        """
        Returns the `SOABI` tag for the host Python interpreter.
        """

        return PYTHON_STABLE_ABI_TAG if self.py_limited_api else self.cpython_tag