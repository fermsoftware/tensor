
import enum


class ArgCommand(str, enum.Enum):
    """
    An enumeration of the supported command-line arguments that can be used 
    to build, clean, package and test extensions.
    """

    Build = "build"
    Clean = "clean"
    Package = "package"
    Test = "test"