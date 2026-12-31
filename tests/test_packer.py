""" Tests for creating packages (utils/packer.py). """

import subprocess
import sys
import tarfile
import unittest
import zipfile

from types import SimpleNamespace
from unittest.mock import patch

from support import ProjectTestCase
from tensor.models import Arch, PackageFormat, Platform
from tensor.platforms import PlatformBase
from tensor.utils import Packer, load_project


class PackerTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        for name in ("src/pkg/__init__.py", "src/pkg/py.typed", "src/pkg/sub/__init__.py", "src/pkg/core.c",
                     "src/pkg/__pycache__/a.pyc", "data/a.json", "data/sub/b.json", "extra.txt", "LICENSE"):
            self.write(name)
        self.project = self.load("""
            [project]
            name = "My.Pkg"
            version = "1.0"
            scripts = { cmd = "pkg:main" }
            [tool.tensor]
            package = "pkg"
            [tool.tensor.package-data]
            "data" = "pkg/data"
            "extra.txt" = "pkg/renamed.txt"
            [[tool.tensor.extensions]]
            name = "pkg._core"
            sources = ["src/pkg/core.c"]
            [[tool.tensor.extensions]]
            name = "pkg.sub._util"
            sources = ["src/pkg/core.c"]
        """)

        # Only what the packer uses, so no compiler or CPython build is needed.
        self.platform = SimpleNamespace(name=Platform.Windows, arch=Arch.x86_64, wheel_tag="cp313-cp313-win_amd64",
                                        extension_dir=lambda *parts: self.root.joinpath("build", *parts))
        self.platform.find_extensions = lambda project: PlatformBase.find_extensions(self.platform, project)

    def build(self, *names):
        for name in names:
            self.write(f"build/extensions/pkg/{name}")

    def pack(self, format=PackageFormat.Wheel, **kwargs):
        packer = Packer(self.platform, self.project, format, self.root.joinpath("dist"), **kwargs)
        with patch("tensor.utils.logger.Logger.write"):
            packer.pack()
        return packer.package_dest

    def test_find_extensions(self):
        def find():
            return [path.name for path in self.platform.find_extensions(self.project)]

        self.assertEqual(find(), [])

        self.build("_core.cp313-win_amd64.pyd", "sub/_util.cpython-313-x86_64-linux-gnu.so")
        self.assertEqual(find(), ["_core.cp313-win_amd64.pyd", "_util.cpython-313-x86_64-linux-gnu.so"])
        self.build("_core.pyd", "_core.abi3.so")
        self.assertEqual(find(), ["_core.abi3.so", "_core.cp313-win_amd64.pyd", "_core.pyd",
                                  "_util.cpython-313-x86_64-linux-gnu.so"])

        # Not extension modules of the project
        self.build("_core.lib", "_core.exp", "_core.command", "_removed.pyd", "_util.pyd", "sub/_core.pyd")
        self.assertEqual(len(find()), 4)

    def test_contents(self):
        self.build("_core.pyd", "_core.lib", "sub/_util.pyd")
        expected = [
            "pkg/__init__.py",
            "pkg/_core.pyd",
            "pkg/data/a.json",
            "pkg/data/sub/b.json",
            "pkg/py.typed",
            "pkg/renamed.txt",
            "pkg/sub/__init__.py",
            "pkg/sub/_util.pyd",
        ]

        with zipfile.ZipFile(self.pack(PackageFormat.Zip)) as archive:
            self.assertEqual(sorted(archive.namelist()), expected)
        with tarfile.open(self.pack(PackageFormat.Tar), "r:gz") as archive:
            self.assertEqual(sorted(archive.getnames()), expected)
        with zipfile.ZipFile(self.pack(PackageFormat.Wheel)) as archive:
            self.assertEqual(sorted(archive.namelist()), [
                "my_pkg-1.0.dist-info/METADATA",
                "my_pkg-1.0.dist-info/RECORD",
                "my_pkg-1.0.dist-info/WHEEL",
                "my_pkg-1.0.dist-info/entry_points.txt",
                "my_pkg-1.0.dist-info/licenses/LICENSE",
                *expected,
            ])
            self.assertEqual(archive.read("my_pkg-1.0.dist-info/WHEEL").decode(),
                             "Wheel-Version: 1.0\nGenerator: tensor\nRoot-Is-Purelib: false\n"
                             "Tag: cp313-cp313-win_amd64\n")

    def test_hidden_files(self):
        for name in ("src/pkg/.env", "src/pkg/sub/.env", "src/pkg/.cache/a.txt", "data/.keep"):
            self.write(name)
        self.build("_core.pyd")

        with zipfile.ZipFile(self.pack(PackageFormat.Zip)) as archive:
            hidden = [name for name in archive.namelist() if "/." in name]
        # The project lists `data` in `package-data`
        self.assertEqual(hidden, ["pkg/data/.keep"])

    def test_parent_directory(self):
        # The files are outside of the directory containing pyproject.toml.
        path = self.write("packages/python/pyproject.toml", """
            [project]
            name = "pkg"
            version = "1.0"
            license-files = ["../../LICENSE"]
            [tool.tensor]
            package = "pkg"
            package-dir = "../../src/pkg"
            [tool.tensor.package-data]
            "../../data" = "pkg/data"
            [[tool.tensor.extensions]]
            name = "pkg._core"
            sources = ["../../src/pkg/*.c"]
        """)
        self.project = load_project(path, Platform.Windows)
        self.build("_core.pyd")

        with zipfile.ZipFile(self.pack()) as archive:
            self.assertEqual(sorted(archive.namelist()), [
                "pkg-1.0.dist-info/METADATA",
                "pkg-1.0.dist-info/RECORD",
                "pkg-1.0.dist-info/WHEEL",
                "pkg-1.0.dist-info/licenses/LICENSE",
                "pkg/__init__.py",
                "pkg/_core.pyd",
                "pkg/data/a.json",
                "pkg/data/sub/b.json",
                "pkg/py.typed",
                "pkg/sub/__init__.py",
            ])

    def test_twine(self):
        # The field names in the text must stay as they are.
        readme = "# My package\n\nmetadata-version: 2.4\n"
        self.write("README.md", readme)
        self.project.metadata["readme"] = "README.md"
        self.build("_core.pyd")
        wheel = self.pack()

        process = subprocess.run([sys.executable, "-m", "twine", "check", "--strict", str(wheel)],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        self.assertEqual(process.returncode, 0, process.stdout)

        with zipfile.ZipFile(wheel) as archive:
            metadata = archive.read("my_pkg-1.0.dist-info/METADATA").decode()
        self.assertTrue(metadata.startswith("Metadata-Version: 2.4\n"), metadata)
        self.assertTrue(metadata.endswith("\n\n" + readme), metadata)

    def test_file_name(self):
        self.build("_core.pyd")

        self.assertEqual(self.pack(PackageFormat.Wheel).name, "my_pkg-1.0-cp313-cp313-win_amd64.whl")
        self.assertEqual(self.pack(PackageFormat.Zip).name, "my_pkg-1.0-cp313-cp313-win_amd64.zip")
        self.assertEqual(self.pack(PackageFormat.Tar).name, "my_pkg-1.0-cp313-cp313-win_amd64.tar.gz")

        self.platform.name = Platform.Linux
        self.platform.wheel_tag = "cp313-cp313-{manylinux}_x86_64"
        self.assertEqual(self.pack(manylinux="manylinux_2_28").name,
                         "my_pkg-1.0-cp313-cp313-manylinux_2_28_x86_64.whl")
        self.assertRaisesRegex(ValueError, "'manylinux' option is required", self.pack)

    def test_nothing_built(self):
        self.assertRaisesRegex(RuntimeError, "Run the 'build' command first", self.pack)

        # Files of other modules do not count
        self.build("_removed.pyd", "_core.lib")
        self.assertRaisesRegex(RuntimeError, "Run the 'build' command first", self.pack)
        self.assertFalse(self.root.joinpath("dist").exists())


if __name__ == "__main__":
    unittest.main()
