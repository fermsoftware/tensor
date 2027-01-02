""" Tests for the build backend (backend.py). """

import email
import os
import shutil
import subprocess
import sys
import tarfile
import unittest

from pathlib import Path
from unittest.mock import patch

from wheel.wheelfile import WheelFile

from support import DATA_DIR, TESTS_DIR, ProjectTestCase
from tensor import backend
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

    def test_editable(self):
        self.require_compiler()
        python = self.install_editable(self.project)
        site_packages, = (path.parent for path in self.root.glob("venv/**/_editable_example.pth"))

        def run(code):
            return subprocess.run([python, "-c", code], cwd=self.root, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.splitlines()

        code = "import example; print(example.add(2, 3), example.repeat('ab', 2), example.__file__, example._core.__file__, sep='\\n')"
        result, text, package, core = run(code)
        self.assertEqual((result, text), ("5", "abab"))
        self.assertEqual(Path(package), self.project / "example/__init__.py")
        self.assertEqual(Path(core).parent, site_packages / "example")
        self.assertEqual(run("from importlib.metadata import version; print(version('example'))"), ["1.0"])

        # Changes are seen, and the build directory is not needed
        self.write("project/example/new.py", "VALUE = 7")
        shutil.rmtree(self.project / ".extensions")
        self.assertEqual(run("import example.new; print(example.new.VALUE, example.add(1, 1))"), ["7 2"])

        # Nothing is left after uninstalling
        subprocess.run([sys.executable, "-m", "pip", "--python", python, "uninstall", "-y", "example"],
                       check=True, capture_output=True)
        self.assertEqual(list(site_packages.glob("*example*")), [])
        self.assertIn("ModuleNotFoundError", run("import example")[-1])

    def make_editable(self, files):
        """Creates an editable wheel from a fake wheel and returns the directory with its files."""
        def build_wheel(directory):
            Path(directory).mkdir(exist_ok=True)
            with WheelFile(Path(directory, "example-1.0-py3-none-any.whl"), "w") as whl:
                for file in files:
                    whl.writestr(file, "")
            return "example-1.0-py3-none-any.whl"

        with patch.object(backend, "build_wheel", build_wheel), \
                patch.object(backend, "PYPROJECT_FILE", self.project / "pyproject.toml"):
            name = backend.build_editable(str(self.root / "dist"))
        site = self.root / "site"
        shutil.unpack_archive(self.root / "dist" / name, site, "zip")
        return site

    def files(self, site):
        return sorted(path.relative_to(site).as_posix() for path in site.rglob("*") if path.is_file())

    def test_editable_files(self):
        # The `.pth` file must work with every encoding
        self.project = self.project.rename(self.root / "โปรเจกต์ é")
        site = self.make_editable(["example/__init__.py", "example/_core.so", "example/libother.so", "example/data.txt",
                                   "other/data.txt", "example-1.0.dist-info/METADATA"])
        self.assertEqual(self.files(site), [
            "_editable_example.pth", "_editable_example.py", "example-1.0.dist-info/METADATA",
            "example-1.0.dist-info/RECORD", "example/_core.so", "other/data.txt"])

        code = ("import site, sys; site.addsitedir(sys.argv[1]); from importlib.util import find_spec; "
                "print(ascii(find_spec('example').origin))")
        process = self.run_python("-I", "-c", code, str(site), cwd=self.root)
        self.assertEqual(process.stdout.strip(), ascii(str(self.project / "example/__init__.py")))

    def test_editable_package_dir(self):
        pyproject = self.project / "pyproject.toml"
        content = pyproject.read_text(encoding="utf-8")
        self.project.joinpath("example").rename(self.project / "code")

        pyproject.write_text(content.replace("[tool.tensor]", '[tool.tensor]\npackage-dir = "code"'), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "must end with 'example'"):
            self.make_editable([])

        # Without Python files, there is nothing to link to
        pyproject.write_text(content, encoding="utf-8")
        self.assertEqual(self.files(self.make_editable(["example/_core.so"])),
                         ["example-1.0.dist-info/RECORD", "example/_core.so"])


if __name__ == "__main__":
    unittest.main()
