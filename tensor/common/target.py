
import sys

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterable

from ..models import Extension, TargetOption, CompileConfig, LinkConfig
from ..compilers import is_cxx_source
from ..platforms import PlatformBase
from ..utils import ensure_dir, get_workers

from .extension import make_extensions
from .compile import compile_source
from .link import link_extension


def make_compile_configs(extensions: Iterable[Extension], options: TargetOption,
                         env: dict[str, str] | None = None) -> Iterable[CompileConfig]:
    """
    Creates a list of :class:`CompileConfig` instances for the given extensions and options.

    :param extensions:
        An iterable of :class:`Extension` instances representing the extensions to be built.
    :param options:
        An instance of :class:`TargetOption` containing the options for building the extensions.
    :param env:
        Environment variables to be used during compilation.

    :return:
        A list of :class:`CompileConfig` instances, one for each extension.
    """

    return [CompileConfig(options=options,
                          include_dirs=extension.include_dirs,
                          define_macros=extension.define_macros,
                          undef_macros=extension.undef_macros,
                          env=env) 
            for extension in extensions]


def make_link_configs(extensions: Iterable[Extension], options: TargetOption,
                      env: dict[str, str] | None = None) -> Iterable[LinkConfig]:
    """
    Creates a list of :class:`LinkConfig` instances for the given extensions and options.

    :param extensions:
        An iterable of :class:`Extension` instances representing the extensions to be built.
    :param options:
        An instance of :class:`TargetOption` containing the options for building the extensions.
    :param env:
        Environment variables to be used during linking.

    :return:
        A list of :class:`LinkConfig` instances, one for each extension.
    """

    return [LinkConfig(options=options,
                       library_dirs=extension.library_dirs,
                       libraries=extension.libraries,
                       export_symbols=extension.export_symbols,
                       cxx=any(map(is_cxx_source, [*extension.sources, *options.project.shared.sources])),
                       env=env)
            for extension in extensions]


def _parallel_build(platform: PlatformBase, shared: Extension, extensions: list[Extension],
                    compile_configs: Iterable[CompileConfig], link_configs: Iterable[LinkConfig],
                    jobs: int | None = None) -> None:
    """
    Performs a parallel build of the given extensions using the specified compile and link configurations.

    :param platform:
        An instance of :class:`PlatformBase` representing the target platform.
    :param shared:
        An instance of :class:`Extension` holding the sources linked into every extension.
    :param extensions:
        A list of :class:`Extension` instances representing the extensions to be built.
    :param compile_configs:
        An iterable of :class:`CompileConfig` instances corresponding to the shared sources,
        followed by the extensions.
    :param link_configs:
        An iterable of :class:`LinkConfig` instances corresponding to the extensions.
    :param jobs:
        The number of parallel jobs to use for the build. If None, the default number of 
        workers will be used.
    """

    workers = get_workers(jobs)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [
            [executor.submit(compile_source, platform, extension, source, config) for source in extension.sources]
            for extension, config in zip([shared, *extensions], compile_configs)
        ]

        #: The object files of each extension, in a fixed order so that the
        #: link command stays the same between builds.
        shared_objects, *objects = [[future.result() for future in group] for group in futures]

        link_futures = [
            executor.submit(link_extension, platform, extension, [*own_objects, *shared_objects], config)
            for extension, own_objects, config in zip(extensions, objects, link_configs)
        ]

        for future in as_completed(link_futures):
            future.result()


def _sequence_build(platform: PlatformBase, shared: Extension, extensions: list[Extension],
                    compile_configs: Iterable[CompileConfig], link_configs: Iterable[LinkConfig]) -> None:
    """
    Performs a sequential build of the given extensions using the specified compile and link configurations.

    :param platform:
        An instance of :class:`PlatformBase` representing the target platform.
    :param shared:
        An instance of :class:`Extension` holding the sources linked into every extension.
    :param extensions:
        A list of :class:`Extension` instances representing the extensions to be built.
    :param compile_configs:
        An iterable of :class:`CompileConfig` instances corresponding to the shared sources,
        followed by the extensions.
    :param link_configs:
        An iterable of :class:`LinkConfig` instances corresponding to the extensions.
    """

    #: The object files of each extension.
    shared_objects, *objects = [
        [compile_source(platform, extension, source, config) for source in extension.sources]
        for extension, config in zip([shared, *extensions], compile_configs)
    ]

    for extension, own_objects, config in zip(extensions, objects, link_configs):
        link_extension(platform, extension, [*own_objects, *shared_objects], config)


def build_target(platform: PlatformBase, build_dir: Path, options: TargetOption) -> None:
    """
    Build the target extensions for the specified platform.

    :param platform:
        An instance of :class:`PlatformBase` representing the target platform.
    :param build_dir:
        The directory where the build process will take place.
    :param options:
        An instance of :class:`TargetOption` containing the options for
        building the target extensions.
    """

    #: Ensure that the build directory exists before starting 
    #: the build process.
    ensure_dir(build_dir)

    #: The shared sources and the extension modules to build.
    shared, extensions = make_extensions(platform, options)

    env = platform.compiler.env if sys.platform == "win32" else None

    compile_configs = make_compile_configs([shared, *extensions], options, env)
    link_configs = make_link_configs(extensions, options, env)

    if platform.supports_parallel_build:
        _parallel_build(platform, shared, extensions, compile_configs, link_configs, options.jobs)
    else:
        _sequence_build(platform, shared, extensions, compile_configs, link_configs)
