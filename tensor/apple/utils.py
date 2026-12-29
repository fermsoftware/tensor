from ..models import IOSOption


def get_apple_target(options: IOSOption) -> str:
    """
    Get the Apple build target string based on the simulator configuration.

    :param options:
        An instance of :class:`IOSOption` containing the iOS-specific build options.

    :return:
        A formatted string indicating the target environment: "(simulator)", 
        "(device)", or an empty string "" if the target is unspecified.
    """

    if not isinstance(options, IOSOption):
        return ""
    simulator = getattr(options, "simulator", None)
    if simulator is None:
        return ""
    target_type = "simulator" if simulator else "device"
    return f"({target_type})"