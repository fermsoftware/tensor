
import os


def get_workers(default_workers: int | None = None) -> int:
    """
    Returns the number of workers to use for building.

    :param default_workers:
        The default number of workers to use. if not specified the function 
        will determine the number of workers based on the CPU count.

    :return:
        The number of workers to use for building.
    """

    if default_workers is not None:
        return default_workers
    return os.cpu_count() or 1