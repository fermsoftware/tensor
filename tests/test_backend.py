""" Tests for the build backend (backend.py). """

import email
import os
import shutil
import subprocess
import sys
import tarfile
import unittest

from support import DATA_DIR, TESTS_DIR, ProjectTestCase
from tensor.python import get_inplace_version


class BackendTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        self.project = self.root.joinpath("project")
        shutil.copytree(DATA_DIR / "example", self.project)
        with self.project.joinpath("pyproject.toml").open("a", encoding="utf-8") as file:
            file.write('\n[build-system]\nrequires = []\nbuild-backend = "tensor.backend"\n')
        core = self.project.joinpath("src/core.c")
        core.write_text('#include "core.h"\n' + core.read_text(encoding="utf-8"), encoding="utf-8")
        self.write("project/src/core.h")

    def run_python(self, *args, cwd=None):
        return subprocess.run([sys.executable, *args], cwd=cwd or self.project,
                              env={**os.environ, "PYTHONPATH": str(TESTS_DIR.parent)},
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.project, check=True, capture_output=True)

    def sdist(self):
        return self.run_python("-P", "-c", "from tensor.backend import build_sdist; print(build_sdist('../dist'))")

    def wheel(self, source):
        process = self.run_python("-m", "pip", "wheel", "-v", "--no-build-isolation", "--no-deps", "--no-index",
                                  "-w", str(self.root / "wheels"), str(source))
        self.assertEqual(process.returncode, 0, process.stdout)
        self.assertEqual(process.stdout.count("Building Python C extensions"), 1, process.stdout)
        wheel, = self.root.glob("wheels/*.whl")
        return wheel

    def test_sdist(self):
        process = self.sdist()
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("git add", process.stdout)

        self.write("project/old.txt")
        self.git("init")
        self.git("add", ".")
        self.write("project/.env", "SECRET=1")
        self.project.joinpath("old.txt").unlink()
        process = self.sdist()
        self.assertEqual(process.returncode, 0, process.stdout)
        self.assertEqual(process.stdout.splitlines()[-1], "example-1.0.tar.gz")

        with tarfile.open(self.root / "dist/example-1.0.tar.gz") as tar:
            self.assertEqual(sorted(tar.getnames()), [f"example-1.0/{name}" for name in (
                "PKG-INFO", "example/__init__.py", "pyproject.toml", "src/core.c", "src/core.h", "src/text.cpp")])
            metadata = email.message_from_binary_file(tar.extractfile("example-1.0/PKG-INFO"))
            self.assertEqual((metadata["Name"], metadata["Version"]), ("example", "1.0"))
            # The name of the user
            self.assertEqual({(info.uid, info.uname, info.gname) for info in tar}, {(0, "", "")})

    def test_wheel(self):
        self.require_compiler()
        # Must not replace a module that tensor uses
        self.write("project/packaging.py", "raise ImportError")
        # Built for another Python version
        suffix = ".pyd" if sys.platform == "win32" else ".so"
        host = "*/*/extensions/example"
        tag = "cp" + get_inplace_version().replace(".", "")

        wheel = self.wheel(self.project)
        self.assertTrue(wheel.name.startswith(f"example-1.0-{tag}-{tag}-"))
        built, = self.project.glob(f".extensions/{host}")
        built.joinpath(f"_core.other{suffix}").touch()
        wheel.unlink()

        wheel = self.wheel(self.project)
        target = self.root / "target"
        shutil.unpack_archive(wheel, target, "zip")
        self.assertEqual(len(list(target.glob(f"example/_core*{suffix}"))), 1)
        code = "from example import _core, _text; print(_core.add(2, 3), _text.repeat('ab', 2))"
        process = self.run_python("-c", code, cwd=target)
        self.assertEqual(process.stdout.strip(), "5 abab")
        wheel.unlink()

        # From the source distribution, outside of a Git repository
        self.git("init")
        self.git("add", ".")
        process = self.sdist()
        self.assertEqual(process.returncode, 0, process.stdout)
        self.assertTrue(self.wheel(self.root / "dist/example-1.0.tar.gz").name.startswith(f"example-1.0-{tag}-"))


if __name__ == "__main__":
    unittest.main()
