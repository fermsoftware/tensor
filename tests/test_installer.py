""" Tests for the Linux cross-compiler installer (shells/installers/).

    The installer runs in a sandbox with its own apt and dpkg directories and
    a fake `sudo` and `apt-get`, so the machine is never changed.
"""

import os
import shutil
import signal
import subprocess
import sys
import time
import unittest

from pathlib import Path

from support import DATA_DIR, ProjectTestCase
from tensor.configs import SHELLS_DIR


INSTALLER = Path(SHELLS_DIR, "installers", "install-linux-cross-dependencies.sh")
SANDBOX_DIR = Path(DATA_DIR, "installer")

SHOW_SETTINGS = ("bash", Path(SANDBOX_DIR, "show-settings.sh"))

INSTALLED_PACKAGE = """\
Package: libexample
Status: install ok installed
Maintainer: test
Architecture: arm64
Version: 1
Description: test

"""


@unittest.skipUnless(sys.platform == "linux", "requires Linux")
class InstallerTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        shutil.copytree(SANDBOX_DIR, self.root, dirs_exist_ok=True)
        for tool in self.root.joinpath("bin").iterdir():
            tool.chmod(0o755)

        self.write("var/lib/dpkg/status")
        for directory in ("var/lib/dpkg/info", "var/lib/dpkg/updates", "var/backups", "var/log"):
            self.root.joinpath(directory).mkdir()

        if self.run_command("true").returncode != 0:
            self.skipTest("the sandbox is not available")
        self.original = self.settings()

    def start(self, *command, arch=""):
        """ Starts a command in the sandbox. """

        env = {
            **os.environ,
            "ARCH": arch,
            "PATH": f"{self.root}/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "SANDBOX": self.root,
            "XDG_RUNTIME_DIR": self.root,
        }
        sandbox = ["unshare", "--map-root-user", "--mount", "bash", Path(SANDBOX_DIR, "sandbox.sh")]
        return subprocess.Popen([*sandbox, *command], env=env, text=True, start_new_session=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def run_command(self, *command, arch=""):
        process = self.start(*command, arch=arch)
        stdout, stderr = process.communicate(timeout=30)
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)

    def install(self, arch, *command):
        return self.run_command("bash", INSTALLER, *command, arch=arch)

    def install_and_crash(self):
        # Kill the installer while it waits for the command.
        self.install("arm64", "bash", "-c", "kill -KILL $PPID")
        self.assertNotEqual(self.settings(), self.original)

    def settings(self):
        return self.run_command(*SHOW_SETTINGS).stdout

    def assertRestored(self):
        self.assertEqual(self.settings(), self.original)
        self.assertFalse(self.root.joinpath("var/backups/tensor-apt").exists())

    def test_arm(self):
        for arch, target in [("arm64", "arm64"), ("armv7a", "armhf")]:
            with self.subTest(arch=arch):
                settings = self.install(arch, *SHOW_SETTINGS).stdout
                self.assertIn(f"libffi-dev:{target}\n", settings)
                self.assertIn("http://ports.ubuntu.com/", settings)
                self.assertIn(f"Architectures: {target}\n", settings)
                # Both default repositories are limited to their own architecture
                self.assertEqual(settings.count("Architectures: amd64\n"), 2)
                self.assertRestored()

    def test_x86(self):
        # The default repositories also have the i386 packages
        settings = self.install("x86", *SHOW_SETTINGS).stdout
        self.assertIn("libffi-dev:i386\n", settings)
        self.assertNotIn("http://ports.ubuntu.com/", settings)
        self.assertNotIn("Architectures:", settings)
        self.assertRestored()

    def test_x86_64(self):
        # Nothing to install
        self.assertEqual(self.install("x86_64", *SHOW_SETTINGS).stdout, self.original)
        self.assertRestored()

    def test_arguments(self):
        self.assertIn("Usage:", self.install("arm64").stderr)
        self.assertIn("'mips' is not supported", self.install("mips", "true").stderr)
        self.assertRestored()

    def test_exit_code(self):
        self.assertEqual(self.install("arm64", "true").returncode, 0)
        self.assertRestored()
        self.assertEqual(self.install("arm64", "bash", "-c", "exit 7").returncode, 7)
        self.assertRestored()
        self.assertEqual(self.install("arm64", "missing-command").returncode, 127)
        self.assertRestored()

    def test_failed_installation(self):
        self.write("no-packages")
        result = self.install("arm64", "echo", "The command was run")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertRestored()

    def test_interrupt(self):
        started = self.root.joinpath("started")

        for number in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=number):
                process = self.start("bash", INSTALLER, "bash", "-c", f"touch '{started}'; sleep 30", arch="arm64")
                while not started.exists() and process.poll() is None:
                    time.sleep(0.05)

                # Like Ctrl+C, which reaches both the installer and the command
                os.killpg(process.pid, number)
                process.communicate(timeout=30)
                self.assertEqual(process.returncode, 130)
                self.assertRestored()
                started.unlink()

    def test_restore(self):
        self.install_and_crash()
        self.assertEqual(self.install("", "--restore").returncode, 0)
        self.assertRestored()

        # Nothing to restore
        self.assertEqual(self.install("", "--restore").returncode, 0)
        self.assertRestored()

        # The next installation restores the settings before it changes them
        self.install_and_crash()
        self.assertNotIn("arm64", self.install("x86", *SHOW_SETTINGS).stdout)
        self.assertRestored()

        # An unfinished backup is not used
        self.write("var/backups/tensor-apt/sources/ubuntu.sources", "unfinished")
        self.assertEqual(self.install("", "--restore").returncode, 0)
        self.assertRestored()

    def test_existing_settings(self):
        # Settings of the user are kept, even if the installer needs the same ones
        self.write("var/lib/dpkg/arch", "amd64\narm64\n")
        self.write("var/lib/dpkg/status", INSTALLED_PACKAGE)
        self.write("etc/apt/sources.list.d/ubuntu-ports.sources", "# Added by the user\n")
        self.original = self.settings()

        self.assertIn("libffi-dev:arm64\n", self.install("arm64", *SHOW_SETTINGS).stdout)
        self.assertRestored()
        self.assertIn("libexample:arm64\n", self.settings())


if __name__ == "__main__":
    unittest.main()
