""" Tests for the clean command (common/cleaner.py and the clean.py files). """

import subprocess
import unittest

from unittest.mock import patch

from support import PlatformTestCase, WINDOWS
from tensor import __main__ as tensor
from tensor.android.clean import clean_android
from tensor.apple.clean import clean_apple
from tensor.cli import parse_args
from tensor.linux.clean import clean_linux
from tensor.windows.clean import clean_windows


class CleanerTest(PlatformTestCase):

    def setUp(self):
        super().setUp()
        logger = patch("tensor.utils.logger.Logger.write")
        logger.start()
        self.addCleanup(logger.stop)

    def build(self, platform, *hosts):
        for host in hosts:
            # Windows has no directory for the platform
            self.write(f"cross-build/{host}/python" if WINDOWS else f"cross-build/{platform}/{host}/python")
            self.write(f"extensions/{platform}/{host}/extensions/pkg/_core.so")
            self.write(f"extensions/{platform}/{host}/manifest.json")

    def clean(self, function, *args):
        function(parse_args(["--cross-build-dir", str(self.cross_build_dir), *args]))

    def assertHosts(self, platform, *hosts):
        build_dir = self.cross_build_dir if WINDOWS else self.cross_build_dir.joinpath(platform)
        for directory in (build_dir, self.extension_dir.joinpath(platform)):
            self.assertEqual(sorted(path.name for path in directory.iterdir()), sorted(hosts))

    def test_clean_linux(self):
        hosts = ("i686-linux-gnu", "x86_64-linux-gnu", "arm-linux-gnueabihf", "aarch64-linux-gnu")
        self.build("Linux", *hosts)

        self.clean(clean_linux, "Linux", "clean", "--arch", "x86")
        self.assertHosts("Linux", *hosts[1:])
        self.clean(clean_linux, "Linux", "clean", "--arch", "x86_64", "armv7a")
        self.assertHosts("Linux", "aarch64-linux-gnu")
        # Nothing is left to remove
        self.clean(clean_linux, "Linux", "clean", "--arch", "x86")
        self.assertHosts("Linux", "aarch64-linux-gnu")

        self.build("Linux", *hosts)
        self.clean(clean_linux, "Linux", "clean")
        self.assertHosts("Linux")

    def test_clean_android(self):
        hosts = ("i686-linux-android", "x86_64-linux-android", "arm-linux-androideabi", "aarch64-linux-android")
        self.build("Android", *hosts)

        self.clean(clean_android, "Android", "clean", "--arch", "arm64")
        self.assertHosts("Android", *hosts[:3])
        self.clean(clean_android, "Android", "clean")
        self.assertHosts("Android")

    def test_clean_apple(self):
        self.build("macOS", "x86_64-apple-darwin", "arm64-apple-darwin")
        self.clean(clean_apple, "macOS", "--sdk", "sdk", "clean", "--arch", "arm64")
        self.assertHosts("macOS", "x86_64-apple-darwin")
        self.clean(clean_apple, "macOS", "--sdk", "sdk", "clean")
        self.assertHosts("macOS")

        simulators = ("x86_64-apple-ios-simulator", "arm64-apple-ios-simulator")
        self.build("iOS", "arm64-apple-ios", *simulators)
        self.clean(clean_apple, "iOS", "--sdk", "sdk", "clean")
        self.assertHosts("iOS", *simulators)
        self.build("iOS", "arm64-apple-ios")
        self.clean(clean_apple, "iOS", "--sdk", "sdk", "--simulator", "clean")
        self.assertHosts("iOS", "arm64-apple-ios")

    def test_clean_windows(self):
        script = self.write("cpython/PCbuild/build.bat")
        self.build("Windows", "win32", "amd64", "arm64")

        with (patch("tensor.windows.clean.CPYTHON_DIR", self.root.joinpath("cpython")),
              patch("tensor.windows.clean.run_command") as run):
            self.clean(clean_windows, "Windows", "clean", "--arch", "x86", "arm64")
            self.assertHosts("Windows", "amd64")
            self.assertEqual([call.args[0] for call in run.call_args_list],
                             [["cmd.exe", "/d", "/c", str(script), "-t", "Clean", "-p", "Win32"],
                              ["cmd.exe", "/d", "/c", str(script), "-t", "Clean", "-p", "ARM64"]])

            # CPython has nothing to clean, but the extension modules are still removed
            run.side_effect = subprocess.CalledProcessError(1, "build.bat")
            self.clean(clean_windows, "Windows", "clean")
            self.assertHosts("Windows")

            script.unlink()
            self.assertRaisesRegex(FileNotFoundError, "clean script",
                                   self.clean, clean_windows, "Windows", "clean")

        # CPython was never downloaded, because of `--python-inplace`
        self.build("Windows", "amd64")
        with patch("tensor.windows.clean.CPYTHON_DIR", self.root.joinpath("missing")):
            self.clean(clean_windows, "Windows", "clean")
        self.assertHosts("Windows")

    def test_build(self):
        project = self.write("pyproject.toml", """
            [project]
            name = "pkg"
            version = "1.0"
            [tool.tensor]
            package = "pkg"
            [[tool.tensor.extensions]]
            name = "pkg._core"
            sources = ["core.c"]
        """)
        self.write("core.c")

        def build(platform, *args, built=True):
            steps = []
            with (patch.object(tensor, "check_cpython_version"),
                  patch.object(tensor, "CPYTHON_DIR", self.root.joinpath("cpython")),
                  patch.object(tensor, "clean", lambda options: steps.append("clean")),
                  patch.object(tensor, "is_python_built", lambda: steps.append("interpreter") or built),
                  patch.object(tensor, "get_python_interpreter", return_value="python"),
                  patch.object(tensor, "download_cpython", lambda *args: steps.append("download")),
                  patch.object(tensor, "build_native_python", lambda: steps.append("native")),
                  patch.object(tensor, f"build_{platform.lower()}", lambda options: steps.append("build"))):
                tensor.build(parse_args(["-C", str(project), *args, platform, "build"]))
            return steps

        self.assertEqual(build("Linux"), ["interpreter", "build"])
        # An interpreter can exist, although its build was stopped halfway
        self.assertEqual(build("Linux", built=False), ["interpreter", "download", "native", "build"])
        # On Windows, cleaning removes the interpreter, so it must come first
        self.assertEqual(build("Linux", "--clean"), ["clean", "interpreter", "build"])
        # The clean script of Windows is a part of CPython
        self.assertEqual(build("Windows", "--clean"), ["interpreter", "build"])
        self.write("cpython/PCbuild/build.bat")
        self.assertEqual(build("Windows", "--clean"), ["clean", "interpreter", "build"])

    def test_other_files(self):
        others = [self.write(name) for name in (
            "pyproject.toml", "src/core.c", "extensions/notes.txt", "extensions/Linux/notes.txt",
            "cross-build/notes.txt", "cross-build/host-python/python")]
        self.build("Android", "x86_64-linux-android")
        self.build("Linux", "x86_64-linux-gnu")

        self.clean(clean_linux, "Linux", "clean")
        self.assertFalse(self.extension_dir.joinpath("Linux", "x86_64-linux-gnu").exists())
        self.assertTrue(self.extension_dir.joinpath("Android", "x86_64-linux-android", "manifest.json").exists())
        for path in others:
            self.assertTrue(path.exists(), path)

        # Nothing was ever built
        self.clean(clean_linux, "--cross-build-dir", str(self.root.joinpath("missing")), "Linux", "clean")
        self.assertFalse(self.root.joinpath("missing").exists())


if __name__ == "__main__":
    unittest.main()
