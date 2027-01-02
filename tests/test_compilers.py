""" Tests for the commands given to the compilers (compilers/). """

import os
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import DEFAULT, patch

from support import ProjectTestCase, WINDOWS
from tensor.android.build import build_android, setup_android_env
from tensor.apple.build import build_apple, setup_apple_env
from tensor.cli import parse_args
from tensor.compilers import get_compiler, parse_defines, parse_undefines
from tensor.compilers.msvc import find_msvc_compiler, find_msvc_linker
from tensor.linux.build import setup_linux_env
from tensor.models import Arch, CompileConfig, LinkConfig, Platform


NDK = Path("/ndk")

PROJECT = """
[project]
name = "a"
version = "1"

[tool.tensor]
package = "a"

[[tool.tensor.extensions]]
name = "a._core"
sources = ["a.c"]
"""


def config(cls=CompileConfig, optimize=None, debug=False, perf=False, **kwargs):
    return cls(SimpleNamespace(optimize=optimize, debug=debug, perf=perf), **kwargs)


def cxx_config(std="c++17"):
    options = config()
    options.options.project = SimpleNamespace(cxx_std=std)
    return options


def compiler(platform, arch=Arch.arm64, **kwargs):
    if platform in (Platform.macOS, Platform.iOS):
        # Without an SDK, the compiler asks `xcrun` for it
        kwargs = {"_platform_name": platform, "sdk": "sdk", **kwargs}
    return get_compiler(platform, arch, **kwargs)


class CompilersTest(ProjectTestCase):

    def test_executable(self):
        def executable(*args, **kwargs):
            return compiler(*args, **kwargs).executable

        self.assertEqual(executable(Platform.Linux, Arch.x86), "i686-linux-gnu-gcc")
        self.assertEqual(executable(Platform.Linux, Arch.x86_64), "x86_64-linux-gnu-gcc")
        self.assertEqual(executable(Platform.Linux, Arch.armv7a), "arm-linux-gnueabihf-gcc")
        self.assertEqual(executable(Platform.Linux, Arch.arm64), "aarch64-linux-gnu-gcc")
        self.assertEqual(executable(Platform.macOS), "clang")
        self.assertEqual(executable(Platform.iOS), "clang")

        directory = "/ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
        self.assertEqual(executable(Platform.Android, Arch.x86, android_ndk=NDK),
                         f"{directory}/i686-linux-android24-clang")
        self.assertEqual(executable(Platform.Android, Arch.x86_64, android_ndk=NDK),
                         f"{directory}/x86_64-linux-android24-clang")
        # Not the same name as the host, which is arm-linux-androideabi
        self.assertEqual(executable(Platform.Android, Arch.armv7a, android_ndk=NDK),
                         f"{directory}/armv7a-linux-androideabi24-clang")
        self.assertEqual(executable(Platform.Android, Arch.arm64, android_ndk=NDK, android_api=30),
                         f"{directory}/aarch64-linux-android30-clang")

        for platform in (Platform.Linux, Platform.Android):
            with self.subTest(platform=platform), self.assertRaisesRegex(ValueError, "not supported"):
                executable(platform, Arch.All)

    def test_cxx(self):
        def command(platform, name, std="c++17"):
            return compiler(platform, android_ndk=NDK).compile_command(name, Path("a.o"), cxx_config(std))

        directory = "/ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
        for platform, cc, cxx in ((Platform.Linux, "aarch64-linux-gnu-gcc", "aarch64-linux-gnu-g++"),
                                  (Platform.macOS, "clang", "clang++"),
                                  (Platform.iOS, "clang", "clang++"),
                                  (Platform.Android, f"{directory}/aarch64-linux-android24-clang",
                                   f"{directory}/aarch64-linux-android24-clang++")):
            with self.subTest(platform=platform):
                for name in ("a.cpp", "a.cc", "a.cxx"):
                    self.assertEqual(command(platform, name)[0], cxx)
                    self.assertIn("-std=c++17", command(platform, name))
                self.assertIn("-std=c++23", command(platform, "a.cpp", "c++23"))
                # C files do not change
                self.assertEqual(command(platform, "a.c")[0], cc)
                self.assertNotIn("-std=c++17", command(platform, "a.c"))

                # The C compiler does not link the C++ runtime
                link = compiler(platform, android_ndk=NDK).link_command
                self.assertEqual(link(["a.o"], "a.so", config(LinkConfig, cxx=True))[0], cxx)
                self.assertEqual(link(["a.o"], "a.so", config(LinkConfig))[0], cc)

        # Only Android has no C++ runtime
        for platform in (Platform.Linux, Platform.macOS, Platform.iOS, Platform.Android):
            flags = compiler(platform).link_flags(config(LinkConfig, cxx=True))
            self.assertEqual("-static-libstdc++" in flags, platform == Platform.Android)
        self.assertNotIn("-static-libstdc++", compiler(Platform.Android).link_flags(config(LinkConfig)))

    def test_apple_target(self):
        def target(platform, arch=Arch.arm64, **kwargs):
            return compiler(platform, arch, **kwargs).base_flags()

        sdk = ["-isysroot", "sdk", "-target"]
        self.assertEqual(target(Platform.macOS), [*sdk, "arm64-apple-darwin"])
        self.assertEqual(target(Platform.macOS, Arch.x86_64, deployment_target="12.0"),
                         [*sdk, "x86_64-apple-darwin", "-mmacosx-version-min=12.0"])
        # On iOS, the version is a part of the target
        self.assertEqual(target(Platform.iOS), [*sdk, "arm64-apple-ios"])
        self.assertEqual(target(Platform.iOS, deployment_target="15.0"), [*sdk, "arm64-apple-ios15.0"])
        self.assertEqual(target(Platform.iOS, Arch.x86_64, deployment_target="15.0", simulator=True),
                         [*sdk, "x86_64-apple-ios15.0-simulator"])

        # Used for both steps
        clang = compiler(Platform.iOS, deployment_target="15.0")
        self.assertIn("arm64-apple-ios15.0", clang.compile_command("a.c", Path("a.o"), config()))
        self.assertIn("arm64-apple-ios15.0", clang.link_command(["a.o"], "a.so", config(LinkConfig)))

    def test_apple_sdk(self):
        def sdk(platform, **kwargs):
            with patch("tensor.compilers.clang.run_command") as run:
                run.return_value.stdout = "/sdk\n"
                flags = compiler(platform, sdk=None, **kwargs).base_flags()
            self.assertEqual(flags[:2], ["-isysroot", "/sdk"])
            return run.call_args.args[0]

        self.assertEqual(sdk(Platform.macOS), ["xcrun", "--sdk", "macosx", "--show-sdk-path"])
        self.assertEqual(sdk(Platform.iOS), ["xcrun", "--sdk", "iphoneos", "--show-sdk-path"])
        self.assertEqual(sdk(Platform.iOS, simulator=True), ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"])

    @unittest.skipIf(WINDOWS, "The script needs a POSIX shell")
    def test_apple_env(self):
        self.write("bin/xcrun", '#!/bin/sh\necho "/default/$2"\n').chmod(0o755)
        sdk = self.root / "sdk"
        sdk.mkdir()

        def env(platform, host, sdk=None):
            path = f"{self.root / 'bin'}:{os.environ['PATH']}"
            with patch("tensor.apple.build.logger"), patch.dict(os.environ, PATH=path):
                return setup_apple_env(platform, host, self.root, sdk=sdk)

        for platform, host, name in ((Platform.macOS, "arm64-apple-darwin", "macosx"),
                                     (Platform.iOS, "arm64-apple-ios13.0", "iphoneos"),
                                     (Platform.iOS, "arm64-apple-ios13.0-simulator", "iphonesimulator")):
            with self.subTest(host=host):
                self.assertEqual(env(platform, host)["SDKROOT"], f"/default/{name}")
                custom = env(platform, host, sdk)
                self.assertEqual(custom["SDKROOT"], str(sdk))
                for flags in ("CFLAGS", "CXXFLAGS", "LDFLAGS"):
                    self.assertIn(f"-isysroot {sdk}", custom[flags])
                self.assertRaisesRegex(RuntimeError, "environment", env, platform, host, Path("/missing"))

    @unittest.skipIf(WINDOWS, "The scripts need a POSIX shell")
    def test_prefix(self):
        # The shell must not run any part of the path
        injected = self.root / "injected"
        prefix = Path(f"root; touch '{injected}';")

        with patch("tensor.android.build.logger"), patch("tensor.apple.build.logger"):
            self.assertRaises(RuntimeError, setup_android_env, "aarch64-linux-android", 24, Path("/missing"),
                              Path("/my tools"), prefix)
            self.assertRaises(RuntimeError, setup_apple_env, Platform.macOS, "arm64-apple-darwin", prefix,
                              sdk=Path("/missing"))
        self.assertFalse(injected.exists())

    def test_apple_build_sdk(self):
        project = self.write("pyproject.toml", PROJECT)
        self.write("a.c")

        def sdk(*args):
            names = ("logger", "PythonConfig", "Manifest", "get_platform", "write_manifest", "download_dependencies",
                     "setup_apple_env", "configure_apple", "make_apple", "build_target")
            with patch.multiple("tensor.apple.build", **dict.fromkeys(names, DEFAULT)) as mocks:
                build_apple(parse_args(["-C", str(project), *args, "build", "--arch", "arm64"]))
                return mocks["setup_apple_env"].call_args.kwargs["sdk"]

        for platform in ("macOS", "iOS"):
            with self.subTest(platform=platform):
                self.assertIsNone(sdk(platform))
                self.assertEqual(sdk(platform, "--sdk", str(self.root)), self.root)

    def test_compile_command(self):
        options = config(include_dirs=["a", "b"], define_macros=[("A", None), ("B", "1"), ("C", "")],
                         undef_macros=["D"])
        for platform in (Platform.Linux, Platform.Android, Platform.macOS, Platform.iOS):
            with self.subTest(platform=platform):
                cc = compiler(platform)
                self.assertEqual(cc.compile_command("a.c", Path("a.o"), options), [
                    cc.executable, *cc.compile_flags(options), "-Ia", "-Ib", "-DA", "-DB=1", "-DC=", "-UD",
                    "-MMD", "-MF", "a.o.d", "-c", "a.c", "-o", "a.o"])

        for platform in (Platform.Linux, Platform.Android):
            with self.subTest(platform=platform):
                flags = compiler(platform).compile_flags(config())
                self.assertIn("-fPIC", flags)
                self.assertIn("-DNDEBUG", flags)

    def test_compile_flags(self):
        # Checks only the flags that depend on the options
        def flags(platform, **kwargs):
            cc = compiler(platform)
            default = cc.compile_flags(config())
            return [flag for flag in cc.compile_flags(config(**kwargs)) if flag not in default]

        for platform in (Platform.Linux, Platform.Android, Platform.macOS, Platform.iOS):
            with self.subTest(platform=platform):
                self.assertIn("-O2", compiler(platform).compile_flags(config()))
                self.assertEqual(flags(platform, debug=True), ["-g"])
                self.assertEqual(flags(platform, perf=True), ["-fno-omit-frame-pointer"])
                if not WINDOWS:
                    self.assertEqual(flags(platform, optimize="O2"), [])
                    self.assertEqual(flags(platform, optimize="O0"), ["-O0"])
                    self.assertEqual(flags(platform, optimize="O3"), ["-O3"])
                    self.assertEqual(flags(platform, optimize="Osize"), ["-Os"])
                    self.assertEqual(flags(platform, optimize="Ofast"), ["-Ofast"])

    def test_sysroot(self):
        gcc = compiler(Platform.Linux, sysroot=Path("/my root"))
        flag = f"--sysroot={Path('/my root')}"
        self.assertIn(flag, gcc.compile_command("a.c", Path("a.o"), config()))
        self.assertIn(flag, gcc.link_command(["a.o"], "a.so", config(LinkConfig)))

        gcc = compiler(Platform.Linux, sysroot=None)
        command = gcc.compile_command("a.c", Path("a.o"), config()) + gcc.link_command([], "a.so", config(LinkConfig))
        self.assertNotIn("--sysroot", " ".join(command))

        # CPython is built with the same one
        with (patch("tensor.linux.build.run_command") as run, patch("tensor.linux.build.is_native", return_value=True),
              patch("tensor.linux.build.logger")):
            run.return_value.stdout = "export CC='gcc'\n"
            setup_linux_env("host", Path("/my root"))
            self.assertIn(f"; SYSROOT='{Path('/my root')}'; . ", run.call_args.args[0])
            setup_linux_env("host")
            self.assertNotIn("SYSROOT", run.call_args.args[0])

    @unittest.skipIf(WINDOWS, "The script needs a POSIX shell")
    def test_android_env(self):
        ndk = self.root / "my ndk"
        tools = ndk / "toolchains/llvm/prebuilt/linux-x86_64/bin"
        for name in ("llvm-ar", "llvm-as", "ld", "llvm-nm", "llvm-ranlib", "llvm-readelf", "llvm-strip",
                     "aarch64-linux-android24-clang", "aarch64-linux-android24-clang++"):
            self.write(tools / name)

        with patch("tensor.android.build.logger"):
            env = setup_android_env("aarch64-linux-android", 24, ndk, Path("/my tools"))
            self.assertEqual(env["ANDROID_NDK"], str(ndk))
            self.assertEqual(env["ANDROID_HOME"], "/my tools/cmdline-tools")
            # CPython and the extensions are built with the same compiler
            self.assertEqual(env["CC"], compiler(Platform.Android, android_ndk=ndk).executable)

            with self.assertRaisesRegex(RuntimeError, "Android environment"):
                setup_android_env("aarch64-linux-android", 24, Path("/missing"), Path("/my tools"))

    def test_android_downloads(self):
        project = self.write("pyproject.toml", PROJECT)
        self.write("a.c")
        tools = self.root / "tools"

        def downloads(*args):
            with (patch("tensor.android.build.download_httpx"), patch("tensor.android.build.check_sha256"),
                  patch("tensor.android.build.logger"),
                  patch("tensor.android.build.PythonConfig"), patch("tensor.android.build.Manifest"),
                  patch("tensor.android.build.get_archs", return_value=()),
                  patch("tensor.android.build.extract_archive") as extract):
                build_android(parse_args(["-C", str(project), "--toolchain-dir", str(tools), "Android", *args, "build"]))
                return [call.args[1] for call in extract.call_args_list]

        self.assertEqual(downloads(), [tools / "cmdline-tools", tools / "ndk-tools"])
        # The NDK of the user is not replaced or downloaded again
        self.assertEqual(downloads("--android-ndk", "ndk"), [tools / "cmdline-tools"])

    def test_link_command(self):
        options = config(LinkConfig, library_dirs=["a"], libraries=["m", "z"])
        for platform in (Platform.Linux, Platform.Android, Platform.macOS, Platform.iOS):
            with self.subTest(platform=platform):
                cc = compiler(platform)
                self.assertEqual(cc.link_command(["a.o", "b.o"], "a.so", options), [
                    cc.executable, *cc.link_flags(options), "a.o", "b.o", "-La", "-lm", "-lz", "-o", "a.so"])
                self.assertIn("-shared", cc.link_flags(options))
        # Devices with 16 KB pages do not load a module that is aligned to 4 KB
        self.assertIn("-Wl,-z,max-page-size=16384", compiler(Platform.Android).link_flags(options))

        # The Python that loads the module has the missing symbols
        self.assertIn("-Wl,-undefined,dynamic_lookup", compiler(Platform.macOS).link_flags(options))
        self.assertNotIn("-Wl,-undefined,dynamic_lookup", compiler(Platform.iOS).link_flags(options))

    @patch("tensor.compilers.msvc.find_msvc_linker", return_value="link.exe")
    @patch("tensor.compilers.msvc.find_msvc_compiler", return_value="cl.exe")
    def test_msvc(self, *mocks):
        cc = compiler(Platform.Windows)
        self.assertEqual(cc.object_suffix, ".obj")

        options = config(include_dirs=["a"], define_macros=[("A", None), ("B", "1")], undef_macros=["C"])
        self.assertEqual(cc.compile_command("a.c", Path("a.obj"), options), [
            "cl.exe", *cc.compile_flags(options), "/Ia", "/DA", "/DB=1", "/UC",
            "/sourceDependencies", str(cc.dependency_file(Path("a.obj"))), "/Tca.c", "/Foa.obj"])

        def command(name, std="c++17"):
            return cc.compile_command(name, Path("a.obj"), cxx_config(std))

        self.assertIn("/Tpa.cpp", command("a.cpp"))
        self.assertIn("/EHsc", command("a.cc"))
        self.assertIn("/std:c++17", command("a.cxx"))
        self.assertIn("/std:c++latest", command("a.cpp", "c++23"))
        self.assertNotIn("/std:c++17", command("a.c"))

        options = config(LinkConfig, library_dirs=["a"], libraries=["m", "z.lib", "Z.LIB"], export_symbols=("f",))
        self.assertEqual(cc.link_command(["a.obj"], Path("a.pyd"), options), [
            "link.exe", *cc.link_flags(options), "/LIBPATH:a", "m.lib", "z.lib", "Z.LIB", "/EXPORT:f",
            "a.obj", "/OUT:a.pyd", "/IMPLIB:a.lib"])
        self.assertIn("/DLL", cc.link_flags(options))
        self.assertNotIn("/DEBUG", cc.link_flags(options))
        self.assertIn("/DEBUG", cc.link_flags(config(LinkConfig, debug=True)))

        flags = cc.compile_flags(config())
        self.assertIn("/Od", flags)
        self.assertIn("/DNDEBUG", flags)
        flags = cc.compile_flags(config(debug=True, perf=True))
        # In the object files, because a separate file would be created in the current directory
        self.assertIn("/Z7", flags)
        self.assertIn("/Oy-", flags)
        self.assertNotIn("/DNDEBUG", flags)
        if WINDOWS:
            self.assertIn("/Od", cc.compile_flags(config(optimize="O0")))
            # MSVC has no /O3 or /Os level
            self.assertIn("/O2", cc.compile_flags(config(optimize="O3")))
            self.assertIn("/O1", cc.compile_flags(config(optimize="Osize")))

    def test_vswhere(self):
        for name in ("cl.exe", "link.exe"):
            self.write(f"vs/VC/Tools/MSVC/14.40.1/bin/Hostx64/arm64/{name}")
        tools = self.root.joinpath("vs/VC/Tools/MSVC/14.40.1/bin/Hostx64/arm64")
        vswhere = self.write("vswhere.exe")

        # It is used even in a Visual Studio prompt, which sets the directory
        with (patch("tensor.compilers.msvc.WINDOWS_VSROOT", self.root.joinpath("other")),
              patch("tensor.compilers.msvc.subprocess.check_output") as run):
            run.return_value = str(self.root.joinpath("vs")).encode()
            cc = compiler(Platform.Windows, vswhere=vswhere)
            self.assertEqual(cc.executable, str(tools.joinpath("cl.exe")))
            self.assertEqual(cc.linker, str(tools.joinpath("link.exe")))
            self.assertEqual(run.call_args.args[0][0], str(vswhere))

        missing = self.root.joinpath("missing.exe")
        for find in (find_msvc_compiler, find_msvc_linker):
            self.assertRaisesRegex(FileNotFoundError, "missing.exe", find, Arch.arm64, missing)

    def test_read_dependencies(self):
        def read(platform, content):
            cc = compiler(platform)
            output = self.root.joinpath("a.o")
            self.assertEqual(cc.read_dependencies(output), [])
            cc.dependency_file(output).write_text(content, encoding="utf-8")
            return [path.as_posix() for path in cc.read_dependencies(output)]

        self.assertEqual(read(Platform.Linux, "a.o: a.c b.h \\\n  my\\ dir/c.h\n"), ["a.c", "b.h", "my dir/c.h"])
        compiler(Platform.Linux).dependency_file(self.root.joinpath("a.o")).unlink()
        self.assertEqual(read(Platform.Windows, '{"Data": {"Source": "a.c", "Includes": ["b.h", "my dir/c.h"]}}'),
                         ["a.c", "b.h", "my dir/c.h"])

    def test_parse_defines(self):
        self.assertEqual(parse_defines([]), [])
        self.assertEqual(parse_defines(["A", "B=1", "C="]), [("A", None), ("B", "1"), ("C", "")])
        self.assertEqual(parse_defines(["A=b=c"]), [("A", "b=c")])
        self.assertEqual(parse_undefines(["A", "B"]), ["A", "B"])


if __name__ == "__main__":
    unittest.main()
