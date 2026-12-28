
import importlib

from pathlib import Path
from types import ModuleType


def import_module(name: str, path: Path) -> ModuleType | None:
    """
    Import a Python module from the specified file path.

    :param name:
        The name to assign to the imported module.
    :param path:
        The path to the Python module file.

    :return:
        The imported module, or None if a module specification or loader
        cannot be created.
    """

    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        return None

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module