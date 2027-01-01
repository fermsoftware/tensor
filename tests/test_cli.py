""" Tests for the command line (cli/parser.py). """

import contextlib
import io
import unittest

from pathlib import Path
from unittest.mock import patch

from support import ProjectTestCase
from tensor.cli import parse_args
from tensor.configs import ANDROID_NDK
from tensor.models import (
    Arch,
    ArgCommand,
    CPythonDownloadMethod,
    Manylinux,
    PackageFormat,
    Platform,
    UserPath
)


class ParserTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        self.write("core.c")
        self.write("extra/util.c")
        self.project_file = self.write("pyproject.toml", """
            [project]
            name = "pkg"
            version = "1.0"
            [tool.tensor]
            package = "pkg"
            sources = ["extra/*.c"]
            [[tool.tensor.extensions]]
            name = "pkg._core"
            sources = ["core.c"]
            [[tool.tensor.extensions]]
            name = "pkg._util"
            sources = ["core.c"]
        """)

    def parse(self, *args):
        return parse_args(["-C", str(self.project_file), *args])

    def assertError(self, message, *args):
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertRaises(SystemExit, self.parse, *args)
        self.assertRegex(stderr.getvalue(), message)

    def test_command(self):
        for platform in ("Windows", "Linux", "macOS", "Android", "iOS"):
            for command in ("build", "clean", "package", "test"):
                with self.subTest(platform=platform, command=command):
                    options = self.parse(platform, command)
                    self.assertEqual(options.platform, Platform(platform))
                    self.assertEqual(options.command, ArgCommand(command))

        self.assertError("invalid choice", "Solaris", "build")
        self.assertError("invalid choice", "Linux", "install")
        self.assertError("required", "Linux")
        self.assertError("required")

    def test_apt_restore(self):
        # Works without a project
        self.project_file.unlink()
        with patch("tensor.cli.parser.detect_platform", return_value=Platform.Linux):
            self.assertEqual(self.parse("Linux", "apt-restore").command, ArgCommand.AptRestore)
            self.assertEqual(self.parse("-v", "2", "Linux", "--sysroot", "a", "apt-restore").verbose, 2)
            self.assertError("unrecognized arguments", "Linux", "apt-restore", "--arch", "arm64")
            self.assertError("--clean can only", "--clean", "Linux", "apt-restore")
            for platform in ("Windows", "macOS", "Android", "iOS"):
                self.assertError("invalid choice", platform, "apt-restore")

        for machine in (Platform.Windows, Platform.macOS):
            with patch("tensor.cli.parser.detect_platform", return_value=machine):
                self.assertError("apt-restore can only be used on Linux", "Linux", "apt-restore")

    def test_global(self):
        options = self.parse("Linux", "clean")
        self.assertEqual(options.verbose, 0)
        self.assertFalse(options.clean)

        options = self.parse("-v", "2", "--cross-build-dir", "a", "--cache-dir", "b", "--toolchain-dir", "c",
                             "Linux", "clean")
        self.assertEqual(options.verbose, 2)
        self.assertEqual(options.cross_build_dir, UserPath("a"))
        self.assertEqual(options.cache_dir, UserPath("b"))
        self.assertEqual(options.toolchain_dir, UserPath("c"))

        self.assertTrue(self.parse("--clean", "Linux", "build").clean)
        # They would remove what the command needs
        for command in ("clean", "package", "test"):
            self.assertError("--clean can only be used with the 'build' command", "--clean", "Linux", command)

        self.assertError("--verbose: invalid", "-v", "-1", "Linux", "clean")
        self.assertError("--verbose: invalid", "-v", "a", "Linux", "clean")

    def test_user_path(self):
        self.assertEqual(UserPath("a"), Path("a").resolve())
        self.assertEqual(UserPath("a", "../b"), Path("b").resolve())
        self.assertEqual(UserPath(self.root), self.root)
        self.assertEqual(UserPath("~"), Path.home().resolve())
        self.assertEqual(UserPath("~/a"), Path.home().resolve() / "a")
        # Only at the start
        self.assertEqual(UserPath("a/~"), Path("a/~").resolve())

        self.assertEqual(self.parse("--cache-dir=~/a", "Linux", "clean").cache_dir, UserPath("~/a"))

    def test_arch(self):
        def arch(*args):
            return self.parse("Linux", "clean", *args).arch

        self.assertEqual(arch(), Arch.All)
        self.assertEqual(arch("-a", "x86"), (Arch.x86,))
        self.assertEqual(arch("--arch", "x86", "arm64"), (Arch.x86, Arch.arm64))
        self.assertEqual(arch("--arch", "all"), Arch.All)
        self.assertEqual(arch("--arch", "x86", "all"), Arch.All)

        self.assertError("--arch: invalid Arch value: 'mips'", "Linux", "clean", "--arch", "mips")
        self.assertError("expected at least one argument", "Linux", "clean", "--arch")

    def test_unsupported_arch(self):
        # Every command reports it before anything is downloaded, built or removed
        for command in ("build", "clean", "package", "test"):
            with self.subTest(command=command):
                self.assertError("'armv7a' is not supported for Windows .*x86, x86_64, arm64",
                                 "Windows", command, "--arch", "armv7a")
                self.assertError("'x86' is not supported for macOS", "macOS", command, "--arch", "arm64", "x86")
                self.assertError("'x86' is not supported for iOS", "iOS", "--simulator", command, "--arch", "x86")
                # Only the simulator runs on this architecture
                self.assertError("'x86_64' is not supported for iOS .*without --simulator",
                                 "iOS", command, "--arch", "x86_64")

        def arch(*args):
            return self.parse(*args).arch

        self.assertEqual(arch("iOS", "--simulator", "clean", "--arch", "x86_64", "arm64"), (Arch.x86_64, Arch.arm64))
        self.assertEqual(arch("iOS", "clean", "--arch", "arm64"), (Arch.arm64,))
        for platform in ("Linux", "Android"):
            self.assertEqual(arch(platform, "clean", "--arch", "x86", "x86_64", "armv7a", "arm64"),
                             (Arch.x86, Arch.x86_64, Arch.armv7a, Arch.arm64))

    def test_project_arch(self):
        content = self.project_file.read_text(encoding="utf-8")
        self.write("pyproject.toml", content + """
            [tool.tensor.linux]
            arch = ["x86_64", "arm64"]
            [tool.tensor.windows]
            arch = ["armv7a"]
            [tool.tensor.ios]
            arch = ["x86_64"]
            [tool.tensor.android]
            arch = ["all"]
        """)

        def arch(*args):
            return self.parse(*args).arch

        for command in ("build", "package"):
            with self.subTest(command=command):
                self.assertEqual(arch("Linux", command), (Arch.x86_64, Arch.arm64))
                self.assertEqual(arch("Android", command), Arch.All)
                self.assertEqual(arch("macOS", command), Arch.All)
                # The command line comes first
                self.assertEqual(arch("Linux", command, "--arch", "x86"), (Arch.x86,))
                self.assertEqual(arch("Linux", command, "--arch", "all"), Arch.All)
                self.assertEqual(arch("Windows", command, "--arch", "x86"), (Arch.x86,))

                self.assertError(r"'arch' in \[tool.tensor.windows\]: 'armv7a' is not supported for Windows",
                                 "Windows", command)
                self.assertError("'x86_64' is not supported for iOS without --simulator", "iOS", command)
                self.assertEqual(arch("iOS", "--simulator", command), (Arch.x86_64,))

        # `test` uses the architecture of this machine, and `clean` does not read the project
        self.assertEqual(arch("Linux", "test"), Arch.All)
        self.assertEqual(arch("Linux", "clean"), Arch.All)

    def test_build(self):
        options = self.parse("Linux", "build")
        self.assertEqual(options.module, ["pkg._core", "pkg._util"])
        self.assertEqual(options.cpython_version, "3.14")
        self.assertEqual(options.cpython_source, CPythonDownloadMethod.Git)
        self.assertEqual(options.optimize, "O2")
        self.assertIsNone(options.jobs)
        self.assertFalse(options.debug)
        self.assertFalse(options.perf)
        self.assertEqual((options.define, options.undefine, options.include_dirs), ([], [], []))
        self.assertIsNone(options.py_options.py_limited_api)

        options = self.parse("Linux", "build", "-m", "_util", "-j", "4", "-g", "--perf", "--optimize", "O3",
                             "--cpython-source", "httpx", "--cpython-dest", "a",
                             "-D", "A", "-D", "B=1", "-U", "C", "-I", "d", "-I", "e",
                             "--cpython-version", "3.12", "--py-limited-api")
        self.assertEqual(options.module, ["pkg._util"])
        self.assertEqual(options.jobs, 4)
        self.assertTrue(options.debug)
        self.assertTrue(options.perf)
        self.assertEqual(options.optimize, "O3")
        self.assertEqual(options.cpython_source, CPythonDownloadMethod.Httpx)
        self.assertEqual(options.cpython_dest, UserPath("a"))
        self.assertEqual(options.define, ["A", "B=1"])
        self.assertEqual(options.undefine, ["C"])
        self.assertEqual(options.include_dirs, ["d", "e"])
        self.assertEqual(options.cpython_version, "3.12")
        self.assertEqual(options.py_options.py_limited_api, "3.9")

        def limited_api(*args):
            return self.parse("Linux", "build", *args).py_options.py_limited_api

        # Older than every CPython that can be built
        self.assertEqual(limited_api("--py-limited-api"), "3.9")
        self.assertEqual(limited_api("--py-limited-api", "3.9"), "3.9")
        self.assertEqual(limited_api("--py-limited-api", "3.14"), "3.14")
        self.assertEqual(limited_api("--py-limited-api", "3.10", "--cpython-version", "3.12"), "3.10")
        self.assertEqual(limited_api("--py-limited-api", "3.12", "--cpython-version", "3.12"), "3.12")
        self.assertError("--py-limited-api 3.13 needs --cpython-version 3.13 or later", "Linux", "build",
                         "--py-limited-api", "3.13", "--cpython-version", "3.12")
        self.assertError("--py-limited-api: invalid choice", "Linux", "build", "--py-limited-api", "3.8")

        # Values of an earlier call are not kept
        self.assertEqual(self.parse("Linux", "build").define, [])

        for level in ("O0", "O1", "O2", "O3", "Osize", "Ofast"):
            with self.subTest(level=level):
                self.assertEqual(self.parse("Linux", "build", "--optimize", level).optimize, level)

        self.assertError("--optimize: invalid choice: 'fast'", "Linux", "build", "--optimize", "fast")
        self.assertError("--optimize: invalid choice: 'o2'", "Linux", "build", "--optimize", "o2")
        self.assertError("--jobs: invalid", "Linux", "build", "-j", "-1")
        for version in ("3.11", "3.17", "3.14.1", "main"):
            self.assertError("--cpython-version: invalid choice", "Linux", "build", "--cpython-version", version)
        # Older versions cannot be built for these platforms
        self.assertError("--cpython-version 3.13 or later", "Android", "build", "--cpython-version", "3.12")
        self.assertEqual(self.parse("Android", "build", "--cpython-version", "3.13").cpython_version, "3.13")
        self.assertError("--cpython-version 3.15 or later", "iOS", "build", "--cpython-version", "3.14")
        self.assertEqual(self.parse("iOS", "build").cpython_version, "3.15")
        self.assertEqual(self.parse("iOS", "build", "--cpython-version", "3.16").cpython_version, "3.16")
        self.assertError("--cpython-source: invalid", "Linux", "build", "--cpython-source", "ftp")
        self.assertError("_missing", "Linux", "build", "-m", "_missing")

    def test_python_inplace(self):
        self.assertFalse(self.parse("Linux", "build").py_options.python_inplace)

        with (patch("tensor.cli.parser.detect_platform", return_value="Linux"),
              patch("tensor.cli.parser.get_inplace_version", return_value="3.13"),
              patch("tensor.cli.parser.get_inplace_arch", return_value=Arch.arm64),
              patch("tensor.cli.parser.check_inplace_python") as check):
            options = self.parse("Linux", "build", "--python-inplace")
            self.assertTrue(options.py_options.python_inplace)
            # Those of the installed Python, not the defaults
            self.assertEqual(options.cpython_version, "3.13")
            self.assertEqual(options.arch, (Arch.arm64, ))

            options = self.parse("Linux", "build", "--python-inplace", "--arch", "arm64", "--cpython-version", "3.13",
                                 "--py-limited-api")
            self.assertEqual(options.arch, (Arch.arm64, ))
            self.assertEqual(options.py_options.py_limited_api, "3.9")

            self.assertError("uses Python 3.13, not 3.14", "Linux", "build", "--python-inplace",
                             "--cpython-version", "3.14")
            self.assertError("can only build for arm64", "Linux", "build", "--python-inplace", "--arch", "x86")
            self.assertError("can only build for arm64", "Linux", "build", "--python-inplace", "--arch", "all")
            self.assertError("--py-limited-api 3.14 needs", "Linux", "build", "--python-inplace",
                             "--py-limited-api", "3.14")
            self.assertError("cannot build for Android on Linux", "Android", "build", "--python-inplace")

            # The architectures in pyproject.toml are for the other builds
            content = self.project_file.read_text(encoding="utf-8")
            self.project_file.write_text(content + '\n[tool.tensor.linux]\narch = ["x86"]\n', encoding="utf-8")
            self.assertEqual(self.parse("Linux", "build", "--python-inplace").arch, (Arch.arm64, ))

            check.side_effect = ValueError("'Python.h' does not exist")
            self.assertError("Python.h' does not exist", "Linux", "build", "--python-inplace")

        self.assertError("unrecognized arguments", "Linux", "package", "--python-inplace")

    def test_package(self):
        options = self.parse("Linux", "package")
        self.assertEqual(options.format, PackageFormat.Wheel)
        self.assertIsNone(options.manylinux)
        self.assertIsNone(options.package_dest)

        options = self.parse("Linux", "package", "--format", "zip", "--manylinux", "manylinux2014",
                             "--package-dest", "a")
        self.assertEqual(options.format, PackageFormat.Zip)
        self.assertEqual(options.manylinux, Manylinux.Manylinux2014)
        self.assertEqual(options.package_dest, UserPath("a"))

        self.assertError("--format: invalid", "Linux", "package", "--format", "rar")
        self.assertError("--manylinux: invalid", "Linux", "package", "--manylinux", "2_28")

    def test_project(self):
        self.assertEqual(self.parse("Linux", "test").project.name, "pkg")
        self.assertEqual(len(self.parse("Linux", "build").project.shared.sources), 1)
        self.assertEqual(self.parse("Linux", "build", "-E", "extra/*").project.shared.sources, [])

        self.write("pyproject.toml", "[project")
        self.assertError("Expected ']'", "Linux", "build")
        self.project_file.unlink()
        self.assertError("pyproject.toml", "Linux", "package")
        # Cleaning works without a project
        self.assertEqual(self.parse("Linux", "clean").command, ArgCommand.Clean)

    def test_platform_options(self):
        def options(*args):
            return self.parse(*args, "clean").platform_options

        path = UserPath("a")
        self.assertEqual(options("Windows", "--vswhere", "a").vswhere, path)
        self.assertEqual(options("Linux", "--sysroot", "a").sysroot, path)

        for platform in ("macOS", "iOS"):
            with self.subTest(platform=platform):
                self.assertIsNone(options(platform).deployment_target)
                self.assertEqual(options(platform, "--deployment-target", "15.0").deployment_target, "15.0")
                self.assertIsNone(options(platform).sdk)
                # Absolute, because CPython is built in another directory
                self.assertEqual(options(platform, "--sdk", "a").sdk, path)
        self.assertFalse(options("iOS").simulator)
        self.assertTrue(options("iOS", "--simulator").simulator)

        self.assertEqual(options("Android").android_api, 24)
        android = options("Android", "--android-ndk", "ndk", "--android-api", "30")
        self.assertEqual(android.android_ndk, UserPath("ndk"))
        self.assertEqual(android.android_api, 30)
        # The NDK is downloaded to the toolchain directory
        self.assertEqual(options("Android").android_ndk, ANDROID_NDK)
        self.assertEqual(options("--toolchain-dir", "a", "Android").android_ndk, path / ANDROID_NDK.name)
        self.assertEqual(options("--toolchain-dir", "a", "Android", "--android-ndk", "ndk").android_ndk, UserPath("ndk"))

        # They belong to one platform, and come before the command
        self.assertError("unrecognized arguments|invalid choice", "Linux", "--simulator", "clean")
        self.assertError("unrecognized arguments", "iOS", "clean", "--simulator")
        self.assertError("--android-api: invalid", "Android", "--android-api", "a", "clean")


if __name__ == "__main__":
    unittest.main()
