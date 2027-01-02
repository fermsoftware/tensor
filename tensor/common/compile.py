
import subprocess

from pathlib import Path

from ..models import CompileConfig, Extension
from ..platforms import PlatformBase
from ..utils import (
    ensure_dir,
    join_command,
    is_same_command,
    is_up_to_date,
    relative_path,
    remove_file,
    run_command,
    logger
)


def compile_source(platform: PlatformBase, extension: Extension, source: str, config: CompileConfig) -> Path:
    """
    Compiles the specified source file into an object file for the given platform.

    :param platform:
        An instance of :class:`PlatformBase` representing the target platform.
    :param extension:
        An instance of :class:`Extension` representing the extension module that uses the source file.
    :param source:
        The path to the source file to compile.
    :param config:
        An instance of :class:`CompileConfig` containing the configuration for compiling the source file.

    :raises RuntimeError:
        If the compilation process fails, a :class:`RuntimeError` is raised with details about the failure.
    """

    compiler = platform.compiler

    #: The directory where the compiled object files will be stored. Extensions
    #: can compile the same file with different settings, so each has its own.
    if extension.name:
        build_dir = platform.extension_dir("objects", "extensions", extension.name)
    else:
        build_dir = platform.extension_dir("objects", "shared")

    source = Path(source)
    relative = relative_path(source.absolute(), config.options.project.root)

    #: Files outside of the project directory get `__` instead of `..`, like in
    #: CMake, because their object files must stay in the build directory.
    object_dir = build_dir.joinpath(*("__" if part == ".." else part for part in relative.parent.parts))

    #: The name of the object file corresponding to the source file. It keeps the
    #: suffix, because `core.c` and `core.cpp` can be in the same directory.
    object_name = source.name + compiler.object_suffix
    object_path = object_dir.joinpath(object_name)

    #: Ensure that the directory for the object file exists before compiling.
    ensure_dir(object_path.parent)

    cmd = compiler.compile_command(source, object_path, config)

    #: The command that produced the existing object file.
    record = object_path.with_name(f"{object_name}.command")
    dependencies = compiler.read_dependencies(object_path)

    if dependencies and is_up_to_date([source, *dependencies], object_path) and is_same_command(cmd, record):
        return object_path

    #: Only a successful run saves its command, so a failed one is retried.
    remove_file(record)

    logger.command(cmd)

    try:
        run_command(cmd, env=config.env, verbose=logger.verbose)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to compile '%s' with compiler '%s'." % (source, compiler.name.value)
        ) from e

    record.write_text(join_command(cmd), encoding="utf-8")

    return object_path