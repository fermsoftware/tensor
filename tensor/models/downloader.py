
import enum


class CPythonDownloadMethod(str, enum.Enum):
    """
    An enumeration of the supported methods for 
    downloading the CPython source code.
    """

    Git = "git"
    Curl = "curl"
    Httpx = "httpx"
