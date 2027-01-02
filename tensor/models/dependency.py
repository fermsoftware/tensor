
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Dependency:
    #: The name of the dependency.
    name: str

    #: The version of the dependency.
    version: str

    #: The revision of the dependency.
    revision: int

    #: The SHA-256 of the archive for each host, as named by `make_dep_host`.
    sha256: dict[str, str]

    @property
    def release(self) -> str:
        return f"{self.name}-{self.version}-{self.revision}"

    def tarball(self, host: str) -> str:
        return f"{self.name.lower()}-{self.version}-{self.revision}-{host}.tar.gz"


class WindowsDependency(Dependency):
    """Just like a regular :class:`Dependency`, but for Windows."""


class LinuxDependency(Dependency):
    """Just like a regular :class:`Dependency`, but for Linux."""


class MacOSDependency(Dependency):
    """Just like a regular :class:`Dependency`, but for macOS."""


class AndroidDependency(Dependency):
    """Just like a regular :class:`Dependency`, but for Android."""


class IOSDependency(Dependency):
    """Just like a regular :class:`Dependency`, but for iOS."""


class AppleDependency(Dependency):
    """Just like a regular :class:`Dependency`, but for Apple platforms (macOS and iOS)."""