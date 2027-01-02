""" Tests for building a project for another Linux architecture (linux/cross.py).

    They install packages with the real `sudo` and `apt-get`, and download and
    build CPython, so they only run in their own job in CI.
"""

import os
import shutil
import subprocess
import sys
import unittest

from pathlib import Path

from support import DATA_DIR, TESTS_DIR, ProjectTestCase


SHOW_SETTINGS = ("bash", Path(DATA_DIR, "installer", "show-settings.sh"))

# The `e_machine` field of an ELF file
ELF_ARM64 = b"\xb7\x00"


@unittest.skipUnless(os.environ.get("CI") and os.environ.get("TENSOR_TEST_CROSS"),
                     "Changes the apt settings and builds CPython, only in CI")
class CrossTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        shutil.copytree(DATA_DIR / "example", self.root, dirs_exist_ok=True)

    def tensor(self, *args):
        process = subprocess.run([sys.executable, "-m", "tensor", "--verbose", "1", *args], cwd=self.root,
                                 env={**os.environ, "PYTHONPATH": str(TESTS_DIR.parent)},
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        # The first error can be far from the end, because `make` runs several jobs
        self.assertEqual(process.returncode, 0, process.stdout[-50_000:])
        return process.stdout

    def settings(self):
        output = subprocess.run(SHOW_SETTINGS, check=True, stdout=subprocess.PIPE, text=True).stdout
        # The cross-compiler, which is for this machine, stays installed
        return [line for line in output.splitlines() if not line.endswith((":amd64", ":all"))]

    def assertArm64(self, pattern):
        paths = list(self.root.glob(pattern))
        self.assertEqual(len(paths), 1, paths)
        self.assertEqual(paths[0].read_bytes()[18:20], ELF_ARM64)

    def test_arm64(self):
        settings = self.settings()

        output = self.tensor("Linux", "build", "--arch", "arm64")
        self.assertIn("The original apt settings were restored.", output)
        self.assertEqual(self.settings(), settings)
        self.assertArm64(".extensions/Linux/aarch64-linux-gnu/extensions/example/_core.*.so")
        self.assertArm64(".extensions/Linux/aarch64-linux-gnu/extensions/example/_text.*.so")
        # Missing if CPython was built without the libraries
        self.assertArm64("cross-build/Linux/aarch64-linux-gnu/lib/python3.14/lib-dynload/_ctypes.*.so")

        self.tensor("Linux", "package", "--arch", "arm64")
        self.assertEqual([path.name for path in self.root.glob("wheelhouse/*.whl")],
                         # The C++ runtime of `_text` needs more than manylinux_2_17
                         ["example-1.0-cp314-cp314-manylinux_2_24_aarch64.whl"])

        # CPython is built, so nothing is installed again
        self.assertNotIn("apt settings", self.tensor("Linux", "build", "--arch", "arm64"))
        self.assertIn("nothing to restore", self.tensor("Linux", "apt-restore"))


if __name__ == "__main__":
    unittest.main()
