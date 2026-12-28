""" Tests for the logger (utils/logger.py). """

import io
import unittest

from tensor.utils import logger


class LoggerTest(unittest.TestCase):

    def setUp(self):
        self.addCleanup(logger.set_verbosity, logger.verbosity)
        logger.set_verbosity(3)

    def test_encoding(self):
        def write(method, message, encoding):
            stream = io.TextIOWrapper(io.BytesIO(), encoding=encoding, newline="")
            getattr(logger, method)(message, stream)
            return stream.buffer.getvalue().decode(encoding)

        for method, symbol in [
            ("success", "✓"),
            ("warning", "⚠"),
            ("error", "✗"),
            ("trace", "›"),
            ("critical", "×"),
        ]:
            with self.subTest(method=method):
                self.assertEqual(write(method, "Done", "utf-8"), f"{symbol} Done\n")
                # The console has no such symbols, but the message must appear.
                self.assertEqual(write(method, "Done", "ascii"), "? Done\n")

        # Thai Windows
        self.assertEqual(write("success", "Done", "cp874"), "? Done\n")
        self.assertEqual(write("success", "สวัสดี", "cp874"), "? สวัสดี\n")
        # File names can also contain characters that the console does not have
        self.assertEqual(write("info", "é.c", "cp874"), "?.c\n")
        self.assertEqual(write("info", "é.c", "utf-8"), "é.c\n")

        # Streams without an encoding, such as io.StringIO
        stream = io.StringIO()
        logger.success("Done", stream)
        self.assertEqual(stream.getvalue(), "✓ Done\n")


if __name__ == "__main__":
    unittest.main()
