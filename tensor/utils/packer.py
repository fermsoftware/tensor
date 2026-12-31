from __future__ import annotations

from pathlib import Path, PurePosixPath
from tarfile import TarFile
from zipfile import ZipFile
from typing import TYPE_CHECKING

from packaging.utils import canonicalize_name
from wheel.wheelfile import WheelFile

from ..models import PackageFormat, Platform, ProjectConfig
if TYPE_CHECKING:
    from ..platforms import PlatformBase

from ..configs import (
    WHEELHOUSE_DIR,
    ZIP_DIST_DIR,
    TARBALL_DIST_DIR
)

from .logger import logger
from .metadata import find_license_files, license_dest, make_entry_points, make_metadata
from .path import ensure_dir, join_path


class Packer:
    """
    A :class:`Packer` object packages the built extension modules together with
    the other files of the project.
    """

    #: A mapping of package formats to their corresponding destination directories.
    _package_dest_map = {
        PackageFormat.Wheel: WHEELHOUSE_DIR,
        PackageFormat.Zip: ZIP_DIST_DIR,
        PackageFormat.Tar: TARBALL_DIST_DIR
    }

    #: A mapping of package formats to their file suffixes.
    _package_suffix_map = {
        PackageFormat.Wheel: ".whl",
        PackageFormat.Zip: ".zip",
        PackageFormat.Tar: ".tar.gz"
    }

    def __init__(self, platform: PlatformBase, project: ProjectConfig, format: PackageFormat = PackageFormat.Wheel,
                 package_dest: Path | None = None, *, manylinux: str | None = None):
        """
        Initializes a :class:`Packer` instance.

        :param platform:
            The platform for which the C extension is being packaged.
        :param project:
            The project to package.
        :param format:
            The format of the package to be created (e.g., Wheel, Zip, Tar).
        :param package_dest:
            The destination directory where the package will be created. If not provided, 
            a default directory will be used based on the package format.
        :param manylinux:
            The Linux standard to use in the package tag. Required for Linux.

        :raise RuntimeError:
            If no extension modules were built.
        :raise ValueError:
            If `manylinux` is missing for Linux.
        """

        self.platform = platform
        self.project = project
        self.format = format

        self.extension_dir = platform.extension_dir("extensions")
        self.extension_files = platform.find_extensions(project)

        if not self.extension_files:
            raise RuntimeError(
                "No built extension modules were found for %s (%s). Run the 'build' command first." % (platform.name.value, platform.arch.value)
            )

        self.wheel_tag = platform.wheel_tag

        if platform.name == Platform.Linux:
            if manylinux is None:
                raise ValueError(
                    "The 'manylinux' option is required for Linux platforms."
                )
            self.wheel_tag = self.wheel_tag.format(manylinux=manylinux)

        #: The name and version, as used in the names of the package and its
        #: `.dist-info` directory.
        self.release = "%s-%s" % (canonicalize_name(project.name).replace("-", "_"), project.version)

        package_dest = package_dest or self._package_dest_map[format]

        #: Ensure that the destination directory exists, creating it if necessary.
        ensure_dir(package_dest)

        self.package_dest = Path(package_dest, f"{self.release}-{self.wheel_tag}{self._package_suffix_map[format]}")

        #: A set to keep track of written files to avoid duplicates.
        self._written = set()

    def _write_wheel_metadata(self, whl: WheelFile) -> None:
        """
        Write the `.dist-info` files of the wheel.

        :param whl:
            The :class:`WheelFile` instance to write to.
        """

        dist_info = f"{self.release}.dist-info"

        wheel = ("Wheel-Version: 1.0\n"
                 "Generator: tensor\n"
                 "Root-Is-Purelib: false\n"
                 f"Tag: {self.wheel_tag}\n")

        for name, content in [("METADATA", make_metadata(self.project)),
                              ("WHEEL", wheel),
                              ("entry_points.txt", make_entry_points(self.project))]:
            if not content:
                continue
            path = f"{dist_info}/{name}"
            whl.writestr(path, content)
            logger.success(f"Added {path}")

        for license_file in find_license_files(self.project):
            path = f"{dist_info}/licenses/{license_dest(license_file)}"
            whl.write(self.project.root.joinpath(license_file), path)
            logger.success(f"Added {path}")

    def _write(self, ref: TarFile | ZipFile | WheelFile) -> None:
        """
        Write the package files, extension modules and package data.

        :param ref:
            The archive to write to.
        """

        project = self.project

        #: The `add` method is available for `TarFile` but not for `ZipFile` 
        #: or `WheelFile`.
        _writer = ref.add if hasattr(ref, "add") else ref.write

        def _write_file(path: Path, arcname: PurePosixPath) -> None:
            name = str(arcname)
            if name in self._written:
                return
            _writer(path, name)
            self._written.add(name)
            logger.success(f"Added {name}")

        def _write_dir(directory: Path, arcname: PurePosixPath, exclude: set[Path]) -> None:
            for path in sorted(directory.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts and path not in exclude:
                    _write_file(path, arcname.joinpath(path.relative_to(directory).as_posix()))

        with logger.section("Adding Python package files"):
            if project.package_dir is not None:
                sources = {join_path(project.root, source)
                           for config in (project.shared, *project.extensions)
                           for source in config.sources}
                #: Hidden files, such as `.env`, can contain secrets. A project that needs
                #: one lists it in `package-data`.
                hidden = {path for path in project.package_dir.rglob("*")
                          if any(part.startswith(".") for part in path.relative_to(project.package_dir).parts)}
                _write_dir(project.package_dir, PurePosixPath(*project.package.split(".")), sources | hidden)

        with logger.section("Adding extension modules"):
            for path in self.extension_files:
                _write_file(path, PurePosixPath(path.relative_to(self.extension_dir).as_posix()))

        with logger.section("Adding package data"):
            for path, dest in project.package_data:
                if path.is_dir():
                    _write_dir(path, PurePosixPath(dest), set())
                else:
                    _write_file(path, PurePosixPath(dest))

    def _wheel(self) -> None:
        """Write the package as a Wheel file."""

        with WheelFile(self.package_dest, "w") as whl:
            self._write_wheel_metadata(whl)
            self._write(whl)

    def _zipfile(self) -> None:
        """Write the package as a Zip file."""

        with ZipFile(self.package_dest, "w") as zipf:
            self._write(zipf)

    def _tarball(self) -> None:
        """Write the package as a Tarball file."""

        with TarFile.open(self.package_dest, "w:gz") as tar:
            self._write(tar)

    def pack(self) -> None:
        """
        Create the package in the selected format.
        """

        if self.format == PackageFormat.Wheel:
            self._wheel()
        elif self.format == PackageFormat.Zip:
            self._zipfile()
        elif self.format == PackageFormat.Tar:
            self._tarball()
