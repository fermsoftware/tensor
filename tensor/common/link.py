
import sys
import subprocess

from pathlib import Path

from ..models import Extension, LinkConfig
from ..platforms import PlatformBase
from ..utils import (
    ensure_dir,
    join_command,
    is_same_command,
    is_up_to_date,
    remove_file,
    run_command,
    logger
)


def link_extension(platform: PlatformBase, extension: Extension, objects: list[Path], config: LinkConfig) -> None:
    """
    Links the compiled object files into a shared library for the specified extension module.

    :param platform:
        An instance of :class:`PlatformBase` representing the target platform.
    :param extension:
        An instance of :class:`Extension` representing the extension module to link.
    :param objects:
        A list of :class:`Path` objects representing the compiled object files to link.
    :param config:
        An instance of :class:`LinkConfig` containing the configuration for linking the extension module.

    :raises RuntimeError:
        If the linking process fails, a :class:`RuntimeError` is raised with details about the failure.
    """

    compiler = platform.compiler

    #: The directory where the extension modules will be built.
    extension_dir = platform.extension_dir("extensions")

    #: Determine whether the extension targets the Python limited API.
    py_limited_api = extension.py_limited_api

    #: The ABI tag for the extension module.
    abi_tag = platform.abi_tag(config.options.cross_build_dir, py_limited_api)

    path, _, name = extension.name.rpartition(".")
    if path:
        pkg_path = extension_dir.joinpath(*path.split("."))
    else:
        pkg_path = extension_dir

    ext_name = name + abi_tag
    ext_output_path = pkg_path.joinpath(ext_name)

    #: Ensure that the package directory exists before linking the 
    #: extension module.
    ensure_dir(pkg_path)

    #: A module built for another ABI would be packaged too, and Python could
    #: import it instead of this one.
    for other in pkg_path.glob(f"{name}.*"):
        if other.suffix in (".pyd", ".so") and other.name != ext_name:
            remove_file(other)

    env = config.env if sys.platform == "win32" else None
    cmd = compiler.link_command(objects, ext_output_path, config)

    #: The command that produced the existing extension module. It is stored
    #: outside `extension_dir`, because everything in there gets packaged.
    record = platform.extension_dir().joinpath(f"{extension.name}.command")

    if is_up_to_date(objects, ext_output_path) and is_same_command(cmd, record):
        return

    #: Only a successful run saves its command, so a failed one is retried.
    remove_file(record)

    logger.command(cmd)

    try:
        run_command(cmd, env=env, verbose=logger.verbose)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to link objects into '%s' with compiler '%s'." % (ext_output_path, compiler.name.value)
        ) from e

    record.write_text(join_command(cmd), encoding="utf-8")
