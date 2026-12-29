""" Tests for downloading and extracting files (utils/downloader.py and utils/extract.py). """

import shutil
import subprocess
import unittest

from pathlib import Path
from unittest.mock import patch

from support import ProjectTestCase
from tensor.utils import download_curl, extract_archive


class DownloadTest(ProjectTestCase):

    @unittest.skipUnless(shutil.which("curl"), "curl is not installed")
    def test_curl(self):
        source = self.write("source.txt", "content")
        dest = self.root.joinpath("dest.txt")

        self.assertEqual(download_curl(source.as_uri(), dest), dest)
        self.assertEqual(dest.read_text(), "content")
        # An existing file is not downloaded again
        source.unlink()
        self.assertEqual(download_curl(source.as_uri(), dest), dest)
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), ["dest.txt"])

    def test_curl_errors(self):
        dest = self.root.joinpath("dest.txt")

        # An incomplete file must not count as downloaded by the next run
        for error, expected in ((subprocess.CalledProcessError(18, "curl"), subprocess.CalledProcessError),
                                (subprocess.TimeoutExpired("curl", 1), TimeoutError),
                                (KeyboardInterrupt(), KeyboardInterrupt)):
            def run(command, **kwargs):
                Path(command[command.index("-o") + 1]).write_text("con")
                raise error

            with self.subTest(expected=expected), patch("tensor.utils.downloader.run_command", run):
                self.assertRaises(expected, download_curl, "url", dest)
                self.assertEqual(list(self.root.iterdir()), [])


class ExtractTest(ProjectTestCase):

    def test_extract(self):
        self.write("source/top/a.txt", "a")
        self.write("source/top/sub/b.txt", "b")
        archive = Path(shutil.make_archive(str(self.root.joinpath("archive")), "zip", self.root.joinpath("source")))
        dest = self.root.joinpath("dest")

        def files():
            return sorted(path.relative_to(dest).as_posix() for path in dest.rglob("*") if path.is_file())

        extract_archive(archive, dest, strip_components=1, exist_ok=True)
        self.assertEqual(files(), ["a.txt", "sub/b.txt"])
        # An existing directory is kept
        extract_archive(archive, dest, exist_ok=True)
        self.assertEqual(files(), ["a.txt", "sub/b.txt"])
        # Several archives can share a directory
        extract_archive(archive, dest)
        self.assertEqual(files(), ["a.txt", "sub/b.txt", "top/a.txt", "top/sub/b.txt"])

        self.assertRaisesRegex(ValueError, "not a valid extraction method", extract_archive, archive, dest, "rar")

    def test_errors(self):
        broken = self.write("broken.zip", "text")
        dest = self.root.joinpath("dest")

        # A failed extraction is tried again, so the directory must not exist
        for _ in range(2):
            self.assertRaises(shutil.ReadError, extract_archive, broken, dest, exist_ok=True)
            self.assertFalse(dest.exists())

        self.write("source/a.txt")
        archive = Path(shutil.make_archive(str(self.root.joinpath("archive")), "zip", self.root.joinpath("source")))
        # Left by an extraction that was stopped
        self.write("dest.part/old.txt")
        extract_archive(archive, dest, exist_ok=True)
        self.assertEqual([path.name for path in dest.iterdir()], ["a.txt"])
        self.assertFalse(self.root.joinpath("dest.part").exists())

        # The files of other archives stay
        self.assertRaises(shutil.ReadError, extract_archive, broken, dest)
        self.assertEqual([path.name for path in dest.iterdir()], ["a.txt"])


if __name__ == "__main__":
    unittest.main()
