
import enum


class Platform(str, enum.Enum):
    """
    An enumeration of the supported platforms for 
    which extensions can be built.
    """

    All = "all"
    Windows = "Windows"
    Linux = "Linux"
    macOS = "macOS"
    Android = "Android"
    iOS = "iOS"