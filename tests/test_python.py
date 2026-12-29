""" Tests for choosing and downloading a CPython version (python/). """

import unittest

from unittest.mock import patch

from support import ProjectTestCase
from tensor.models import CPythonDownloadMethod
from tensor.python import check_cpython_version, download_cpython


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
                  patch("tensor.python.utils.get_python_interpreter", return_value=host and "python"),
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


if __name__ == "__main__":
    unittest.main()
