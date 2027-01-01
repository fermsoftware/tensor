
import enum


class ArgCommand(str, enum.Enum):
    """
    An enumeration of the supported command-line arguments that can be used 
    to build, clean, package and test extensions, and to restore the apt
    settings after an interrupted build for Linux.
    """

    Build = "build"
    Clean = "clean"
    Package = "package"
    Test = "test"
    AptRestore = "apt-restore"