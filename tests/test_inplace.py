""" Tests for building with the installed Python (python/inplace.py). """

import json
import os
import shutil
import subprocess
import sys
import unittest

from unittest.mock import patch

from support import DATA_DIR, TESTS_DIR, WINDOWS, ProjectTestCase
from tensor.compilers.msvc import find_msvc_compiler
from tensor.models import Arch, Platform
from tensor.platforms import get_platform
from tensor.python import check_inplace_python, get_inplace_arch, get_inplace_version


class InplaceTest(ProjectTestCase):

    def test_arch(self):
        def arch(platform, machine="x86_64"):
            with (patch("tensor.python.inplace.sysconfig.get_platform", return_value=platform),
                  patch("platform.machine", return_value=machine)):
                return get_inplace_arch()

        self.assertEqual(arch("win-amd64"), Arch.x86_64)
        self.assertEqual(arch("win-arm64"), Arch.arm64)
        # Not the architecture of the machine
        self.assertEqual(arch("win32", "AMD64"), Arch.x86)
        self.assertEqual(arch("linux-x86_64"), Arch.x86_64)
        self.assertEqual(arch("linux-aarch64"), Arch.arm64)
        self.assertEqual(arch("linux-armv7l"), Arch.armv7a)
        self.assertEqual(arch("macosx-11.0-arm64"), Arch.arm64)
        # Contains both
        self.assertEqual(arch("macosx-10.15-universal2", "arm64"), Arch.arm64)
        self.assertEqual(arch("macosx-10.15-universal2", "x86_64"), Arch.x86_64)

    def test_check(self):
        def check(version="3.14", gil_disabled=0):
            with (patch("tensor.python.inplace.get_inplace_version", return_value=version),
                  patch("tensor.python.inplace.get_inplace_library_dir", return_value=self.root),
                  patch("tensor.python.inplace.sysconfig.get_path", return_value=str(self.root)),
                  patch("tensor.python.inplace.sysconfig.get_config_var", return_value=gil_disabled)):
                check_inplace_python()

        self.assertRaisesRegex(ValueError, "Python.h' does not exist.*python3.14-dev", check)
        self.write("Python.h")
        if WINDOWS:
            self.assertRaisesRegex(ValueError, r"python3\d+\.lib' does not exist", check)
            self.write("python%d%d.lib" % sys.version_info[:2])
        check()

        self.assertRaisesRegex(ValueError, "Python 3.17 is not supported", check, "3.17")
        self.assertRaisesRegex(ValueError, "free-threaded", check, gil_disabled=1)

    @unittest.skipUnless(sys.platform in ("win32", "linux"), "test_apple.py builds for macOS")
    def test_commands(self):
        try:
            check_inplace_python()
        except ValueError as error:
            self.skipTest(str(error))
        platform, arch = "Windows" if WINDOWS else "Linux", get_inplace_arch()
        if WINDOWS:
            compiler = find_msvc_compiler(arch)
        else:
            compiler = shutil.which(get_platform(Platform.Linux, arch).compiler.executable)
        if compiler is None:
            self.skipTest("No compiler is installed")

        shutil.copytree(DATA_DIR / "example", self.root, dirs_exist_ok=True)

        def tensor(*args):
            process = subprocess.run([sys.executable, "-m", "tensor", *args], cwd=self.root,
                                     env={**os.environ, "PYTHONPATH": str(TESTS_DIR.parent)},
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            self.assertEqual(process.returncode, 0, process.stdout)

        def wheel(*args):
            shutil.rmtree(self.root.joinpath("wheelhouse"), ignore_errors=True)
            tensor(platform, "build", "--python-inplace", *args)
            tensor(platform, "test")
            tensor(platform, "package", "--arch", arch.value)
            name, = [path.name for path in self.root.glob("wheelhouse/*.whl")]
            return name

        tag = "cp" + get_inplace_version().replace(".", "")
        self.assertTrue(wheel().startswith(f"example-1.0-{tag}-{tag}-"))
        self.assertTrue(wheel("--py-limited-api").startswith("example-1.0-cp39-abi3-"))
        # Nothing was downloaded, and nothing looks like it was
        self.assertFalse(self.root.joinpath(".cpython").exists())
        self.assertFalse(self.root.joinpath("cross-build").exists())

        manifest, = self.root.glob(".extensions/*/*/manifest.json")
        self.assertEqual(json.loads(manifest.read_text(encoding="utf-8"))["python"]["executable"], sys.executable)

        # `--clean` keeps the CPython of the other builds
        other = self.write("cross-build/Linux/x86_64-linux-gnu/python")
        stale = manifest.with_name("stale.txt")
        stale.touch()
        tensor("--clean", platform, "build", "--python-inplace")
        self.assertFalse(stale.exists())
        self.assertTrue(other.exists())

        tensor(platform, "clean")
        self.assertFalse(manifest.parent.exists())


if __name__ == "__main__":
    unittest.main()
