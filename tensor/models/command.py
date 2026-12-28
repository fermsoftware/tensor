
import enum


class ArgCommand(str, enum.Enum):
    """
    An enumeration of the supported command-line arguments that can be used 
    to build, clean, configure, package, test, and manage the environment.
    """

    Build = "build"
    Clean = "clean"
    Configure = "configure"
    Package = "package"
    Test = "test"
    CI = "ci"
    Env = "env"