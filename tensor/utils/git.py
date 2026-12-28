
import subprocess

from pathlib import Path

from ..models import GitCommand

from .cmd import run_command


def run_git(args: GitCommand, cwd: Path | None = None, timeout: int | float | None = None,
            verbose: bool = False) -> subprocess.CompletedProcess:
    """
    Run a Git command.

    :param args:
        Arguments passed to Git, excluding the `git` executable.
    """

    command = ["git", *map(str, args)]
    return run_command(command, cwd=cwd, timeout=timeout, verbose=verbose)


def git_clone(url: str, dest: str | Path, *, branch: str | None = None,
              tag: str | None = None, revision: str | None = None, depth: int | None = None,
              recursive: bool = False, exist_ok: bool = False, verbose: bool = False) -> None:
    """
    Clone a Git repository to the specified destination.

    :param url:
        The URL of the Git repository to clone.
    :param dest:
        The destination directory where the repository will be cloned.
    :param branch:
        The branch to checkout after cloning. If not specified,
        the default branch is used.
    :param tag:
        The tag to checkout after cloning. If not specified,
        no tag is checked out.
    :param revision:
        The specific commit hash to checkout after cloning. If not specified,
        no specific commit is checked out.
    :param depth:
        Create a shallow clone with a history truncated to the specified number of commits.
    :param recursive:
        If True, initialize and clone submodules within the repository.
    :param exist_ok:
        If True, do not raise an error if the destination directory already exists.
    :param verbose:
        If True, print the Git command being executed.

    :raises FileExistsError:
        If the destination directory already exists and `exist_ok` is False.
    :raises ValueError:
        If the `depth` parameter is provided but is not a positive integer.
    :raises RuntimeError:
        If the Git command fails to execute successfully.
    """

    if dest.exists():
        if not exist_ok:
            raise FileExistsError(
                "The destination directory '%s' already exists." % (dest, )
            )
        return

    command = ["clone"]

    if branch is not None:
        command.extend(["--branch", branch])
    if tag is not None:
        command.extend(["--branch", tag])
    if revision is not None:
        command.extend(["--branch", revision])
    if depth is not None:
        if depth < 1:
            raise ValueError("Depth must be a positive integer.")
        command.extend(["--depth", depth])
    if recursive:
        command.append("--recursive")

    command.extend([url, dest])

    try:
        run_git(command, verbose=verbose)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Failed to clone the Git repository from '%s' to '%s'." % (url, dest)
        ) from e