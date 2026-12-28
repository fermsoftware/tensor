
import enum


class PackageFormat(str, enum.Enum):
    """
    An enumeration of the supported package formats 
    for Python extensions.
    """

    Wheel = "wheel"
    Tar = "tar"
    Zip = "zip"