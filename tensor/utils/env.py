
import os
import re


#: Regular expression pattern to match environment variable declarations 
#: in shell output.
_ENV_REGEX = re.compile(
    r"^(?:declare -x |export )?(\w+)=(?:['\"](.*?)['\"]|(.*))$"
)


def parse_stdout_env(stdout: str) -> dict[str, str]:
    """
    Parses the stdout of a shell command to extract environment variables.

    :param stdout:
        The stdout of the shell command.

    :return:
        A dictionary containing the extracted environment variables.
    """

    env = {}

    for line in stdout.splitlines():
        # We don't require every line to match, as there may be some other
        # output from installing or configuring the environment.
        if match := _ENV_REGEX.search(line):
            key, value = match[1], match[2] or match[3]
            if value is None:
                continue
            if os.environ.get(key) != value:
                env[key] = value

    if not env:
        raise RuntimeError(
            "Failed to extract the environment variables."
        )

    return env