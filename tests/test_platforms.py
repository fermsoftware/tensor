""" Tests for the names used on each platform (platforms/). """

import unittest

from unittest.mock import patch

from support import PlatformTestCase, WINDOWS
from tensor.models import Arch, Platform
from tensor.platforms import get_platform
from tensor.utils import Manifest, write_manifest


class PlatformsTest(PlatformTestCase):

    def platform(self, name, arch, **kwargs):
        # Without an SDK, the Apple compiler asks `xcrun` for it
        return get_platform(name, arch, **{"sdk": "sdk", **kwargs})

    def test_host(self):
        def host(*args, **kwargs):
            return self.platform(*args, **kwargs).host

        self.assertEqual(host(Platform.Windows, Arch.x86), "win32")
        self.assertEqual(host(Platform.Windows, Arch.x86_64), "amd64")
        self.assertEqual(host(Platform.Windows, Arch.arm64), "arm64")

        self.assertEqual(host(Platform.Linux, Arch.x86), "i686-linux-gnu")
        self.assertEqual(host(Platform.Linux, Arch.x86_64), "x86_64-linux-gnu")
        self.assertEqual(host(Platform.Linux, Arch.armv7a), "arm-linux-gnueabihf")
        self.assertEqual(host(Platform.Linux, Arch.arm64), "aarch64-linux-gnu")

        self.assertEqual(host(Platform.Android, Arch.x86), "i686-linux-android")
        self.assertEqual(host(Platform.Android, Arch.x86_64), "x86_64-linux-android")
        self.assertEqual(host(Platform.Android, Arch.armv7a), "arm-linux-androideabi")
        self.assertEqual(host(Platform.Android, Arch.arm64), "aarch64-linux-android")

        self.assertEqual(host(Platform.macOS, Arch.x86_64), "x86_64-apple-darwin")
        self.assertEqual(host(Platform.macOS, Arch.arm64), "arm64-apple-darwin")

        self.assertEqual(host(Platform.iOS, Arch.arm64), "arm64-apple-ios")
        self.assertEqual(host(Platform.iOS, Arch.arm64, simulator=True), "arm64-apple-ios-simulator")
        self.assertEqual(host(Platform.iOS, Arch.x86_64, simulator=True), "x86_64-apple-ios-simulator")

    def test_wheel_tag(self):
        def tag(name, arch, environment={}, **kwargs):
            platform = self.platform(name, arch, **kwargs)
            write_manifest(platform.manifest_file, Manifest({
                "python": {"tag": "cp313", "abi": "abi3"}, "environment": environment}))
            return platform.wheel_tag

        self.assertEqual(tag(Platform.Windows, Arch.x86), "cp313-abi3-win32")
        self.assertEqual(tag(Platform.Windows, Arch.x86_64), "cp313-abi3-win_amd64")
        self.assertEqual(tag(Platform.Windows, Arch.arm64), "cp313-abi3-win_arm64")

        # The packer fills in the manylinux version
        self.assertEqual(tag(Platform.Linux, Arch.x86), "cp313-abi3-{manylinux}_i686")
        self.assertEqual(tag(Platform.Linux, Arch.x86_64), "cp313-abi3-{manylinux}_x86_64")
        self.assertEqual(tag(Platform.Linux, Arch.armv7a), "cp313-abi3-{manylinux}_armv7l")
        self.assertEqual(tag(Platform.Linux, Arch.arm64), "cp313-abi3-{manylinux}_aarch64")

        api = {"api": 24}
        self.assertEqual(tag(Platform.Android, Arch.x86, api), "cp313-abi3-android_24_x86")
        self.assertEqual(tag(Platform.Android, Arch.x86_64, api), "cp313-abi3-android_24_x86_64")
        self.assertEqual(tag(Platform.Android, Arch.armv7a, api), "cp313-abi3-android_24_armeabi_v7a")
        self.assertEqual(tag(Platform.Android, Arch.arm64, api), "cp313-abi3-android_24_arm64_v8a")

        target = {"deployment_target": "15.4"}
        self.assertEqual(tag(Platform.macOS, Arch.x86_64), "cp313-abi3-macosx_10_9_x86_64")
        self.assertEqual(tag(Platform.macOS, Arch.arm64), "cp313-abi3-macosx_11_0_arm64")
        # Since macOS 11, pip accepts only the minor version 0
        self.assertEqual(tag(Platform.macOS, Arch.arm64, target), "cp313-abi3-macosx_15_0_arm64")
        self.assertEqual(tag(Platform.macOS, Arch.arm64, {"deployment_target": "12"}), "cp313-abi3-macosx_12_0_arm64")
        self.assertEqual(tag(Platform.macOS, Arch.x86_64, {"deployment_target": "10.15"}),
                         "cp313-abi3-macosx_10_15_x86_64")
        self.assertEqual(tag(Platform.macOS, Arch.x86_64, {"deployment_target": "10.13.6"}),
                         "cp313-abi3-macosx_10_13_x86_64")

        self.assertEqual(tag(Platform.iOS, Arch.arm64), "cp313-abi3-ios_13_0_arm64_iphoneos")
        self.assertEqual(tag(Platform.iOS, Arch.arm64, target), "cp313-abi3-ios_15_4_arm64_iphoneos")
        self.assertEqual(tag(Platform.iOS, Arch.arm64, {"deployment_target": "15"}),
                         "cp313-abi3-ios_15_0_arm64_iphoneos")
        self.assertEqual(tag(Platform.iOS, Arch.arm64, {"deployment_target": "15.4.1"}),
                         "cp313-abi3-ios_15_4_arm64_iphoneos")
        self.assertEqual(tag(Platform.iOS, Arch.x86_64, simulator=True), "cp313-abi3-ios_13_0_x86_64_iphonesimulator")

    @unittest.skipUnless(WINDOWS, "Other systems have another layout")
    def test_include_dir_windows(self):
        def include_dirs(arch):
            return self.platform(Platform.Windows, arch).python_include_dir(self.cross_build_dir)

        # CPython 3.13 has `pyconfig.h` in the directory of the architecture
        with patch("tensor.platforms.base._win_include_dirs", return_value=["Include", "PC"]):
            self.assertEqual(include_dirs(Arch.x86), ["Include", "PC", str(self.cross_build_dir / "win32")])
            self.assertEqual(include_dirs(Arch.x86_64), ["Include", "PC", str(self.cross_build_dir / "amd64")])
            self.assertEqual(include_dirs(Arch.arm64), ["Include", "PC", str(self.cross_build_dir / "arm64")])

    @unittest.skipUnless(WINDOWS, "The suffix comes from the Windows interpreter")
    def test_abi_tag_windows(self):
        def suffix(arch, **kwargs):
            return self.platform(Platform.Windows, arch).abi_tag(self.cross_build_dir, **kwargs)

        # The interpreter that is asked is always the one of this machine
        config = (".cp313-win_amd64.pyd", "cp313-win_amd64")
        with patch("tensor.platforms.base._win_abi_config", return_value=config):
            self.assertEqual(suffix(Arch.x86), ".cp313-win32.pyd")
            self.assertEqual(suffix(Arch.x86_64), ".cp313-win_amd64.pyd")
            self.assertEqual(suffix(Arch.arm64), ".cp313-win_arm64.pyd")
            self.assertEqual(suffix(Arch.x86, py_limited_api=True), ".pyd")

        with patch("tensor.platforms.base._win_abi_config", return_value=("", "")):
            self.assertEqual(suffix(Arch.x86), "")

    @unittest.skipIf(WINDOWS, "The suffix comes from the files of a Unix build")
    def test_abi_tag_unix(self):
        platform = self.platform(Platform.Linux, Arch.arm64)
        self.assertEqual(platform.abi_tag(self.cross_build_dir), "")

        self.write("cross-build/Linux/aarch64-linux-gnu/lib/python3.13/_sysconfigdata__linux_.py", """
build_time_vars = {
    "EXT_SUFFIX": ".cpython-313-aarch64-linux-gnu.so",
    "SOABI": "cpython-313-aarch64-linux-gnu",
}
""")
        self.assertEqual(platform.abi_tag(self.cross_build_dir), ".cpython-313-aarch64-linux-gnu.so")
        self.assertEqual(platform.abi_tag(self.cross_build_dir, py_limited_api=True), ".abi3.so")
        # Another architecture has its own build
        other = self.platform(Platform.Linux, Arch.x86_64)
        self.assertEqual(other.abi_tag(self.cross_build_dir), "")

    def test_suffixes(self):
        def suffixes(name):
            platform = self.platform(name, Arch.arm64)
            return platform.library_suffix(), platform.executable_suffix()

        self.assertEqual(suffixes(Platform.Windows), (".dll", ".exe"))
        self.assertEqual(suffixes(Platform.Linux), (".so", ""))
        self.assertEqual(suffixes(Platform.Android), (".so", ""))
        self.assertEqual(suffixes(Platform.macOS), (".dylib", ""))
        self.assertEqual(suffixes(Platform.iOS), (".dylib", ""))


if __name__ == "__main__":
    unittest.main()
