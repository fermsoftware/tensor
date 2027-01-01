""" Builds for arm64 with fake steps that print the apt settings of the sandbox. """

import subprocess
import sys

from pathlib import Path

from tensor.linux.cross import cross_dependencies
from tensor.models import Arch


SHOW_SETTINGS = ("bash", Path(__file__).with_name("show-settings.sh"))

build_dir, action = sys.argv[1:]

with cross_dependencies(Arch.arm64, "aarch64-linux-gnu", Path(build_dir)):
    subprocess.run(SHOW_SETTINGS, check=True)
    if action == "fail":
        raise RuntimeError("The build failed")
    if action == "wait":
        Path(build_dir, "started").touch()
        sys.stdin.read()

print("After the build", flush=True)
subprocess.run(SHOW_SETTINGS, check=True)
