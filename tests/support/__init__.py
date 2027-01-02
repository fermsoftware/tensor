""" Shared code for the tests. """

import shutil
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from tensor.models import Platform
from tensor.compilers.msvc import find_msvc_compiler
from tensor.platforms import PlatformBase, get_platform
from tensor.python import check_inplace_python, get_inplace_arch
from tensor.utils import load_project


TESTS_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(TESTS_DIR, "data")

WINDOWS = sys.platform == "win32"


class ProjectTestCase(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()

    def write(self, name, content=""):
        path = self.root.joinpath(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def load(self, content, platform=Platform.Linux, exclude=()):
        path = self.write("pyproject.toml", content)
        return load_project(path, platform, exclude)

    def require_compiler(self):
        """Skips the test if this machine cannot build for the Python that runs it."""
        try:
            check_inplace_python()
        except ValueError as error:
            self.skipTest(str(error))
        arch = get_inplace_arch()
        if WINDOWS:
            compiler = find_msvc_compiler(arch)
        else:
            compiler = shutil.which(get_platform(Platform.Linux, arch).compiler.executable)
        if compiler is None:
            self.skipTest("No compiler is installed")


class PlatformTestCase(ProjectTestCase):

    def setUp(self):
        super().setUp()
        self.cross_build_dir = self.root.joinpath("cross-build")
        self.extension_dir = self.root.joinpath("extensions")
        # The default is in the current directory, which is this repository.
        defaults = patch.dict(PlatformBase.extension_dir.__kwdefaults__, extension_dir=self.extension_dir)
        defaults.start()
        self.addCleanup(defaults.stop)
