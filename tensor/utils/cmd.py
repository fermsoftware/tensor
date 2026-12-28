
import os
import shlex
import subprocess

from pathlib import Path

from ..models import Command


def join_command(command: Command) -> str:
    """
    Join a command sequence into a single string for display or logging.

    :param command:
        A sequence of command arguments (strings or Path objects).

    :return:
        A single string representing the command, suitable for display or logging.
    """

    if isinstance(command, (str, Path)):
        return str(command)
    else:
        return shlex.join(map(str, command))


def is_same_command(command: Command, record: Path) -> bool:
    """
    Returns whether the command matches the one saved by the last successful run.

    :param command:
        The command that is about to run.
    :param record:
        The path to the file containing the saved command.

    :return:
        True if the commands are the same, False otherwise.
    """

    return record.is_file() and record.read_text(encoding="utf-8") == join_command(command)


def run_command(command: Command, *, cwd: Path | None = None, env: dict[str, str] | None = None, 
                timeout: int | float | None = None, verbose: bool = False, **kwargs) -> subprocess.CompletedProcess:
    """
    Run a command using :function:`subprocess.run` and return the completed process.

    By default, stdout and stderr are suppressed. When `verbose` is enabled,
    the command is printed before execution and its output is streamed directly
    to the terminal.

    :param command:
        The command to run as a list of strings.
    :param cwd:
        Working directory in which to execute the command.
    :param env:
        Environment variables to add or override for the command.
    :param timeout:
        Maximum time in seconds to allow the command to run.
    :param verbose:
        Whether to print the command and show its output.

    :return:
        The completed process returned by :function:`subprocess.run`.

    :raises subprocess.CalledProcessError:
        If the command exits with a non-zero status code.
    :raises subprocess.TimeoutExpired:
        If the command exceeds timeout.
    """

    stream = None if verbose else subprocess.DEVNULL

    if "stdout" not in kwargs and verbose:
        kwargs["stdout"] = stream
    if "stderr" not in kwargs and verbose:
        kwargs["stderr"] = stream

    _env = None
    if env:
        _env = os.environ.copy()
        _env.update(env)

    return subprocess.run(command, cwd=cwd, env=_env, check=True, timeout=timeout, **kwargs)

