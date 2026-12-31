from pathlib import Path

from packaging.metadata import Metadata
from packaging.requirements import Requirement

from ..models import ProjectConfig

from .path import relative_path


#: The content types of README files, by file suffix.
_CONTENT_TYPES = {
    ".md": "text/markdown",
    ".rst": "text/x-rst",
    ".txt": "text/plain"
}

#: The license files to include if the project does not list any.
_LICENSE_PATTERNS = ("LICEN[CS]E*", "COPYING*", "NOTICE*", "AUTHORS*")


def license_dest(path: Path) -> str:
    """
    Returns the path of a license file in the `licenses` directory of a wheel.

    :param path:
        The path relative to the project root.

    :return:
        The path without its `..` parts, which are not allowed in a wheel.
    """

    return "/".join(part for part in path.parts if part != "..")


def find_license_files(project: ProjectConfig) -> list[Path]:
    """
    Finds the license files of the project.

    :param project:
        The project to package.

    :return:
        The paths, relative to the project root.

    :raise ValueError:
        If a pattern in `license-files` does not match any file, or if two files
        would have the same path in the wheel.
    """

    patterns = project.metadata.get("license-files")
    result = []

    for pattern in _LICENSE_PATTERNS if patterns is None else patterns:
        matches = sorted(relative_path(path, project.root) for path in project.root.glob(pattern) if path.is_file())
        if not matches and patterns is not None:
            raise ValueError(
                "'%s' in 'license-files' does not match any file." % (pattern, )
            )
        result.extend(match for match in matches if match not in result)

    dests = {}
    for path in result:
        other = dests.setdefault(license_dest(path), path)
        if other != path:
            raise ValueError(
                "'%s' and '%s' in 'license-files' would have the same path in the wheel." % (other, path)
            )

    return result


def _read_readme(project: ProjectConfig) -> dict[str, str]:
    readme = project.metadata.get("readme")
    if readme is None:
        return {}

    if isinstance(readme, str):
        readme = {"file": readme}

    content_type = readme.get("content-type")

    if "file" in readme:
        path = project.root.joinpath(readme["file"])
        text = path.read_text(encoding="utf-8")
        content_type = content_type or _CONTENT_TYPES.get(path.suffix.lower())
    else:
        text = readme.get("text")

    if text is None or content_type is None:
        raise ValueError(
            "'readme' in [project] must set 'file' or 'text', and 'content-type' if the file suffix is unknown."
        )

    return {"description": text, "description_content_type": content_type}


def _split_people(people: list[dict[str, str]]) -> tuple[str, str]:
    names = [p["name"] for p in people if "email" not in p]
    emails = [f"{p['name']} <{p['email']}>" if "name" in p else p["email"] for p in people if "email" in p]
    return ", ".join(names), ", ".join(emails)


def make_metadata(project: ProjectConfig) -> bytes:
    """
    Creates the contents of the `METADATA` file from the `[project]` table.

    :param project:
        The project to package.

    :return:
        The contents of the file.

    :raise ExceptionGroup:
        If the metadata is invalid.
    """

    table = project.metadata

    raw = {
        "metadata_version": "2.4",
        "name": project.name,
        "version": project.version,
        "summary": table.get("description"),
        "keywords": table.get("keywords"),
        "classifiers": table.get("classifiers"),
        "requires_python": table.get("requires-python"),
        "project_urls": table.get("urls"),
        "license_files": [license_dest(path) for path in find_license_files(project)],
        **_read_readme(project)
    }

    raw["author"], raw["author_email"] = _split_people(table.get("authors", []))
    raw["maintainer"], raw["maintainer_email"] = _split_people(table.get("maintainers", []))

    license = table.get("license")
    if isinstance(license, str):
        raw["license_expression"] = license
    elif license is not None:
        #: The older table form, which contains either `text` or `file`.
        raw["license"] = license.get("text") or project.root.joinpath(license["file"]).read_text(encoding="utf-8")

    requires = list(table.get("dependencies", []))
    extras = table.get("optional-dependencies", {})

    for extra, dependencies in extras.items():
        for dependency in dependencies:
            requirement = Requirement(dependency)
            marker = f"extra == '{extra}'"
            if requirement.marker is not None:
                marker = f"({requirement.marker}) and {marker}"
            requirement.marker = None
            #: A space is required between a URL and the marker.
            requires.append(f"{requirement} ; {marker}")

    raw["requires_dist"] = requires
    raw["provides_extra"] = list(extras)

    metadata = Metadata.from_raw({key: value for key, value in raw.items() if value}).as_rfc822().as_bytes()

    #: twine only accepts this spelling. It is the first field, so the README is not changed.
    return metadata.replace(b"metadata-version", b"Metadata-Version", 1)


def make_entry_points(project: ProjectConfig) -> str:
    """
    Creates the contents of the `entry_points.txt` file.

    :param project:
        The project to package.

    :return:
        The contents of the file, or an empty string if there are no entry points.
    """

    groups = {
        "console_scripts": project.metadata.get("scripts", {}),
        "gui_scripts": project.metadata.get("gui-scripts", {}),
        **project.metadata.get("entry-points", {})
    }

    return "\n".join(f"[{group}]\n" + "".join(f"{name} = {value}\n" for name, value in entries.items())
                     for group, entries in groups.items() if entries)
