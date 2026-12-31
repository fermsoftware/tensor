""" Tests for the metadata files of a wheel (utils/metadata.py). """

import unittest

from email import message_from_bytes

from support import ProjectTestCase
from tensor.utils.metadata import find_license_files, make_entry_points, make_metadata


class MetadataTest(ProjectTestCase):

    def load_project(self, lines):
        self.write("core.c")
        return self.load('[project]\nname = "My.Pkg"\nversion = "1.0"\n' + lines +
                         '\n[tool.tensor]\npackage = "pkg"\n'
                         '[[tool.tensor.extensions]]\nname = "pkg._core"\nsources = ["core.c"]\n')

    def metadata(self, lines=""):
        return message_from_bytes(make_metadata(self.load_project(lines)))

    def test_fields(self):
        metadata = self.metadata()
        self.assertEqual(metadata.keys(), ["Metadata-Version", "name", "version"])
        self.assertEqual(metadata["Name"], "My.Pkg")
        self.assertEqual(metadata["Version"], "1.0")

        for line, field, value in [
            ('description = "A package"', "Summary", "A package"),
            ('requires-python = ">=3.12"', "Requires-Python", ">=3.12"),
            ('keywords = ["a", "b"]', "Keywords", "a,b"),
            ('classifiers = ["Programming Language :: C"]', "Classifier", "Programming Language :: C"),
            ('urls = { Home = "https://example.com" }', "Project-URL", "Home, https://example.com"),
        ]:
            with self.subTest(line=line):
                self.assertEqual(self.metadata(line)[field], value)

        # Invalid values are rejected instead of being written to the wheel.
        for line in ('requires-python = "abc"', 'dependencies = ["a b"]', 'description = "a\\nb"'):
            with self.subTest(line=line):
                self.assertRaises(ExceptionGroup, self.metadata, line)

    def test_people(self):
        def people(value):
            metadata = self.metadata(f'authors = {value}\nmaintainers = {value}')
            self.assertEqual(metadata["Maintainer"], metadata["Author"])
            self.assertEqual(metadata["Maintainer-Email"], metadata["Author-Email"])
            return metadata["Author"], metadata["Author-Email"]

        self.assertEqual(people('[]'), (None, None))
        self.assertEqual(people('[{ name = "A" }]'), ("A", None))
        self.assertEqual(people('[{ email = "a@example.com" }]'), (None, "a@example.com"))
        self.assertEqual(people('[{ name = "A", email = "a@example.com" }]'), (None, "A <a@example.com>"))
        self.assertEqual(people('[{ name = "A" }, { name = "B" }]'), ("A, B", None))
        self.assertEqual(people('[{ name = "A" }, { name = "B", email = "b@example.com" }]'),
                         ("A", "B <b@example.com>"))

    def test_readme(self):
        def readme(value):
            metadata = self.metadata(f'readme = {value}')
            # The text comes after a blank line, so it cannot add fields.
            self.assertEqual(metadata.get_all("Name"), ["My.Pkg"])
            return metadata["Description-Content-Type"], metadata.get_payload(decode=True).decode("utf-8")

        text = "# สวัสดี\n\nName: other\n"
        for name in ("README.md", "README.rst", "README.txt", "README"):
            self.write(name, text)

        self.assertEqual(readme('"README.md"'), ("text/markdown", text))
        self.assertEqual(readme('"README.rst"'), ("text/x-rst", text))
        self.assertEqual(readme('"README.txt"'), ("text/plain", text))
        self.assertEqual(readme('{ file = "README", content-type = "text/markdown" }'), ("text/markdown", text))
        self.assertEqual(readme('{ text = "Name: other", content-type = "text/plain" }'),
                         ("text/plain", "Name: other"))

        self.assertRaisesRegex(ValueError, "content-type", readme, '"README"')
        self.assertRaisesRegex(ValueError, "content-type", readme, '{ text = "a" }')
        self.assertRaisesRegex(ValueError, "content-type", readme, '{ content-type = "text/plain" }')
        self.assertRaises(FileNotFoundError, readme, '"missing.md"')

    def test_license(self):
        self.write("terms.txt", "The terms")

        self.assertEqual(self.metadata('license = "MIT"')["License-Expression"], "MIT")
        self.assertEqual(self.metadata('license = "mit or apache-2.0"')["License-Expression"], "MIT OR Apache-2.0")
        # The older table form
        self.assertEqual(self.metadata('license = { text = "Custom" }')["License"], "Custom")
        self.assertEqual(self.metadata('license = { file = "terms.txt" }')["License"], "The terms")

        self.assertRaises(ExceptionGroup, self.metadata, 'license = "My own license"')

    def test_license_files(self):
        def license_files(line=""):
            return [path.as_posix() for path in find_license_files(self.load_project(line))]

        self.assertEqual(license_files(), [])

        for name in ("LICENSE", "LICENCE.txt", "NOTICE", "AUTHORS.md", "COPYING", "licenses/zlib.txt"):
            self.write(name)
        self.assertEqual(sorted(license_files()), ["AUTHORS.md", "COPYING", "LICENCE.txt", "LICENSE", "NOTICE"])
        self.assertEqual(license_files('license-files = []'), [])
        self.assertEqual(license_files('license-files = ["LICENSE", "licenses/*"]'), ["LICENSE", "licenses/zlib.txt"])
        self.assertEqual(self.metadata('license-files = ["licenses/*"]')["License-File"], "licenses/zlib.txt")

        self.assertRaisesRegex(ValueError, "does not match any file", license_files, 'license-files = ["missing"]')

        # A project in another directory of the repository
        self.root = self.root.joinpath("packages", "python")
        self.assertEqual(license_files('license-files = ["../../LICENSE"]'), ["../../LICENSE"])
        self.assertEqual(self.metadata('license-files = ["../../LICENSE"]')["License-File"], "LICENSE")
        self.assertEqual(self.metadata('license-files = ["../../licenses/*"]')["License-File"], "licenses/zlib.txt")
        self.write("LICENSE")
        self.assertEqual(license_files('license-files = ["LICENSE", "../python/LICENSE"]'), ["LICENSE"])
        self.assertRaisesRegex(ValueError, "same path in the wheel",
                               license_files, 'license-files = ["LICENSE", "../../LICENSE"]')

    def test_dependencies(self):
        def dependencies(value):
            return self.metadata(f'dependencies = {value}').get_all("Requires-Dist")

        self.assertIsNone(dependencies('[]'))
        self.assertEqual(dependencies('["a", "b>=1.0"]'), ["a", "b>=1.0"])
        self.assertEqual(dependencies("[\"a; os_name == 'nt'\"]"), ['a; os_name == "nt"'])

    def test_optional_dependencies(self):
        def optional(value):
            metadata = self.metadata(f'optional-dependencies = {value}')
            return metadata.get_all("Provides-Extra"), metadata.get_all("Requires-Dist")

        self.assertEqual(optional('{ test = ["a", "b>=1.0"] }'),
                         (["test"], ['a; extra == "test"', 'b>=1.0; extra == "test"']))
        self.assertEqual(optional('{ x = ["a"], y = ["a"] }'),
                         (["x", "y"], ['a; extra == "x"', 'a; extra == "y"']))
        self.assertEqual(optional('{ test = [] }'), (["test"], None))
        self.assertEqual(optional('{ test = ["a[b]"] }'), (["test"], ['a[b]; extra == "test"']))
        # Existing markers are kept together
        self.assertEqual(optional("{ test = [\"a; os_name == 'nt' or os_name == 'posix'\"] }"),
                         (["test"], ['a; (os_name == "nt" or os_name == "posix") and extra == "test"']))
        # A URL must be separated from the marker by a space
        self.assertEqual(optional('{ test = ["a @ https://example.com/a.zip"] }'),
                         (["test"], ['a @ https://example.com/a.zip ; extra == "test"']))

    def test_entry_points(self):
        def entry_points(lines):
            return make_entry_points(self.load_project(lines))

        self.assertEqual(entry_points(''), "")
        self.assertEqual(entry_points('scripts = {}'), "")
        self.assertEqual(entry_points('scripts = { a = "pkg:a", b = "pkg:b" }'),
                         "[console_scripts]\na = pkg:a\nb = pkg:b\n")
        self.assertEqual(entry_points('gui-scripts = { a = "pkg:a" }'), "[gui_scripts]\na = pkg:a\n")
        self.assertEqual(entry_points('scripts = { a = "pkg:a" }\nentry-points = { "x.plugins" = { b = "pkg:b" } }'),
                         "[console_scripts]\na = pkg:a\n\n[x.plugins]\nb = pkg:b\n")


if __name__ == "__main__":
    unittest.main()
