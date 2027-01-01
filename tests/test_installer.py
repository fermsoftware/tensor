""" Tests for the Linux cross-compiler installer (shells/installers/ and linux/cross.py).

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
from unittest.mock import patch

from support import DATA_DIR, TESTS_DIR, ProjectTestCase
from tensor.configs import SHELLS_DIR
from tensor.linux.cross import needs_cross_dependencies
from tensor.models import Arch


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

CROSS_PACKAGES = (
    ("gcc-aarch64-linux-gnu", "amd64"), ("g++-aarch64-linux-gnu", "amd64"), ("binutils-aarch64-linux-gnu", "amd64"),
    ("libffi-dev", "arm64"), ("libreadline-dev", "arm64"), ("liblzma-dev", "arm64"), ("libzstd-dev", "arm64"),
    ("zlib1g-dev", "arm64")
)


class CrossDependenciesTest(ProjectTestCase):

    def test_needs_cross_dependencies(self):
        def needs(arch=Arch.arm64, host="aarch64-linux-gnu", sysroot=None, machine="x86_64", system="ubuntu",
                  version="24.04", tools=("sudo", ), installed_for=None):
            with patch("platform.machine", return_value=machine), \
                 patch("platform.freedesktop_os_release", return_value={"ID": system, "VERSION_ID": version}), \
                 patch("shutil.which", side_effect=lambda tool: tool if tool in tools else None), \
                 patch.dict(os.environ, {"TENSOR_CROSS_ARCH": installed_for or ""}):
                return needs_cross_dependencies(arch, host, self.root, sysroot)

        self.assertTrue(needs())
        self.assertTrue(needs(Arch.armv7a, "arm-linux-gnueabihf"))
        self.assertTrue(needs(Arch.x86, "i686-linux-gnu"))
        self.assertFalse(needs(Arch.x86_64, "x86_64-linux-gnu"))

        # The installer only supports Ubuntu 24.04 on x86_64
        self.assertFalse(needs(system="debian", version="13"))
        self.assertFalse(needs(version="26.04"))
        self.assertFalse(needs(Arch.x86_64, "x86_64-linux-gnu", machine="aarch64"))
        self.assertFalse(needs(tools=()))
        with patch("platform.freedesktop_os_release", side_effect=OSError), patch("platform.machine", return_value="x86_64"):
            self.assertFalse(needs_cross_dependencies(Arch.arm64, "aarch64-linux-gnu", self.root))

        # The user has the libraries somewhere else
        self.assertFalse(needs(sysroot=self.root))
        # The user runs the build through the installer
        self.assertFalse(needs(installed_for="arm64"))
        self.assertTrue(needs(installed_for="x86"))

        # The compiler alone is not enough to build CPython, only to build extensions
        compiler = ("sudo", "aarch64-linux-gnu-gcc", "aarch64-linux-gnu-g++")
        self.assertTrue(needs(tools=compiler))
        with patch("tensor.linux.cross.is_python_built", return_value=True):
            self.assertFalse(needs(tools=compiler))
            self.assertTrue(needs())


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

    def start(self, *command, arch="", stdin=None):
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
                                stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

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
        result = self.install("", "--restore")
        self.assertEqual(result.returncode, 0)
        self.assertIn("nothing to restore", result.stderr)
        self.assertRestored()

        # The next installation restores the settings before it changes them
        self.install_and_crash()
        self.assertNotIn("arm64", self.install("x86", *SHOW_SETTINGS).stdout)
        self.assertRestored()

        # An unfinished backup is not used
        self.write("var/backups/tensor-apt/sources/ubuntu.sources", "unfinished")
        self.assertEqual(self.install("", "--restore").returncode, 0)
        self.assertRestored()

    def test_apt_restore(self):
        command = (sys.executable, "-m", "tensor", "Linux", "apt-restore")

        with patch.dict(os.environ, {"PYTHONPATH": str(TESTS_DIR.parent)}):
            self.install_and_crash()
            result = self.run_command(*command)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("settings were restored", result.stderr)
            self.assertRestored()

            self.assertIn("nothing to restore", self.run_command(*command).stderr)

            # Not while a build uses the settings
            result = self.install("arm64", *command)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Another cross-compilation setup is running", result.stderr)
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

    def test_installed_packages(self):
        # Nothing is changed if the user already has every package
        self.write("var/lib/dpkg/arch", "amd64\narm64\n")
        self.write("var/lib/dpkg/status", "".join(
            INSTALLED_PACKAGE.replace("libexample", name).replace("arm64", arch) for name, arch in CROSS_PACKAGES
        ))
        self.original = self.settings()
        self.assertEqual(self.install("arm64", *SHOW_SETTINGS).stdout, self.original)
        self.assertRestored()

        # Unless they are left over from a run that did not finish
        self.write("var/lib/dpkg/arch")
        self.write("var/lib/dpkg/status")
        self.original = self.settings()
        self.install_and_crash()
        self.install("arm64", "true")
        self.assertRestored()

    def start_build(self, action, stdin=None):
        with patch.dict(os.environ, {"PYTHONPATH": str(TESTS_DIR.parent)}):
            return self.start(sys.executable, Path(SANDBOX_DIR, "build.py"), self.root, action, stdin=stdin)

    @unittest.skipUnless(needs_cross_dependencies(Arch.arm64, "aarch64-linux-gnu", Path("missing")),
                         "requires Ubuntu 24.04 on x86_64")
    def test_build(self):
        # The settings are changed during the build, and restored right after it
        stdout, stderr = self.start_build("succeed").communicate(timeout=30)
        during, after = stdout.split("After the build\n")
        self.assertIn("libffi-dev:arm64\n", during, stderr)
        self.assertIn("http://ports.ubuntu.com/", during)
        self.assertEqual(after, self.original)
        self.assertRestored()

        process = self.start_build("fail")
        self.assertIn("RuntimeError: The build failed", process.communicate(timeout=30)[1])
        self.assertRestored()

        # The build does not start without the packages
        self.write("no-packages")
        process = self.start_build("succeed")
        stdout, stderr = process.communicate(timeout=30)
        self.assertNotIn("http://archive.ubuntu.com/", stdout)
        self.assertIn("RuntimeError: Failed to install", stderr)
        self.assertRestored()
        self.root.joinpath("no-packages").unlink()

        # Ctrl+C
        started = self.root.joinpath("started")
        process = self.start_build("wait", stdin=subprocess.PIPE)
        while not started.exists() and process.poll() is None:
            time.sleep(0.05)
        self.assertNotEqual(self.settings(), self.original)
        os.killpg(process.pid, signal.SIGINT)
        self.assertIn("KeyboardInterrupt", process.communicate(timeout=30)[1])
        self.assertRestored()

        # The installer also allows a build that installs the packages itself
        with patch.dict(os.environ, {"PYTHONPATH": str(TESTS_DIR.parent)}):
            result = self.install("arm64", sys.executable, Path(SANDBOX_DIR, "build.py"), self.root, "succeed")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRestored()


if __name__ == "__main__":
    unittest.main()
