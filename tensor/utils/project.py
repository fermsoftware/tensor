import glob
import re
import tomllib

from pathlib import Path
from typing import Iterable

from packaging.version import Version

from ..models import Arch, ExtensionConfig, Platform, ProjectConfig
from ..configs import CXX_DEFAULT_STANDARD, CXX_STANDARDS, CXX_SUFFIXES

from .path import join_path, relative_path


#: The settings that extension modules can also have individually.
_BUILD_KEYS = ("sources", "include-dirs", "define-macros", "libraries", "library-dirs")

#: The names of the platform tables, such as `[tool.tensor.linux]`.
_PLATFORM_KEYS = tuple(p.value.lower() for p in Platform if p is not Platform.All)

_TOOL_KEYS = ("package", "package-dir", "package-data", "version", "extensions", "exclude", "cxx-std", *_BUILD_KEYS,
              *_PLATFORM_KEYS)


def _check_table(label: str, table: object, keys: Iterable[str]) -> None:
    if not isinstance(table, dict):
        raise ValueError("%s must be a table." % (label, ))

    unknown = [key for key in table if key not in keys]
    if unknown:
        raise ValueError(
            "%s has unknown keys: %s. Valid keys are: %s." % (label, ", ".join(unknown), ", ".join(keys))
        )


def _get_string(label: str, table: dict[str, object], key: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError("%s must set '%s' to a non-empty string." % (label, key))
    return value


def _get_strings(label: str, table: dict[str, object], key: str) -> list[str]:
    value = table.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ValueError("'%s' in %s must be a list of non-empty strings." % (key, label))
    return value


def _check_name(label: str, name: str) -> None:
    if not all(part.isidentifier() for part in name.split(".")):
        raise ValueError("'%s' in %s is not a valid Python name." % (name, label))


def _find(label: str, root: Path, patterns: Iterable[str], excluded: set[Path], *, directories: bool = False) -> list[Path]:
    """
    Finds the files or directories that match the given patterns.

    Names starting with a dot are skipped by wildcards, so the directories in
    which this tool stores its own files are never searched.

    The results are relative to the root, and the excluded paths are absolute.
    """

    result = []

    for pattern in patterns:
        matches = sorted({relative_path(root.joinpath(match), root) for match in glob.glob(pattern, root_dir=root, recursive=True)})
        matches = [m for m in matches if (root.joinpath(m).is_dir() if directories else root.joinpath(m).is_file())]
        if not matches:
            raise ValueError(
                "'%s' in %s does not match any %s." % (pattern, label, "directory" if directories else "file")
            )

        for match in matches:
            path = join_path(root, match)
            if match not in result and not excluded.intersection((path, *path.parents)):
                result.append(match)

    return result


def _find_sources(label: str, root: Path, patterns: Iterable[str], excluded: set[Path]) -> list[Path]:
    for pattern in patterns:
        if Path(pattern).anchor:
            raise ValueError("'%s' in %s must be relative to the project directory." % (pattern, label))

    sources = _find(label, root, patterns, excluded)

    for source in sources:
        if source.suffix not in (".c", *CXX_SUFFIXES):
            raise ValueError(
                "'%s' in %s is not supported. Only C ('.c') and C++ (%s) files can be compiled."
                % (source, label, ", ".join(f"'{suffix}'" for suffix in CXX_SUFFIXES))
            )

    return sources


def _get_cxx_std(label: str, tool: dict[str, object]) -> str:
    if "cxx-std" not in tool:
        return CXX_DEFAULT_STANDARD

    std = _get_string(label, tool, "cxx-std")
    if std not in CXX_STANDARDS:
        raise ValueError(
            "'%s' in %s is not a valid C++ standard. Choose from: %s." % (std, label, ", ".join(CXX_STANDARDS))
        )
    return std


def _get_archs(label: str, table: dict[str, object]) -> list[Arch]:
    names = _get_strings(label, table, "arch")

    for name in names:
        if name not in list(Arch):
            raise ValueError(
                "'%s' in %s is not a valid architecture. Choose from: %s." % (name, label, ", ".join(a.value for a in Arch))
            )

    return [Arch(name) for name in names]


def _read_version(root: Path, project: dict[str, object], tool: dict[str, object]) -> str:
    dynamic = _get_strings("[project]", project, "dynamic")
    if [key for key in dynamic if key != "version"]:
        raise ValueError("Only 'version' can be listed in 'dynamic' in [project].")

    if "version" not in dynamic:
        return str(Version(_get_string("[project]", project, "version")))

    label = "[tool.tensor.version]"
    table = tool.get("version", {})
    _check_table(label, table, ("file", "pattern"))

    path = root.joinpath(_get_string(label, table, "file"))
    try:
        pattern = re.compile(_get_string(label, table, "pattern"))
    except re.error as e:
        raise ValueError("'pattern' in %s is not a valid regular expression: %s." % (label, e)) from e

    if pattern.groups != 1:
        raise ValueError("'pattern' in %s must contain exactly one group." % (label, ))

    found = pattern.search(path.read_text(encoding="utf-8"))
    if found is None:
        raise ValueError("'pattern' in %s was not found in '%s'." % (label, path))

    return str(Version(found.group(1)))


def _find_package_dir(root: Path, package: str, tool: dict[str, object]) -> Path | None:
    if "package-dir" in tool:
        path = join_path(root, _get_string("[tool.tensor]", tool, "package-dir"))
        if not path.is_dir():
            raise ValueError("The 'package-dir' directory '%s' does not exist." % (path, ))
        return path

    for parent in (root.joinpath("src"), root):
        path = parent.joinpath(*package.split("."))
        if path.is_dir():
            return path

    return None


def _find_package_data(root: Path, tool: dict[str, object]) -> list[tuple[Path, str]]:
    result = []
    label = "[tool.tensor.package-data]"
    table = tool.get("package-data", {})
    _check_table(label, table, table)

    for source in table:
        path = root.joinpath(source)
        if not path.exists():
            raise ValueError("'%s' in %s does not exist." % (source, label))

        dest = _get_string(label, table, source)
        if Path(dest).anchor or ".." in Path(dest).parts:
            raise ValueError("'%s' in %s must be a path inside the package." % (dest, label))

        result.append((path, dest))

    return result


def load_project(path: Path, platform: Platform, exclude: Iterable[str] = ()) -> ProjectConfig:
    """
    Reads and validates the project described by a `pyproject.toml` file.

    :param path:
        The path to the `pyproject.toml` file.
    :param platform:
        The target platform, which selects the platform-specific settings.
    :param exclude:
        Additional patterns of files and directories to exclude.

    :return:
        The project configuration.

    :raise FileNotFoundError:
        If the file, or a file it refers to, does not exist.
    :raise ValueError:
        If the configuration is invalid.
    """

    if not path.is_file():
        raise FileNotFoundError(
            "The project file '%s' does not exist." % (path, )
        )

    root = path.resolve().parent
    data = tomllib.loads(path.read_text(encoding="utf-8"))

    project = data.get("project")
    tool = data.get("tool", {}).get("tensor")
    if project is None or tool is None:
        raise ValueError(
            "'%s' must contain the [project] and [tool.tensor] tables." % (path, )
        )

    label = "[tool.tensor]"
    _check_table(label, tool, _TOOL_KEYS)

    for key in _PLATFORM_KEYS:
        _check_table(f"[tool.tensor.{key}]", tool.get(key, {}), ("arch", "exclude", *_BUILD_KEYS))

    platform_key = platform.value.lower()
    platform_table = tool.get(platform_key, {})

    def _merge(key: str) -> list[str]:
        return _get_strings(label, tool, key) + _get_strings(f"[tool.tensor.{platform_key}]", platform_table, key)

    package = _get_string(label, tool, "package")
    _check_name(label, package)

    excluded = {join_path(root, match)
                for pattern in (*_merge("exclude"), *exclude)
                for match in glob.glob(pattern, root_dir=root, recursive=True)}

    tables = tool.get("extensions")
    if not isinstance(tables, list) or not tables:
        raise ValueError("%s must contain at least one [[tool.tensor.extensions]] table." % (label, ))

    def _make_config(label: str, name: str, sources: list[Path], values: dict[str, list[str]]) -> ExtensionConfig:
        include_dirs = _find(label, root, values["include-dirs"], excluded, directories=True)
        return ExtensionConfig(name=name,
                               sources=sources,
                               include_dirs=[str(root.joinpath(d)) for d in include_dirs],
                               define_macros=values["define-macros"],
                               libraries=values["libraries"],
                               library_dirs=[str(root.joinpath(d)) for d in values["library-dirs"]])

    extensions = []

    for table in tables:
        extension_label = "[[tool.tensor.extensions]]"
        _check_table(extension_label, table, ("name", *_BUILD_KEYS))

        name = _get_string(extension_label, table, "name")
        _check_name(extension_label, name)
        if name in [extension.name for extension in extensions]:
            raise ValueError("The extension '%s' is defined more than once." % (name, ))

        extension_label = f"extension '{name}'"
        values = {key: _get_strings(extension_label, table, key) for key in _BUILD_KEYS}
        sources = _find_sources(extension_label, root, values["sources"], excluded)
        if not sources:
            raise ValueError("The extension '%s' has no source files." % (name, ))

        extensions.append(_make_config(extension_label, name, sources, values))

    #: The files of one extension must not be linked into the others.
    own_sources = {source for extension in extensions for source in extension.sources}

    values = {key: _merge(key) for key in _BUILD_KEYS}
    shared_sources = _find_sources(label, root, values["sources"], excluded)
    shared = _make_config(label, "", [s for s in shared_sources if s not in own_sources], values)

    return ProjectConfig(root=root,
                         name=_get_string("[project]", project, "name"),
                         version=_read_version(root, project, tool),
                         package=package,
                         package_dir=_find_package_dir(root, package, tool),
                         package_data=_find_package_data(root, tool),
                         shared=shared,
                         extensions=extensions,
                         cxx_std=_get_cxx_std(label, tool),
                         archs=_get_archs(f"[tool.tensor.{platform_key}]", platform_table),
                         metadata=project)
