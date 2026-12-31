from pathlib import Path

from ..models import Platform, Extension, ExtensionConfig, TargetOption
from ..compilers import parse_defines, parse_undefines
from ..platforms import PlatformBase
from ..python import get_py_limited_api
from ..utils import join_path, short_path


def make_extensions(platform: PlatformBase, options: TargetOption) -> tuple[Extension, list[Extension]]:
    """
    Create the Extension objects for building the selected extension modules.

    :param platform:
        An instance of :class:`PlatformBase` representing the target platform.
    :param options:
        An instance of :class:`TargetOption` containing the build options.
    
    :return:
        An :class:`Extension` with an empty name that holds the shared sources, which
        are compiled once and linked into every extension module, and a list of the
        extension modules to be built.
    """

    project = options.project
    shared = project.shared
    cross_build_dir = options.cross_build_dir

    py_options = options.py_options
    py_limited_api = py_options.py_limited_api

    py_include_dir = platform.python_include_dir(cross_build_dir)

    define_macros = parse_defines([*shared.define_macros, *options.define])
    undef_macros = parse_undefines(options.undefine)

    if py_limited_api:
        define_macros.append(("Py_LIMITED_API", get_py_limited_api(py_limited_api)))

    libraries = list(shared.libraries)
    library_dirs = list(shared.library_dirs)

    #: On macOS and Linux, Python symbols are resolved dynamically at runtime,
    #: so the Python library does not need to be explicitly linked. Many Pythons
    #: on Linux do not even have it as a shared library.
    if platform.name not in (Platform.macOS, Platform.Linux):
        library_dirs.append(platform.python_library_dir(cross_build_dir))
        libraries.append(platform.python_library_name(cross_build_dir, bool(py_limited_api)))

    def _make_extension(config: ExtensionConfig) -> Extension:
        #: The settings of the extension itself come before the shared ones.
        own = config is not shared
        _, _, symbol = config.name.rpartition(".")

        return Extension(
            name=config.name,
            sources=[short_path(join_path(project.root, source)) for source in config.sources],
            include_dirs=[short_path(path) for path in map(Path, [
                *(config.include_dirs if own else []), *shared.include_dirs, *options.include_dirs, *py_include_dir
            ])],
            library_dirs=[*(config.library_dirs if own else []), *library_dirs],
            libraries=[*(config.libraries if own else []), *libraries],
            define_macros=[*define_macros, *(parse_defines(config.define_macros) if own else [])],
            undef_macros=undef_macros,
            export_symbols=(f"PyInit_{symbol}", ),
            py_limited_api=bool(py_limited_api)
        )

    return _make_extension(shared), [_make_extension(config) for config in project.extensions
                                     if config.name in options.module]
