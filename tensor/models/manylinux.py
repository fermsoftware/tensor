
import enum


class Manylinux(str, enum.Enum):
    """
    An enumeration of the supported manylinux standards for 
    which extensions can be built.
    """

    # Legacy PEP 571 / PEP 599 standards (named by year)
    Manylinux2010 = "manylinux2010"  # glibc 2.12 (Deprecated/EOL)
    Manylinux2014 = "manylinux2014"  # glibc 2.17

    # Modern PEP 600 standards (named by glibc version)
    Manylinux_2_5 = "manylinux_2_5"  # CentOS 5 baseline (Deprecated/EOL)
    Manylinux_2_8 = "manylinux_2_8"  # CentOS 6 baseline (Deprecated/EOL)
    Manylinux_2_12 = "manylinux_2_12"  # CentOS 6 baseline (Deprecated/EOL)
    Manylinux_2_17 = "manylinux_2_17"  # CentOS 7 baseline
    Manylinux_2_24 = "manylinux_2_24"  # Debian 9 baseline
    Manylinux_2_28 = "manylinux_2_28"  # AlmaLinux 8 / Ubuntu 20.04 baseline
    Manylinux_2_31 = "manylinux_2_31"  # Ubuntu 20.04 LTS baseline
    Manylinux_2_35 = "manylinux_2_35"  # Ubuntu 22.04 LTS baseline