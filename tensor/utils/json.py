
import json

from pathlib import Path
from typing import Any, Mapping

from .path import ensure_dir


def read_config(path: Path, default: dict[str, object] | None = None) -> dict[str, object] | None:
    """
    Reads the configuration from the specified JSON file.

    :param path:
        The path to the JSON configuration file.
    :param default:
        The default configuration values.

    :return:
        The configuration as a dictionary. If the file does not exist, 
        returns the default configuration.
    """

    if not path.exists():
        if default is not None:
            write_config(path, default)
        return default
    s = path.read_text(encoding="utf-8")
    return json.loads(s)


def write_config(path: Path, config: dict[str, object]) -> None:
    """
    Writes the configuration to the specified JSON file.

    :param path:
        The path to the JSON configuration file.
    :param config:
        The configuration as a dictionary.
    """

    ensure_dir(path.parent)
    data = json.dumps(config, indent=4)
    path.write_text(data, encoding="utf-8")


#: Alias for reading the build manifest, which is the same
#: as reading the configuration.
read_manifest = read_config
write_manifest = write_config


class Manifest(dict[str, Any]):
    """
    A :class:`Manifest` is a specialized dictionary that represents the 
    build manifest for the Python C extension.
    """

    default = {
        "python": {
            "implementation": "cpython",
            "version": None,
            "tag": None,
            "abi": None
        },
        "target": {
            "platform": None,
            "arch": None,
            "triple": None
        },
        "environment": {}
    }

    def __init__(self, iterable: Mapping[str, Any] | None = None) -> None:
        super().__init__(self.default)

        if iterable is not None:
            self.update(iterable)