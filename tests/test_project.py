""" Tests for reading the user's pyproject.toml (utils/project.py). """

import unittest

from pathlib import Path

from support import ProjectTestCase
from tensor.models import Arch, Platform
from tensor.utils import load_project


PROJECT = """
[project]
name = "pkg"
version = "1.0"
"""

TOOL = """
[tool.tensor]
package = "pkg"
"""

CORE = """
[[tool.tensor.extensions]]
name = "pkg._core"
sources = ["src/core.c"]
"""

UTIL = """
[[tool.tensor.extensions]]
name = "pkg.sub._util"
sources = ["src/util.c"]
"""


class ProjectTest(ProjectTestCase):

    def setUp(self):
        super().setUp()
        for name in ("src/core.c", "src/util.c", "src/win/a.c", "src/win/b.c",
                     "include/pkg.h", "include/sub/sub.h", ".cache/hidden.c"):
            self.write(name)

    def test_tables(self):
        self.load(PROJECT + TOOL + CORE)

        for content in ("", PROJECT, TOOL + CORE):
            with self.subTest(content=content):
                self.assertRaisesRegex(ValueError, "must contain the", self.load, content)

        # Not valid TOML
        self.assertRaises(ValueError, self.load, "[project")

        self.assertRaises(FileNotFoundError, load_project, self.root.joinpath("missing.toml"), Platform.Linux)

    def test_unknown_keys(self):
        for content, key in [
            (TOOL + 'source = []\n' + CORE, "source"),
            (TOOL + 'include_dirs = []\n' + CORE, "include_dirs"),
            (TOOL + '[tool.tensor.freebsd]\n' + CORE, "freebsd"),
            (TOOL + '[tool.tensor.linux]\npackage = "x"\n' + CORE, "package"),
            (TOOL + CORE + 'macros = []\n', "macros"),
            (TOOL + CORE + 'exclude = []\n', "exclude"),
        ]:
            with self.subTest(content=content):
                self.assertRaisesRegex(ValueError, f"unknown keys: {key}\\.", self.load, PROJECT + content)

        # The tables of all platforms are checked, not only the target's.
        content = PROJECT + TOOL + '[tool.tensor.ios]\nnope = 1\n' + CORE
        self.assertRaisesRegex(ValueError, "unknown keys: nope", self.load, content, Platform.Windows)

    def test_package(self):
        def package(value):
            return self.load(PROJECT + f'[tool.tensor]\npackage = {value}\n' + CORE).package

        self.assertEqual(package('"pkg"'), "pkg")
        self.assertEqual(package('"namespace.pkg"'), "namespace.pkg")

        self.assertRaisesRegex(ValueError, "not a valid Python name", package, '"my-pkg"')
        self.assertRaisesRegex(ValueError, "not a valid Python name", package, '"pkg."')
        self.assertRaisesRegex(ValueError, "non-empty string", package, '""')
        self.assertRaisesRegex(ValueError, "non-empty string", package, '1')

    def test_version(self):
        def version(value):
            return self.load(f'[project]\nname = "pkg"\nversion = "{value}"\n' + TOOL + CORE).version

        self.assertEqual(version("1.0"), "1.0")
        self.assertEqual(version("1.0.0"), "1.0.0")
        # Normalized, because it is used in the file name of the wheel
        self.assertEqual(version("v1.0"), "1.0")
        self.assertEqual(version("1.0-RC1"), "1.0rc1")
        self.assertEqual(version("1.0-1"), "1.0.post1")

        self.assertRaisesRegex(ValueError, "Invalid version", version, "abc")
        self.assertRaisesRegex(ValueError, "Invalid version", version, "1.0 beta x")
        self.assertRaisesRegex(ValueError, "non-empty string", version, "")

    def test_dynamic_version(self):
        def version(pattern, file="include/version.h", dynamic='["version"]'):
            return self.load(f'[project]\nname = "pkg"\ndynamic = {dynamic}\n' + TOOL +
                             f"[tool.tensor.version]\nfile = '{file}'\npattern = '{pattern}'\n" + CORE).version

        self.write("include/version.h", '#define MAJOR 3\n#define VERSION "2.0-rc1"\n#define BAD "x"\n')

        self.assertEqual(version('VERSION "(.+)"'), "2.0rc1")
        self.assertEqual(version(r'MAJOR\s+(\d+)'), "3")

        self.assertRaisesRegex(ValueError, "was not found", version, 'MINOR (.+)')
        self.assertRaisesRegex(ValueError, "exactly one group", version, 'VERSION ".+"')
        self.assertRaisesRegex(ValueError, "exactly one group", version, '(VERSION) "(.+)"')
        self.assertRaisesRegex(ValueError, "not a valid regular expression", version, '(')
        self.assertRaisesRegex(ValueError, "Invalid version", version, 'BAD "(.+)"')
        self.assertRaisesRegex(ValueError, "Only 'version'", version, '(x)', dynamic='["version", "readme"]')
        self.assertRaises(FileNotFoundError, version, '(x)', file="include/missing.h")

        content = '[project]\nname = "pkg"\ndynamic = ["version"]\n' + TOOL + CORE
        self.assertRaisesRegex(ValueError, "must set 'file'", self.load, content)

    def test_extensions(self):
        def names(content):
            return [extension.name for extension in self.load(PROJECT + TOOL + content).extensions]

        self.assertEqual(names(CORE), ["pkg._core"])
        self.assertEqual(names(CORE + UTIL), ["pkg._core", "pkg.sub._util"])

        self.assertRaisesRegex(ValueError, "at least one", names, "")
        self.assertRaisesRegex(ValueError, "at least one", names, "extensions = []")
        self.assertRaisesRegex(ValueError, "more than once", names, CORE + CORE)
        self.assertRaisesRegex(ValueError, "must set 'name'", names, '[[tool.tensor.extensions]]\n')
        self.assertRaisesRegex(ValueError, "not a valid Python name", names, CORE.replace("_core", "my-core"))
        self.assertRaisesRegex(ValueError, "no source files", names, '[[tool.tensor.extensions]]\nname = "a"\n')

    def test_sources(self):
        def sources(value):
            content = f'[[tool.tensor.extensions]]\nname = "pkg._core"\nsources = {value}\n'
            return [path.as_posix() for path in self.load(PROJECT + TOOL + content).extensions[0].sources]

        self.assertEqual(sources('["src/core.c"]'), ["src/core.c"])
        self.assertEqual(sources('["src/util.c", "src/core.c"]'), ["src/util.c", "src/core.c"])
        self.assertEqual(sources('["src/*.c"]'), ["src/core.c", "src/util.c"])
        self.assertEqual(sources('["src/win/*.c"]'), ["src/win/a.c", "src/win/b.c"])
        # Hidden directories are not searched, but can be named
        self.assertEqual(sources('["**/*.c"]'), ["src/core.c", "src/util.c", "src/win/a.c", "src/win/b.c"])
        self.assertEqual(sources('[".cache/hidden.c"]'), [".cache/hidden.c"])
        # No duplicates
        self.assertEqual(sources('["src/core.c", "src/*.c"]'), ["src/core.c", "src/util.c"])

        self.assertRaisesRegex(ValueError, "does not match any file", sources, '["src/missing.c"]')
        self.assertRaisesRegex(ValueError, "does not match any file", sources, '["src/*.c", "lib/*.c"]')
        self.assertRaisesRegex(ValueError, "does not match any file", sources, '["src"]')
        self.assertRaisesRegex(ValueError, "'.c'.*'.cpp', '.cc', '.cxx'", sources, '["include/pkg.h"]')
        self.assertRaisesRegex(ValueError, "must be relative", sources, '["/src/core.c"]')
        self.assertRaisesRegex(ValueError, "must be a list", sources, '"src/core.c"')
        self.assertRaisesRegex(ValueError, "must be a list", sources, '[1]')
        self.assertRaisesRegex(ValueError, "must be a list", sources, '[""]')

    def test_parent_directory(self):
        # The project is in the directory `src/win`.
        def load(lines, sources='["../core.c"]', exclude=()):
            path = self.write("src/win/pyproject.toml", PROJECT + TOOL + lines +
                              f'\n[[tool.tensor.extensions]]\nname = "pkg._core"\nsources = {sources}\n')
            return load_project(path, Platform.Linux, exclude)

        def shared(lines, **kwargs):
            return [path.as_posix() for path in load(lines, **kwargs).shared.sources]

        def sources(value):
            return [path.as_posix() for path in load("", sources=value).extensions[0].sources]

        self.assertEqual(sources('["../core.c"]'), ["../core.c"])
        self.assertEqual(sources('["../../src/*.c"]'), ["../core.c", "../util.c"])
        # The same file in another spelling
        self.assertEqual(sources('["a.c", "../win/a.c", "../../src/win/*.c"]'), ["a.c", "b.c"])
        self.assertRaisesRegex(ValueError, "does not match any file", sources, '["../missing.c"]')

        # Files of an extension are not shared
        every = 'sources = ["../**/*.c"]\n'
        self.assertEqual(shared(every), ["../util.c", "a.c", "b.c"])
        self.assertEqual(shared(every + 'exclude = ["../util.c"]'), ["a.c", "b.c"])
        self.assertEqual(shared(every + 'exclude = ["../../src/util.c", "../win/a.c"]'), ["b.c"])
        self.assertEqual(shared(every, exclude=["../util.c"]), ["a.c", "b.c"])
        # Excluded directories contain only what is inside of them
        self.assertEqual(shared(every + 'exclude = ["."]'), ["../util.c"])
        self.assertEqual(shared('sources = ["../../src/util.c"]\nexclude = ["../win"]'), ["../util.c"])
        self.assertRaisesRegex(ValueError, "no source files", shared, 'exclude = [".."]')

        self.assertEqual(load('package-dir = "../../include"').package_dir, self.root.joinpath("include"))
        self.assertEqual([Path(path).resolve() for path in load('include-dirs = ["../../include"]').shared.include_dirs],
                         [self.root.joinpath("include")])

    def test_shared_sources(self):
        def shared(lines, *args):
            return [path.as_posix() for path in self.load(PROJECT + TOOL + lines + CORE, *args).shared.sources]

        self.assertEqual(shared(''), [])
        self.assertEqual(shared('sources = ["src/util.c"]'), ["src/util.c"])
        # Files of an extension are not shared
        self.assertEqual(shared('sources = ["src/*.c"]'), ["src/util.c"])
        self.assertEqual(shared('sources = ["src/core.c"]'), [])

        # Exclude files, directories and patterns
        every = 'sources = ["src/**/*.c"]\n'
        self.assertEqual(shared(every), ["src/util.c", "src/win/a.c", "src/win/b.c"])
        self.assertEqual(shared(every + 'exclude = ["src/util.c"]'), ["src/win/a.c", "src/win/b.c"])
        self.assertEqual(shared(every + 'exclude = ["src/win"]'), ["src/util.c"])
        self.assertEqual(shared(every + 'exclude = ["**/a.c"]'), ["src/util.c", "src/win/b.c"])
        self.assertEqual(shared(every + 'exclude = ["missing"]'), ["src/util.c", "src/win/a.c", "src/win/b.c"])

        # Patterns from the command line are added
        lines = every + 'exclude = ["src/util.c"]'
        self.assertEqual(shared(lines, Platform.Linux, ["src/win/a.c"]), ["src/win/b.c"])

    def test_include_dirs(self):
        def include_dirs(value):
            config = self.load(PROJECT + TOOL + f'include-dirs = {value}\n' + CORE).shared
            return [Path(path).relative_to(self.root).as_posix() for path in config.include_dirs]

        self.assertEqual(include_dirs('[]'), [])
        self.assertEqual(include_dirs('["include"]'), ["include"])
        self.assertEqual(include_dirs('["include/**"]'), ["include", "include/sub"])

        self.assertRaisesRegex(ValueError, "does not match any directory", include_dirs, '["missing"]')
        self.assertRaisesRegex(ValueError, "does not match any directory", include_dirs, '["include/pkg.h"]')
        self.assertRaisesRegex(ValueError, "must be a list", include_dirs, '"include"')

    def test_platforms(self):
        content = PROJECT + TOOL + """
            define-macros = ["ALL"]
            libraries = ["m"]
            [tool.tensor.windows]
            sources = ["src/win/*.c"]
            define-macros = ["WIN=1"]
            [tool.tensor.linux]
            libraries = ["dl"]
        """ + CORE

        for platform, sources, macros, libraries in [
            (Platform.Windows, 2, ["ALL", "WIN=1"], ["m"]),
            (Platform.Linux, 0, ["ALL"], ["m", "dl"]),
            (Platform.macOS, 0, ["ALL"], ["m"]),
            (Platform.Android, 0, ["ALL"], ["m"]),
            (Platform.iOS, 0, ["ALL"], ["m"]),
        ]:
            with self.subTest(platform=platform):
                shared = self.load(content, platform).shared
                self.assertEqual(len(shared.sources), sources)
                self.assertEqual(shared.define_macros, macros)
                self.assertEqual(shared.libraries, libraries)

    def test_cxx_std(self):
        def cxx_std(line=""):
            return self.load(PROJECT + TOOL + line + CORE).cxx_std

        # The defaults of the compilers differ
        self.assertEqual(cxx_std(), "c++17")
        for std in ("c++14", "c++17", "c++20", "c++23"):
            self.assertEqual(cxx_std(f'cxx-std = "{std}"\n'), std)
        for std in ("c++11", "C++17", "17", "gnu++17"):
            with self.subTest(std=std):
                self.assertRaisesRegex(ValueError, "not a valid C.. standard", cxx_std, f'cxx-std = "{std}"\n')
        self.assertRaisesRegex(ValueError, "non-empty string", cxx_std, "cxx-std = 17\n")

    def test_archs(self):
        def archs(value, platform=Platform.Linux):
            return self.load(PROJECT + TOOL + f"[tool.tensor.linux]\narch = {value}\n" + CORE, platform).archs

        self.assertEqual(self.load(PROJECT + TOOL + CORE).archs, [])
        self.assertEqual(archs('[]'), [])
        self.assertEqual(archs('["x86_64", "arm64"]'), [Arch.x86_64, Arch.arm64])
        self.assertEqual(archs('["all"]'), [Arch.All])
        # Only for its own platform
        self.assertEqual(archs('["x86_64"]', Platform.Windows), [])

        self.assertRaisesRegex(ValueError, r"'mips' in \[tool.tensor.linux\] is not a valid arch", archs, '["mips"]')
        self.assertRaisesRegex(ValueError, "must be a list", archs, '"x86_64"')
        # Every platform supports different ones
        self.assertRaisesRegex(ValueError, "unknown keys: arch", self.load, PROJECT + TOOL + 'arch = ["x86"]\n' + CORE)

    def test_package_dir(self):
        def package_dir(line=""):
            path = self.load(PROJECT + TOOL + line + CORE).package_dir
            return path and path.relative_to(self.root).as_posix()

        # The first directory that exists: package-dir, src/pkg, pkg
        self.assertIsNone(package_dir())
        self.write("pkg/__init__.py")
        self.assertEqual(package_dir(), "pkg")
        self.write("src/pkg/__init__.py")
        self.assertEqual(package_dir(), "src/pkg")
        self.assertEqual(package_dir('package-dir = "include"'), "include")

        self.assertRaisesRegex(ValueError, "does not exist", package_dir, 'package-dir = "missing"')
        self.assertRaisesRegex(ValueError, "does not exist", package_dir, 'package-dir = "src/core.c"')

    def test_package_data(self):
        def package_data(line):
            data = self.load(PROJECT + TOOL + f'[tool.tensor.package-data]\n{line}\n' + CORE).package_data
            return [(path.relative_to(self.root).as_posix(), dest) for path, dest in data]

        self.assertEqual(package_data(''), [])
        self.assertEqual(package_data('"include" = "pkg/include"'), [("include", "pkg/include")])
        self.assertEqual(package_data('"include/pkg.h" = "pkg/pkg.h"'), [("include/pkg.h", "pkg/pkg.h")])

        self.assertRaisesRegex(ValueError, "does not exist", package_data, '"missing" = "pkg/data"')
        self.assertRaisesRegex(ValueError, "inside the package", package_data, '"include" = "../data"')
        self.assertRaisesRegex(ValueError, "inside the package", package_data, '"include" = "/data"')
        self.assertRaisesRegex(ValueError, "non-empty string", package_data, '"include" = ""')

    def test_select(self):
        select = self.load(PROJECT + TOOL + CORE + UTIL).select

        self.assertEqual(select(), ["pkg._core", "pkg.sub._util"])
        self.assertEqual(select(["_core"]), ["pkg._core"])
        self.assertEqual(select(["pkg._core"]), ["pkg._core"])
        self.assertEqual(select(["pkg.sub._util"]), ["pkg.sub._util"])
        # In the order of pyproject.toml, without duplicates
        self.assertEqual(select(["_util", "_core", "pkg._core"]), ["pkg._core", "pkg.sub._util"])

        for name in ("", "core", "_CORE", "sub._util", "pkg"):
            with self.subTest(name=name):
                self.assertRaisesRegex(ValueError, "Choose from: pkg._core, pkg.sub._util", select, [name])
        self.assertRaises(ValueError, select, ["_core", "missing"])


if __name__ == "__main__":
    unittest.main()
