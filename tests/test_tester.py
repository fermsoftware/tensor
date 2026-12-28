""" Tests for the test command (common/tester.py). """

import functools
import importlib.util
import subprocess
import sys
import unittest

from pathlib import Path
from unittest.mock import patch

from support import PlatformTestCase
from tensor.common import select_archs
from tensor.common import test as run_test
from tensor.models import Arch, Platform
from tensor.platforms import get_platform
from tensor.utils import run_command


# Any extension module that Python has as a file.
QUEUE = importlib.util.find_spec("_queue").origin


class TesterTest(PlatformTestCase):

    @unittest.skipUnless(QUEUE and Path(QUEUE).is_file(), "_queue is built into this Python")
    def test_import(self):
        self.write("core.c")
        project = self.load("""
            [project]
            name = "pkg"
            version = "1.0"
            [tool.tensor]
            package = "pkg"
            [[tool.tensor.extensions]]
            name = "pkg._queue"
            sources = ["core.c"]
            [[tool.tensor.extensions]]
            name = "pkg.sub._other"
            sources = ["core.c"]
        """)
        platform = get_platform(Platform.Linux, Arch.x86_64)
        modules = platform.extension_dir("extensions", "pkg")
        suffix = Path(QUEUE).suffix

        # Hides the traceback of the import that fails
        quiet = functools.partial(run_command, stderr=subprocess.DEVNULL)

        def run(interpreter=sys.executable):
            with (patch("tensor.common.tester.get_python_interpreter", return_value=interpreter),
                  patch("tensor.common.tester.run_command", quiet),
                  patch("tensor.utils.logger.Logger.write") as write):
                run_test(platform, project, self.cross_build_dir)
            return write.call_count

        self.assertRaisesRegex(RuntimeError, "No CPython build was found for Linux", run, None)
        self.assertRaisesRegex(RuntimeError, "No built extension modules were found for Linux", run)
        # Only the modules of the project count
        modules.joinpath(f"_removed{suffix}").write_bytes(b"")
        self.assertRaisesRegex(RuntimeError, "No built extension modules", run)

        modules.joinpath(Path(QUEUE).name).write_bytes(Path(QUEUE).read_bytes())
        self.assertEqual(run(), 1)

        # Not a library
        modules.joinpath("sub").mkdir()
        modules.joinpath("sub", f"_other{suffix}").write_bytes(b"text")
        self.assertRaisesRegex(RuntimeError, "Failed to import '_other'", run)

    def test_select_archs(self):
        archs = (Arch.x86, Arch.x86_64, Arch.arm64)

        def select(arch, archs=archs, platform=Platform.Linux):
            return select_archs(platform, arch, archs)

        with (patch("tensor.common.tester.detect_platform", return_value="Linux"),
              patch("tensor.common.tester.detect_arch", return_value="x86_64")):
            # The others are skipped, unless they were requested
            self.assertEqual(select(Arch.All), [Arch.x86_64])
            self.assertEqual(select((Arch.x86_64,), (Arch.x86_64,)), [Arch.x86_64])

            message = r"can only test extension modules for Linux \(x86_64\)"
            self.assertRaisesRegex(ValueError, message, select, (Arch.x86,), (Arch.x86,))
            self.assertRaisesRegex(ValueError, message, select, (Arch.x86, Arch.x86_64), (Arch.x86, Arch.x86_64))
            self.assertRaisesRegex(ValueError, message, select, Arch.All, (Arch.arm64,))
            self.assertRaisesRegex(ValueError, message, select, Arch.All, platform=Platform.Windows)


if __name__ == "__main__":
    unittest.main()
