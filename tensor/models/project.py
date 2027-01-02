from dataclasses import dataclass, field
from pathlib import Path

from packaging.utils import canonicalize_name

from .arch import Arch


@dataclass(frozen=True, slots=True)
class ExtensionConfig:
    """
    An :class:`ExtensionConfig` object represents the build settings of one
    extension module, or the settings shared by all of them.
    """

    #: The dotted name of the extension module, or an empty string for the
    #: shared settings.
    name: str

    #: The source files, relative to the project root.
    sources: list[Path]

    #: The directories to search for header files.
    include_dirs: list[str] = field(default_factory=list)

    #: The preprocessor macros to define, such as `NAME` or `NAME=VALUE`.
    define_macros: list[str] = field(default_factory=list)

    #: The libraries to link against.
    libraries: list[str] = field(default_factory=list)

    #: The directories to search for library files.
    library_dirs: list[str] = field(default_factory=list)


class ProjectConfig:
    """
    A :class:`ProjectConfig` object represents the user's project, as described
    by its `pyproject.toml`.

    This is not a dataclass, because `dataclasses.asdict` would turn it into a
    dictionary when the build options are converted.
    """

    def __init__(self, root: Path, name: str, version: str, package: str, *, package_dir: Path | None,
                 package_data: list[tuple[Path, str]], shared: ExtensionConfig,
                 extensions: list[ExtensionConfig], cxx_std: str, archs: list[Arch],
                 metadata: dict[str, object]) -> None:
        #: The directory containing `pyproject.toml`.
        self.root = root

        #: The distribution name, such as `my-package`.
        self.name = name

        #: The normalized version of the project.
        self.version = version

        #: The import name of the package, such as `my_package`.
        self.package = package

        #: The directory containing the Python files of the package.
        self.package_dir = package_dir

        #: Additional files or directories, with their paths in the package.
        self.package_data = package_data

        #: The settings shared by all extension modules.
        self.shared = shared

        #: The extension modules.
        self.extensions = extensions

        #: The C++ standard of the C++ source files, such as `c++17`.
        self.cxx_std = cxx_std

        #: The architectures to build and package by default. All of them if empty.
        self.archs = archs

        #: The `[project]` table.
        self.metadata = metadata

    @property
    def release(self) -> str:
        """The name and version, as used in the file names of packages."""

        return "%s-%s" % (canonicalize_name(self.name).replace("-", "_"), self.version)

    def select(self, names: list[str] | None = None) -> list[str]:
        """
        Resolves the names given on the command line to extension modules.

        :param names:
            Full names such as `my_package._core`, or only the last part. If
            omitted, all extension modules are selected.

        :return:
            The full names of the selected extension modules.

        :raise ValueError:
            If a name does not match any extension module.
        """

        available = [extension.name for extension in self.extensions]
        if names is None:
            return available

        for name in names:
            if not any(name in (full, full.rpartition(".")[2]) for full in available):
                raise ValueError(
                    "The module '%s' does not exist. Choose from: %s." % (name, ", ".join(available))
                )

        return [full for full in available if full in names or full.rpartition(".")[2] in names]
