""" Checks that tensor starts and that every platform and command can be parsed.

    Run it from the root of the repository. If arguments are given, they are
    parsed and printed instead.
"""

import contextlib
import os
import sys
import tempfile

from pathlib import Path


# `build`, `package` and `test` need a project.
PROJECT = """
[project]
name = "example"
version = "1.0"

[tool.tensor]
package = "example"

[[tool.tensor.extensions]]
name = "example._core"
sources = ["core.c"]
"""


def check_commands(tensor):
    platforms = [platform for platform in tensor.Platform if platform.name != "All"]
    # `apt-restore` is only for Linux machines. The unit tests cover it.
    commands = [command for command in tensor.ArgCommand if command != tensor.ArgCommand.AptRestore]
    failures = 0

    for platform in platforms:
        for command in commands:
            try:
                tensor.parse_args([platform.value, command.value])
            except (Exception, SystemExit) as error:
                failures += 1
                print(f"FAIL {platform.value} {command.value}: {type(error).__name__}: {error}")

    total = len(platforms) * len(commands)
    print(f"{total - failures} of {total} platform/command pairs parsed")
    return failures


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.getcwd())

    with tempfile.TemporaryDirectory() as directory, contextlib.chdir(directory):
        Path("core.c").touch()
        Path("pyproject.toml").write_text(PROJECT)

        # Imported here, because tensor reads the current directory on import.
        import tensor.__main__ as tensor

        if len(sys.argv) > 1:
            print(tensor.parse_args(sys.argv[1:]))
            return 0
        return 1 if check_commands(tensor) else 0


if __name__ == "__main__":
    sys.exit(main())
