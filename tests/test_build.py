""" Tests for compiling, linking and rebuilding extension modules (common/).

    The modules are built with the real compiler of this machine and imported
    by the Python that runs the tests.
"""

import ast
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import unittest

from pathlib import Path
from unittest.mock import patch

from support import ProjectTestCase
from tensor.cli import parse_args
from tensor.common import build_target
from tensor.compilers.msvc import find_msvc_compiler
from tensor.models import Arch, Platform
from tensor.platforms import get_platform
from tensor.utils import run_command
from tensor.utils.detector import detect_arch, detect_platform


WINDOWS = sys.platform == "win32"

# Every module has a tuple with the values that were compiled into it.
MODULE = """
#include <Python.h>
#include "value.h"

#ifndef MACRO
#define MACRO 0
#endif

int shared(void);

static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "module"};

PyMODINIT_FUNC PyInit_%s(void)
{
    PyObject *m = PyModule_Create(&module);
    if (m != NULL)
        PyModule_AddObject(m, "values", Py_BuildValue("(iii)", VALUE, MACRO, shared()));
    return m;
}
"""

SHARED = """
#ifndef SHARED
#define SHARED 1
#endif

int shared(void) { return SHARED; }
"""

PROJECT = """
[project]
name = "pkg"
version = "1.0"

[tool.tensor]
package = "pkg"
sources = ["src/shared.c"]
include-dirs = ["include"]
%s

[[tool.tensor.extensions]]
name = "pkg._core"
sources = ["src/core.c"]
define-macros = ["MACRO=5"]

[[tool.tensor.extensions]]
name = "pkg.sub._util"
sources = ["src/util.c"]
"""

EVERYTHING = (["core", "shared", "util"], ["_core", "_util"])
NOTHING = ([], [])


def find_platform():
    arch = Arch(detect_arch())
    if WINDOWS and find_msvc_compiler(arch) is None:
        raise unittest.SkipTest("Visual Studio is not installed")

    platform = get_platform(Platform(detect_platform()), arch)
    if not WINDOWS and shutil.which(platform.compiler.executable) is None:
        raise unittest.SkipTest(f"{platform.compiler.executable} is not installed")
    if not Path(sysconfig.get_path("include"), "Python.h").is_file():
        raise unittest.SkipTest("The header files of Python are not installed")
    return platform


class BuildTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        self.platform = platform = find_platform()

        # Use the running Python instead of building CPython.
        platform.extension_dir = self.extension_dir
        platform.abi_tag = lambda *args: ".pyd" if WINDOWS else ".so"
        platform.python_include_dir = lambda *args: [sysconfig.get_path("include")]
        platform.python_library_dir = lambda *args: os.path.join(sys.base_prefix, "libs" if WINDOWS else "lib")
        platform.python_library_name = lambda *args: "python3" if WINDOWS else "m"

        self.write("src/core.c", MODULE % "_core")
        self.write("src/util.c", MODULE % "_util")
        self.write("src/shared.c", SHARED)
        self.write("include/value.h", '#include "nested.h"\n')
        self.write("include/nested.h", "#define VALUE 10\n")
        self.changed = []
        self.project_file = "pyproject.toml"
        self.configure()

    def extension_dir(self, *parts, ensure_dir=True):
        path = self.root.joinpath("build", *parts)
        if ensure_dir:
            path.mkdir(parents=True, exist_ok=True)
        return path

    def configure(self, line=""):
        self.write("pyproject.toml", PROJECT % line)

    def build(self, *args):
        """ Builds the project and returns the names of the compiled and linked files. """

        # Make the existing files older, so that every later change is newer
        # than the last build no matter how fast the test runs.
        for path in self.root.rglob("*"):
            if path.is_file():
                mtime = path.stat().st_mtime - 10
                os.utime(path, (mtime, mtime))
        for name in self.changed:
            os.utime(self.root.joinpath(name))
        self.changed.clear()

        compiled, linked = [], []

        def run(names, pattern):
            def _run(command, **kwargs):
                names.extend(re.findall(pattern, "\n".join(map(str, command)), re.MULTILINE))
                return run_command(command, **kwargs, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return _run

        options = parse_args(["-C", f"{self.root}/{self.project_file}", self.platform.name.value, "build", *args])

        with (patch("tensor.common.compile.run_command", run(compiled, r"(\w+)\.(?:c|cpp)$")),
              patch("tensor.common.link.run_command", run(linked, r"(\w+)\.(?:pyd|so)$"))):
            build_target(self.platform, self.root.joinpath("build"), options)

        return sorted(compiled), sorted(linked)

    def change(self, name, content):
        self.write(name, content)
        self.changed.append(name)

    def values(self, name):
        """ Imports a built module in a new process and returns its values. """

        code = f"import {name} as module; print(module.values)"
        output = subprocess.check_output([sys.executable, "-B", "-c", code], cwd=self.extension_dir("extensions"))
        return ast.literal_eval(output.decode())

    def test_compile(self):
        self.assertEqual(self.build(), EVERYTHING)
        self.assertEqual(self.values("pkg._core"), (10, 5, 1))
        # The macros of an extension do not reach the others
        self.assertEqual(self.values("pkg.sub._util"), (10, 0, 1))

        # Macros from pyproject.toml and the command line
        self.configure('define-macros = ["SHARED=2"]')
        self.build()
        self.assertEqual(self.values("pkg._core"), (10, 5, 2))
        self.build("-D", "SHARED=3", "-D", "MACRO=4")
        self.assertEqual(self.values("pkg.sub._util"), (10, 4, 3))

        # Errors
        self.change("src/core.c", "#error\n")
        self.assertRaisesRegex(RuntimeError, r"Failed to compile '.*core\.c'", self.build)
        self.change("src/core.c", '#include "missing.h"\n')
        self.assertRaisesRegex(RuntimeError, r"Failed to compile '.*core\.c'", self.build)

    def test_limited_api(self):
        api = "#ifdef Py_LIMITED_API\n#define API Py_LIMITED_API\n#else\n#define API 0\n#endif\n"
        self.write("src/core.c", api + (MODULE % "_core").replace("MACRO, shared", "API, shared"))

        self.build()
        self.assertEqual(self.values("pkg._core"), (10, 0, 1))
        # Everything is built again for another version
        self.assertEqual(self.build("--cpython-version", "3.12", "--py-limited-api"), EVERYTHING)
        self.assertEqual(self.values("pkg._core"), (10, 0x03090000, 1))
        self.assertEqual(self.build("--cpython-version", "3.12", "--py-limited-api", "3.12"), EVERYTHING)
        self.assertEqual(self.values("pkg._core"), (10, 0x030C0000, 1))

    def test_compile_same_source(self):
        # Two extensions can use one file with different macros.
        source = (MODULE % "NAME").replace("PyInit_NAME", "INIT(NAME)")
        self.write("src/core.c", "#define JOIN(a, b) a##b\n#define INIT(name) JOIN(PyInit_, name)\n" + source)
        self.write("pyproject.toml", """
            [project]
            name = "pkg"
            version = "1.0"
            [tool.tensor]
            package = "pkg"
            sources = ["src/shared.c"]
            include-dirs = ["include"]
            [[tool.tensor.extensions]]
            name = "pkg._a"
            sources = ["src/core.c"]
            define-macros = ["NAME=_a", "MACRO=1"]
            [[tool.tensor.extensions]]
            name = "pkg._b"
            sources = ["src/core.c"]
            define-macros = ["NAME=_b", "MACRO=2"]
        """)

        self.assertEqual(self.build(), (["core", "core", "shared"], ["_a", "_b"]))
        self.assertEqual(self.values("pkg._a"), (10, 1, 1))
        self.assertEqual(self.values("pkg._b"), (10, 2, 1))
        self.assertEqual(self.build(), NOTHING)

    def test_compile_cxx(self):
        # `shared` is C++ and uses the C++ runtime, and an extension in C calls it.
        self.write("src/shared.cpp", """
            #include <stdexcept>
            #include <string>
            #include <vector>
            extern "C" int version(void);
            static int destroyed = 0;
            struct Guard { ~Guard() { destroyed = 1; } };
            extern "C" int shared(void)
            {
                std::vector<std::string> names(3, "a");
                try {
                    Guard guard;
                    throw std::runtime_error("error");
                }
                catch (const std::exception &) {
                    return version() + (int)names.size() + destroyed;
                }
            }
        """)
        # The same name in C, which has its own object file
        self.write("src/shared.c", "int version(void) { return 100; }\n")
        self.configure('cxx-std = "c++20"')
        project = self.root.joinpath("pyproject.toml").read_text()
        project = project.replace('["src/shared.c"]', '["src/shared.c", "src/shared.cpp"]')
        self.write("pyproject.toml", project.replace("src/util.c", "src/util.cpp"))
        util = (MODULE % "_util").replace("int shared(void);", 'extern "C" int shared(void);')
        self.write("src/util.cpp", util.replace("VALUE, MACRO", "VALUE, (int)(__cplusplus / 100)"))

        self.assertEqual(self.build(), (["core", "shared", "shared", "util"], ["_core", "_util"]))
        self.assertEqual(self.values("pkg._core"), (10, 5, 104))
        self.assertEqual(self.values("pkg.sub._util"), (10, 2020, 104))
        self.assertEqual(self.build(), NOTHING)

        # Only the C++ files depend on the standard
        self.write("pyproject.toml", self.root.joinpath("pyproject.toml").read_text().replace("c++20", "c++17"))
        self.assertEqual(self.build(), (["shared", "util"], ["_core", "_util"]))
        self.assertEqual(self.values("pkg.sub._util"), (10, 2017, 104))

    def test_compile_parent_directory(self):
        # The project is in another directory than its source files.
        files = {path for path in self.root.rglob("*") if path.is_file()}
        self.write("packages/python/src/core.c", SHARED.replace("SHARED", "OTHER").replace("shared", "other"))
        self.write("packages/python/pyproject.toml", """
            [project]
            name = "pkg"
            version = "1.0"
            [tool.tensor]
            package = "pkg"
            sources = ["../../src/*.c", "src/core.c"]
            exclude = ["../../src/util.c"]
            include-dirs = ["../../include"]
            [[tool.tensor.extensions]]
            name = "pkg._core"
            sources = ["../../src/core.c"]
        """)
        self.project_file = "packages/python/pyproject.toml"

        self.assertEqual(self.build(), (["core", "core", "shared"], ["_core"]))
        self.assertEqual(self.values("pkg._core"), (10, 0, 1))
        self.assertEqual(self.build(), NOTHING)
        self.change("include/nested.h", "#define VALUE 11\n")
        self.assertEqual(self.build()[1], ["_core"])
        self.assertEqual(self.values("pkg._core"), (11, 0, 1))

        # Everything was written to the build directory
        build = self.root.joinpath("build")
        new = {path for path in self.root.rglob("*") if path.is_file() and build not in path.parents} - files
        self.assertEqual({path.relative_to(self.root).as_posix() for path in new},
                         {"packages/python/src/core.c", "packages/python/pyproject.toml"})
        self.assertTrue(build.joinpath("objects/shared/__/__/src").is_dir())

    def test_link(self):
        # Only the selected module
        self.assertEqual(self.build("-m", "_util"), (["shared", "util"], ["_util"]))
        self.assertEqual(self.values("pkg.sub._util"), (10, 0, 1))
        self.assertFalse(self.extension_dir("extensions").joinpath("pkg/_core" + self.platform.abi_tag()).exists())
        # The shared file is not compiled again for the other module
        self.assertEqual(self.build(), (["core"], ["_core"]))
        self.assertEqual(self.values("pkg._core"), (10, 5, 1))

        # Errors
        self.configure('libraries = ["missing_library"]')
        self.assertRaisesRegex(RuntimeError, "Failed to link objects into", self.build)
        # A failed link is tried again
        self.assertRaisesRegex(RuntimeError, "Failed to link objects into", self.build)
        self.configure()
        compiled, linked = self.build()
        self.assertEqual(compiled, [])
        self.assertIn("_core", linked)
        self.assertEqual(self.values("pkg._core"), (10, 5, 1))

    @unittest.skipIf(WINDOWS, "The library is built with GCC or Clang")
    def test_link_static_library(self):
        # GNU ld takes from a static library only what the files before it need
        library = self.write("libs/value.c", "int shared(void) { return 6; }\n")
        cc = self.platform.compiler.executable
        subprocess.check_call([cc, "-fPIC", "-c", str(library), "-o", str(library.with_suffix(".o"))])
        subprocess.check_call(["ar", "rcs", str(library.with_name("libvalue.a")), str(library.with_suffix(".o"))])
        self.write("src/shared.c", "")
        self.configure('libraries = ["value"]\nlibrary-dirs = ["libs"]')

        # Many Pythons on Linux have no libpython, so the modules must not need it
        if self.platform.name == Platform.Linux:
            self.platform.python_library_name = lambda *args: "missing_library"

        self.build()
        self.assertEqual(self.values("pkg._core"), (10, 5, 6))
        self.assertEqual(self.values("pkg.sub._util"), (10, 0, 6))

    @unittest.skipUnless(WINDOWS, "Only MSVC writes the debug information to another file")
    def test_debug(self):
        def symbols():
            return sorted(path.name for path in self.extension_dir("extensions").rglob("*.pdb"))

        existing = set(Path.cwd().glob("*.pdb"))
        self.build()
        self.assertEqual(symbols(), [])
        self.assertEqual(self.build("--debug"), EVERYTHING)
        self.assertEqual(symbols(), ["_core.pdb", "_util.pdb"])
        self.assertEqual(self.values("pkg._core"), (10, 5, 1))
        self.assertEqual(set(Path.cwd().glob("*.pdb")), existing)

    def test_sequential_build(self):
        with patch.object(type(self.platform), "supports_parallel_build", False):
            self.assertEqual(self.build(), EVERYTHING)
            self.assertEqual(self.values("pkg._core"), (10, 5, 1))
            self.assertEqual(self.build(), NOTHING)

    def test_rebuild_sources(self):
        self.assertEqual(self.build(), EVERYTHING)
        self.assertEqual(self.build(), NOTHING)

        self.change("src/core.c", MODULE % "_core")
        self.assertEqual(self.build(), (["core"], ["_core"]))
        # Linked into both modules
        self.change("src/shared.c", "int shared(void) { return 7; }\n")
        self.assertEqual(self.build(), (["shared"], ["_core", "_util"]))
        self.assertEqual(self.values("pkg._core"), (10, 5, 7))
        self.assertEqual(self.values("pkg.sub._util"), (10, 0, 7))
        self.assertEqual(self.build(), NOTHING)

    def test_rebuild_headers(self):
        users = (["core", "util"], ["_core", "_util"])
        self.build()

        self.change("include/value.h", "#define VALUE 20\n")
        self.assertEqual(self.build(), users)
        self.assertEqual(self.values("pkg._core"), (20, 5, 1))

        # A header included by another header
        self.change("include/value.h", '#include "nested.h"\n')
        self.build()
        self.change("include/nested.h", "#define VALUE 30\n")
        self.assertEqual(self.build(), users)
        self.assertEqual(self.values("pkg._core"), (30, 5, 1))

        # A header that nothing includes
        self.change("include/other.h", "")
        self.assertEqual(self.build(), NOTHING)

        # A broken or missing header fails every time until it is repaired
        self.change("include/nested.h", "#error\n")
        self.assertRaises(RuntimeError, self.build)
        self.assertRaises(RuntimeError, self.build)
        self.root.joinpath("include/nested.h").unlink()
        self.assertRaises(RuntimeError, self.build)
        self.change("include/nested.h", "#define VALUE 40\n")
        self.build()
        self.assertEqual(self.values("pkg._core"), (40, 5, 1))
        self.assertEqual(self.values("pkg.sub._util"), (40, 0, 1))
        self.assertEqual(self.build(), NOTHING)

    def test_rebuild_options(self):
        self.build()

        self.assertEqual(self.build("--optimize", "O1"), EVERYTHING)
        self.assertEqual(self.build("--optimize", "O1"), NOTHING)
        self.assertEqual(self.build("-D", "SHARED=9"), EVERYTHING)
        self.assertEqual(self.values("pkg._core"), (10, 5, 9))
        self.assertEqual(self.build(), EVERYTHING)
        self.assertEqual(self.values("pkg._core"), (10, 5, 1))

        # Linker options do not need a compilation
        self.configure('library-dirs = ["libs"]')
        self.assertEqual(self.build(), ([], ["_core", "_util"]))
        self.assertEqual(self.build(), NOTHING)

        # Python would import the module of the old ABI, so only the new one stays
        def modules():
            return sorted(path.name for path in self.extension_dir("extensions").rglob("*")
                          if path.suffix in (".pyd", ".so"))

        suffix = self.platform.abi_tag()
        self.platform.abi_tag = lambda *args: f".abi3{suffix}"
        self.build()
        self.assertEqual(modules(), [f"_core.abi3{suffix}", f"_util.abi3{suffix}"])
        self.platform.abi_tag = lambda *args: suffix
        self.build("-m", "_core")
        self.assertEqual(modules(), [f"_core{suffix}", f"_util.abi3{suffix}"])
        self.build()
        self.assertEqual(modules(), [f"_core{suffix}", f"_util{suffix}"])
        self.assertEqual(self.values("pkg._core"), (10, 5, 1))

        # Deleted output
        self.extension_dir("extensions").joinpath("pkg/_core" + self.platform.abi_tag()).unlink()
        self.assertEqual(self.build(), ([], ["_core"]))


if __name__ == "__main__":
    unittest.main()
