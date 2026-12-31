""" Tests for choosing, downloading and building a CPython version (python/). """

import subprocess
import unittest

from unittest.mock import patch

from support import ProjectTestCase, WINDOWS
from tensor.android.build import make_android
from tensor.apple.build import make_apple
from tensor.linux.build import make_linux
from tensor.models import CPythonDownloadMethod, PythonConfig
from tensor.python import build_native_python, check_cpython_version, download_cpython, is_python_built
from tensor.windows.build import make_windows


class PythonTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        self.cpython_dir = self.root.joinpath(".cpython")

    def test_download(self):
        def download(method, function, version):
            with (patch("tensor.python.downloader.CPYTHON_DIR", self.cpython_dir),
                  patch("tensor.python.downloader._CONFIGURE_FILE", self.cpython_dir.joinpath("configure")),
                  patch("tensor.utils.extract.extract_archive") as extract,
                  patch(function) as run):
                download_cpython(method, version, self.root)
            return run.call_args, extract.call_args

        for version, branch in (("3.12", "3.12"), ("3.14", "3.14"), ("3.16", "main")):
            with self.subTest(version=version):
                run, _ = download(CPythonDownloadMethod.Git, "tensor.utils.git.git_clone", version)
                self.assertEqual(run.args, ("https://github.com/python/cpython.git", self.cpython_dir))
                self.assertEqual(run.kwargs["branch"], branch)

                for method, function in ((CPythonDownloadMethod.Curl, "download_curl"),
                                         (CPythonDownloadMethod.Httpx, "download_httpx")):
                    run, extract = download(method, f"tensor.utils.downloader.{function}", version)
                    # Each version has its own file, because existing ones are not downloaded again
                    archive = self.root.joinpath(f"cpython-{version}.zip")
                    self.assertEqual(run.args, (
                        f"https://github.com/python/cpython/archive/refs/heads/{branch}.zip", archive))
                    self.assertEqual(extract.args, (archive, self.cpython_dir))

    def test_check_version(self):
        def check(version, host=None):
            with (patch("tensor.python.utils.CPYTHON_DIR", self.cpython_dir),
                  patch("tensor.python.utils.is_python_built", return_value=host is not None),
                  patch("tensor.python.utils.get_python_host_version", return_value=host)):
                check_cpython_version(version)

        # Nothing was downloaded yet
        check("3.14")

        self.write(".cpython/Include/patchlevel.h", """
#define PY_MAJOR_VERSION        3
#define PY_MINOR_VERSION        14
#define PY_MICRO_VERSION        11
#define PY_VERSION              "3.14.11+"
""")
        check("3.14")
        self.assertRaisesRegex(ValueError, "already has CPython 3.14, not 3.12", check, "3.12")

        # The interpreter can be older than the source code, if only that was replaced
        check("3.14", host="3.14")
        self.assertRaisesRegex(ValueError, "already has CPython 3.16, not 3.14", check, "3.14", host="3.16")

    def test_tags(self):
        def tags(version, py_limited_api=None):
            with patch("tensor.python.utils.get_python_host_version", return_value=version):
                config = PythonConfig(py_limited_api=py_limited_api)
                return config.cpython_tag, config.soabi_tag

        self.assertEqual(tags("3.12"), ("cp312", "cp312"))
        self.assertEqual(tags("3.14", "3.14"), ("cp314", "abi3"))
        self.assertEqual(tags("3.14", "3.9"), ("cp39", "abi3"))
        self.assertEqual(tags("3.12", "3.10"), ("cp310", "abi3"))

        self.assertRaisesRegex(ValueError, "not supported", tags, "3.9")

    def test_interrupted_build(self):
        for name, function in (("linux", make_linux), ("android", make_android), ("apple", make_apple)):
            with self.subTest(platform=name):
                build_dir = self.write(f"{name}/config.status").parent

                def make(fail=None):
                    steps = []

                    def run(command, **kwargs):
                        steps.append("install" if "install" in command else "make")
                        if steps[-1] == fail:
                            raise subprocess.CalledProcessError(2, command)
                        # Exists before anything is installed
                        self.write(f"{name}/python")

                    with patch(f"tensor.{name}.build.run_command", run), patch(f"tensor.{name}.build.logger"):
                        if fail:
                            self.assertRaisesRegex(RuntimeError, "Failed to build", function, build_dir, "host")
                        else:
                            function(build_dir, "host")
                    return steps

                self.assertEqual(make(fail="make"), ["make"])
                self.assertEqual(make(fail="install"), ["make", "install"])
                # Continues, because the installation did not finish
                self.assertEqual(make(), ["make", "install"])
                self.assertEqual(make(), [])

    def test_interrupted_windows_build(self):
        self.write(".cpython/PCbuild/build.bat")
        build_dir = self.write(".cpython/PCbuild/arm64/python.exe").parent

        with (patch("tensor.windows.build.CPYTHON_DIR", self.cpython_dir), patch("tensor.windows.build.logger"),
              patch("tensor.windows.build.run_command") as run):
            run.side_effect = subprocess.CalledProcessError(1, "build.bat")
            self.assertRaisesRegex(RuntimeError, "Failed to build", make_windows, build_dir, "arm64")
            # The interpreter exists, but the build did not finish
            run.side_effect = None
            make_windows(build_dir, "arm64")
            self.assertEqual(run.call_count, 2)
            make_windows(build_dir, "arm64")
            self.assertEqual(run.call_count, 2)

    def test_interrupted_native_build(self):
        self.write(".cpython/configure")
        self.write(".cpython/PCbuild/build.bat")
        host_dir = self.cpython_dir.joinpath("PCbuild")

        def run(command, **kwargs):
            # Windows has a directory for each architecture
            for name in ("PCbuild/win32", "PCbuild/amd64", "PCbuild/arm64") if WINDOWS else ("PCbuild", ):
                self.write(f".cpython/{name}/python.exe")
            if fail and "configure" not in str(command):
                raise subprocess.CalledProcessError(2, command)

        with (patch("tensor.python.build.CPYTHON_DIR", self.cpython_dir),
              patch("tensor.python.build.HOST_PYTHON_DIR", host_dir),
              patch("tensor.utils.logger.logger"), patch("tensor.utils.cmd.run_command", run)):
            fail = True
            self.assertRaisesRegex(RuntimeError, "failed with exit code 2", build_native_python)
            self.assertFalse(is_python_built(host_dir))
            fail = False
            build_native_python()
            self.assertTrue(is_python_built(host_dir))


if __name__ == "__main__":
    unittest.main()
