""" Tests for downloading and extracting files (utils/downloader.py, utils/extract.py and deps/). """

import hashlib
import shutil
import subprocess
import threading
import unittest

from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from support import ProjectTestCase
from tensor.models import Dependency, Platform
from tensor.configs import (
    ANDROID_CMD_TOOL_SHA256,
    ANDROID_DEPENDENCIES,
    ANDROID_HOSTS,
    ANDROID_NDK_SHA256,
    APPLE_DEPENDENCIES,
    APPLE_HOSTS
)
from tensor.deps import download_dependencies, make_dep_host
from tensor.utils import check_sha256, download_curl, download_httpx, extract_archive


CONTENT = b"0123456789"


class Handler(BaseHTTPRequestHandler):
    """ Serves CONTENT, and continues at the requested position like the server of the Android NDK. """

    def do_GET(self):
        start = int(self.headers["Range"].removeprefix("bytes=").removesuffix("-"))
        self.server.starts.append(start)
        if start >= len(CONTENT):
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{len(CONTENT)}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        self.send_response(206)
        self.send_header("Content-Range", f"bytes {start}-{len(CONTENT) - 1}/{len(CONTENT)}")
        self.send_header("Content-Length", str(len(CONTENT) - start))
        self.end_headers()
        # The connection is lost once
        end = 4 if self.server.drop else None
        self.server.drop = False
        self.wfile.write(CONTENT[start:end])

    def log_message(self, *args):
        pass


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


    def test_httpx(self):
        server = HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        dest = self.root.joinpath("files/dest.zip")
        part = self.root.joinpath("files/dest.zip.part")

        def download(content=None, drop=False):
            """ Downloads the file, with `content` left by an earlier run, and returns the requested positions. """

            dest.unlink(missing_ok=True)
            if content is not None:
                part.write_bytes(content)
            server.starts, server.drop = [], drop
            with patch("tensor.utils.downloader.time.sleep"):
                url = f"http://127.0.0.1:{server.server_port}/dest.zip"
                self.assertEqual(download_httpx(url, dest, chunk_size=2), dest)
            self.assertEqual(dest.read_bytes(), CONTENT)
            self.assertFalse(part.exists())
            return server.starts

        self.assertEqual(download(), [0])
        self.assertEqual(download(CONTENT[:3]), [3])
        self.assertEqual(download(drop=True), [0, 4])
        # Stopped after the last byte, but before the file was renamed
        self.assertEqual(download(CONTENT), [10])
        # Not a part of this file
        self.assertEqual(download(CONTENT + b"more"), [14, 0])

        # An existing file is not downloaded again
        self.assertEqual(download_httpx("http://127.0.0.1:1", dest), dest)

    def test_check_sha256(self):
        path = self.write("dest.zip", "content")
        sha256 = hashlib.sha256(b"content").hexdigest()

        check_sha256(path, sha256)
        self.assertEqual(path.read_text(), "content")

        # Removed, so that the next run downloads it again
        self.assertRaisesRegex(RuntimeError, f"{sha256}, but 0000 was expected", check_sha256, path, "0000")
        self.assertFalse(path.exists())

    def test_dependencies(self):
        archive = self.root.joinpath("dependencies/archives/a-1.0-2-x86_64-linux-android.tar.gz")

        def download(sha256):
            dependency = Dependency("a", "1.0", 2, {"x86_64-linux-android": sha256})
            download_dependencies("url", "x86_64-linux-android", [dependency], cache_dir=self.root)

        # The archive is already in the cache, which is checked too
        with patch("tensor.deps.downloader.extract_archive") as extract:
            archive.parent.mkdir(parents=True)
            archive.write_bytes(CONTENT)
            self.assertRaisesRegex(RuntimeError, "SHA-256", download, "0000")
            extract.assert_not_called()

            archive.write_bytes(CONTENT)
            download(hashlib.sha256(CONTENT).hexdigest())
            extract.assert_called_once()

        # Every archive that can be downloaded has a hash
        for sha256 in (ANDROID_CMD_TOOL_SHA256, ANDROID_NDK_SHA256):
            self.assertRegex(sha256, "^[0-9a-f]{64}$")
        for dependencies, hosts in ((ANDROID_DEPENDENCIES, ANDROID_HOSTS),
                                    (APPLE_DEPENDENCIES[Platform.macOS], APPLE_HOSTS[Platform.macOS]),
                                    (APPLE_DEPENDENCIES[Platform.iOS], APPLE_HOSTS[Platform.iOS])):
            for dependency in dependencies:
                with self.subTest(dependency=dependency.release):
                    self.assertEqual(set(dependency.sha256), {make_dep_host(host) for host in hosts.values()})
                    for sha256 in dependency.sha256.values():
                        self.assertRegex(sha256, "^[0-9a-f]{64}$")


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
