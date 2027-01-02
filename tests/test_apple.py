""" Tests for building a project for macOS and iOS (apple/).

    They download and build CPython, so they only run on macOS in CI.
"""

import os
import shutil
import subprocess
import sys
import unittest

from support import DATA_DIR, TESTS_DIR, ProjectTestCase


@unittest.skipUnless(sys.platform == "darwin" and os.environ.get("CI"), "Builds CPython, only on macOS in CI")
class AppleTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        shutil.copytree(DATA_DIR / "example", self.root, dirs_exist_ok=True)

    def tensor(self, *args):
        process = subprocess.run([sys.executable, "-m", "tensor", "--verbose", "1", *args], cwd=self.root,
                                 env={**os.environ, "PYTHONPATH": str(TESTS_DIR.parent)},
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        # The first error can be far from the end, because `make` runs several jobs
        self.assertEqual(process.returncode, 0, process.stdout[-50_000:])

    def wheels(self):
        return [path.name for path in self.root.glob("wheelhouse/*.whl")]

    def test_macos(self):
        self.tensor("macOS", "build", "--arch", "arm64")
        self.tensor("macOS", "test", "--arch", "arm64")
        self.tensor("macOS", "package", "--arch", "arm64")
        self.assertEqual(self.wheels(), ["example-1.0-cp314-cp314-macosx_11_0_arm64.whl"])

    def test_macos_inplace(self):
        self.tensor("macOS", "build", "--python-inplace")
        self.tensor("macOS", "test", "--arch", "arm64")
        self.tensor("macOS", "package", "--arch", "arm64")
        self.assertEqual(self.wheels(), ["example-1.0-cp314-cp314-macosx_11_0_arm64.whl"])
        self.assertFalse(self.root.joinpath(".cpython").exists())

    def test_macos_backend(self):
        self.root.joinpath("pyproject.toml").open("a").write('\n[build-system]\nrequires = []\nbuild-backend = "tensor.backend"\n')
        process = subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-build-isolation", "-w", "wheelhouse", "."],
                                 cwd=self.root, env={**os.environ, "PYTHONPATH": str(TESTS_DIR.parent)},
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        self.assertEqual(process.returncode, 0, process.stdout)
        self.assertEqual(self.wheels(), ["example-1.0-cp314-cp314-macosx_11_0_arm64.whl"])

    def test_macos_editable(self):
        self.root.joinpath("pyproject.toml").open("a").write('\n[build-system]\nrequires = []\nbuild-backend = "tensor.backend"\n')
        python = self.install_editable(self.root)
        code = "import example; print(example.add(2, 3), example.repeat('ab', 2), example.__file__)"
        output = subprocess.check_output([python, "-P", "-c", code], text=True)
        self.assertEqual(output.strip(), f"5 abab {self.root / 'example/__init__.py'}")

    def test_ios(self):
        # The extension cannot be imported on macOS
        self.tensor("iOS", "build", "--arch", "arm64")
        self.tensor("iOS", "package", "--arch", "arm64")
        self.assertEqual(self.wheels(), ["example-1.0-cp315-cp315-ios_13_0_arm64_iphoneos.whl"])


if __name__ == "__main__":
    unittest.main()
