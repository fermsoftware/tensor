
import sys
import time

from contextlib import contextmanager
from typing import TextIO

from ..models import Command

from .cmd import join_command


class Logger:
    """
    A :class:`Logger` class for logging messages with different verbosity levels.
    
    The logger supports four verbosity levels:

        Level    Description

            0    Show warnings, errors, alerts, and critical messages.
            1    Show informational messages, build steps, and results.
            2    Show executed commands and additional output.
            3    Show debug and trace information.
    """

    def __init__(self):
        self.verbosity = 1

    def set_verbosity(self, verbosity: int = 1) -> None:
        """
        Sets the verbosity level for logging messages.

        :param verbosity:
            The verbosity level to set. Must be between 0 and 3, inclusive.
        """

        if not 0 <= verbosity <= 3:
             raise ValueError(
                "verbosity must be between 0 and 3, got %d" % (verbosity,)
            )
        self.verbosity = verbosity

    @property
    def quiet(self) -> bool:
        return self.verbosity == 0

    @property
    def normal(self) -> bool:
        return self.verbosity >= 1

    @property
    def verbose(self) -> bool:
        return self.verbosity >= 2

    @property
    def debugging(self) -> bool:
        return self.verbosity >= 3

    def write(self, message: str, stream: TextIO | None = None) -> None:
        """
        Writes a message to the specified output stream.

        :param message:
            The message to write.
        :param stream:
            The output stream to write the message to.
        """

        if stream is None:
            stream = sys.stdout

        #: Not every console or pipe can encode the symbols, such as cp874 on Windows.
        encoding = stream.encoding or "utf-8"
        message = message.encode(encoding, "replace").decode(encoding)

        stream.write(f"{message}\n")
        stream.flush()

    def info(self, message: str, stream: TextIO = sys.stdout) -> None:
        """
        Displays an informational message to the specified output stream.

        :param message:
            The informational message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 1:
            self.write(message, stream)

    def command(self, command: Command, stream: TextIO = sys.stdout) -> None:
        """
        Displays a command to the specified output stream.

        :param command:
            The command to display.
        :param stream:
            The output stream to write the command to.
        """

        if not isinstance(command, str):
            command = join_command(command)

        if self.verbosity >= 2:
            self.write(f"$ {command}", stream)

    def success(self, message: str, stream: TextIO = sys.stdout) -> None:
        """
        Displays a success message to the specified output stream.

        :param message:
            The success message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 1:
            self.write(f"✓ {message}", stream)

    def warning(self, message: str, stream: TextIO = sys.stdout) -> None:
        """
        Displays a warning message to the specified output stream.

        :param message:
            The warning message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 0:
            self.write(f"⚠ {message}", stream)

    def error(self, message: str, stream: TextIO = sys.stderr) -> None:
        """
        Displays an error message to the specified output stream.

        :param message:
            The error message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 0:
            self.write(f"✗ {message}", stream)

    def debug(self, message: str, stream: TextIO = sys.stderr) -> None:
        """
        Displays a debug message to the specified output stream.

        :param message:
            The debug message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 3:
            self.write(f"[DEBUG] {message}", stream)

    def alert(self, message: str, stream: TextIO = sys.stdout) -> None:
        """
        Displays an alert message to the specified output stream.

        :param message:
            The alert message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 0:
            self.write(f"! {message}", stream)

    def trace(self, message: str, stream: TextIO = sys.stdout) -> None:
        """
        Displays a trace message to the specified output stream.

        :param message:
            The trace message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 3:
            self.write(f"› {message}", stream)

    def critical(self, message: str, stream: TextIO = sys.stderr) -> None:
        """
        Displays a critical message to the specified output stream.

        :param message:
            The critical message to display.
        :param stream:
            The output stream to write the message to.
        """

        if self.verbosity >= 0:
            self.write(f"× {message}", stream)

    def env(self, env: dict[str, str]) -> None:
        """
        Displays the environment variables in a formatted manner.
    
        :param env:
            A dictionary containing the environment variables to display.
        """

        if not env:
            return

        width = max(map(len, env))

        for key, value in sorted(env.items()):
            self.debug(f"  {key:<{width}} = {value}")

    @contextmanager
    def phase(self, name: str):
        """
        Context manager for logging the start and completion of a phase.

        The phase duration is measured and displayed at verbosity level ``3``.

        If the phase raises an exception, the failure is logged and the
        exception is re-raised.

        :param name:
            The name of the phase.

        :usage:
            >>> with logger.phase("Building project"):
            ...     # Code for the phase goes here
        """

        if self.verbosity >= 1:
            self.write(f"\n==> {name}")

        start = time.monotonic()

        try:
            yield
        except Exception:
            elapsed = time.monotonic() - start

            self.trace(f"{name} failed after {elapsed:.2f}s")
            raise
        else:
            elapsed = time.monotonic() - start

            self.trace(f"{name} completed in {elapsed:.2f}s")

    @contextmanager
    def section(self, name: str):
        """
        Context manager for creating a logical section in the log output.

        The section name is displayed at verbosity level ``2``.

        :param name:
            The name of the section.

        :usage:
            >>> with logger.section("Processing data"):
            ...     # Code for the section goes here
        """

        if self.verbosity >= 2:
            self.write(f"-- {name}")

        try:
            yield
        except Exception:
            raise


logger = Logger()
"""A global instance of the :class:`Logger` class for logging messages."""