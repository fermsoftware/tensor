
import sys


#: The default optimization level for the build.
OPTIMIZE_LEVEL = "O2"

#: Optimization level mapping for different platforms and compilers.
if sys.platform == "win32":
    #: On Windows, the default optimization level is set to "O2".
    OPTIMIZATION_MAP = {
        "O0": "Od",
        "O1": "O1",
        "O2": "O2",
        "O3": "O2", # MSVC has no O3.
        "Osize": "O1", # MSVC has no size-specific optimization level.
        "Ofast": "O1" # MSVC has no fast optimization level.
    }
else:
    #: On non-Windows platforms, the default optimization level is set to "O2".
    OPTIMIZATION_MAP = {
        "O0": "O0",
        "O1": "O1",
        "O2": "O2",
        "O3": "O3",
        "Osize": "Os",
        "Ofast": "Ofast",
    }
