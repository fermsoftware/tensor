""" Tests for the Linux standard of packages (linux/audit.py and linux/pack.py). """

import importlib.util
import json
import shutil
import subprocess
import unittest

from types import SimpleNamespace
from unittest.mock import patch

from support import PlatformTestCase
from tensor.linux.audit import find_manylinux
from tensor.linux.pack import pack_linux
from tensor.models import Arch, Manylinux, PackageFormat, Platform
from tensor.platforms import get_platform


GCC = "x86_64-linux-gnu-gcc"


class ManylinuxTest(PlatformTestCase):

    def setUp(self):
        super().setUp()
        self.write("pkg/__init__.py")
        self.write("core.c")
        self.project = self.load("""
            [project]
            name = "pkg"
            version = "1.0"
            [tool.tensor]
            package = "pkg"
            [[tool.tensor.extensions]]
            name = "pkg._core"
            sources = ["core.c"]
        """)
        self.platform = get_platform(Platform.Linux, Arch.x86_64)
        self.module = self.write("extensions/Linux/x86_64-linux-gnu/extensions/pkg/_core.abi3.so")
        self.write("extensions/Linux/x86_64-linux-gnu/manifest.json",
                   json.dumps({"python": {"tag": "cp313", "abi": "abi3"}}))

        output = patch("tensor.utils.logger.Logger.write")
        self.output = output.start()
        self.addCleanup(output.stop)

    def test_find_manylinux(self):
        def find(supported, manylinux=None, libs=()):
            report = {"overall_tag": f"{supported}_x86_64", "external_libs": dict.fromkeys(libs),
                      "versioned_symbols": {"libc.so.6": ["GLIBC_2.2.5", "GLIBC_2.38"]}}
            result = SimpleNamespace(stdout=json.dumps(report))
            with patch("tensor.linux.audit.run_command", return_value=result):
                return find_manylinux(self.platform, self.project, manylinux)

        self.assertEqual(find("manylinux_2_38"), "manylinux_2_38")
        self.assertEqual(find("manylinux_2_5"), "manylinux_2_5")
        # PyPI does not accept this one
        self.output.reset_mock()
        self.assertEqual(find("linux", libs=["libfoo.so.1"]), "linux")
        self.assertIn("libfoo.so.1", str(self.output.call_args_list))

        # A newer standard than necessary is allowed
        self.assertEqual(find("manylinux_2_28", Manylinux.Manylinux_2_28), "manylinux_2_28")
        self.assertEqual(find("manylinux_2_5", Manylinux.Manylinux_2_28), "manylinux_2_28")
        self.assertEqual(find("manylinux_2_17", Manylinux.Manylinux2014), "manylinux2014")

        self.assertRaisesRegex(RuntimeError, "only with 'manylinux_2_38'.*GLIBC_2.38",
                               find, "manylinux_2_38", Manylinux.Manylinux_2_28)
        self.assertRaisesRegex(RuntimeError, "'manylinux2010'", find, "manylinux_2_17", Manylinux.Manylinux2010)
        self.assertRaisesRegex(RuntimeError, "libfoo.so.1",
                               find, "linux", Manylinux.Manylinux_2_35, ["libfoo.so.1"])

        error = subprocess.CalledProcessError(1, "auditwheel", output="", stderr="No module named auditwheel")
        with patch("tensor.linux.audit.run_command", side_effect=error):
            self.assertRaisesRegex(RuntimeError, "No module named auditwheel",
                                   find_manylinux, self.platform, self.project)

    @unittest.skipUnless(shutil.which(GCC) and importlib.util.find_spec("auditwheel"), "Needs GCC and auditwheel")
    def test_pack(self):
        def build(source, *flags):
            path = self.write("core.c", source)
            subprocess.run([GCC, "-shared", "-fPIC", path, "-o", self.module, *flags], check=True)

        def pack(format=PackageFormat.Wheel, manylinux=None):
            dest = self.root.joinpath("dist")
            shutil.rmtree(dest, ignore_errors=True)
            pack_linux(SimpleNamespace(platform=Platform.Linux, arch=(Arch.x86_64, ), project=self.project,
                                       format=format, package_dest=dest, manylinux=manylinux))
            return [path.name for path in dest.iterdir()]

        # Needs only the first glibc of x86_64
        build("int PyInit__core(void) { return 0; }")
        self.assertEqual(pack(), ["pkg-1.0-cp313-abi3-manylinux_2_5_x86_64.whl"])
        self.assertEqual(pack(PackageFormat.Zip), ["pkg-1.0-cp313-abi3-manylinux_2_5_x86_64.zip"])
        self.assertEqual(pack(manylinux=Manylinux.Manylinux_2_28), ["pkg-1.0-cp313-abi3-manylinux_2_28_x86_64.whl"])

        # `getrandom` was added in glibc 2.25
        build("int getrandom(void *, long, int); int PyInit__core(void) { return getrandom(0, 0, 0); }")
        self.assertEqual(pack(), ["pkg-1.0-cp313-abi3-manylinux_2_26_x86_64.whl"])
        self.assertRaisesRegex(RuntimeError, "GLIBC_2.25", pack, manylinux=Manylinux.Manylinux2014)


if __name__ == "__main__":
    unittest.main()
