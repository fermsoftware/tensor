
from ..models import Platform, Arch, BuildOption, IOSOption


def validate_apple_options(options: BuildOption) -> None:
    """
    Validate platform-specific Apple build options.

    :param options:
        An instance of :class:`BuildOption` containing the options for
        building extensions for the Apple platform.

    :raise ValueError:
        If an unsupported platform and architecture combination is specified.
    """

    platform = options.platform
    platform_options = options.platform_options

    simulator = getattr(platform_options, "simulator", None)

    if platform == Platform.macOS:
        if simulator:
            raise ValueError(
                "The '--simulator' option cannot be used with macOS."
            )
    elif platform == Platform.iOS:
        if options.arch == Arch.x86_64 and not simulator:
            raise ValueError(
                "The 'x86_64' architecture for iOS requires the '--simulator' option."
            )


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