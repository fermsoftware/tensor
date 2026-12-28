
from ..models import Platform, Arch, Dependency, MacOSDependency, IOSDependency, AppleDependency, get_archs


#: A dictionary mapping each platform to its corresponding architectures.
APPLE_HOSTS = {
    Platform.macOS: {
        Arch.x86_64: "x86_64-apple-darwin",
        Arch.arm64: "arm64-apple-darwin"
    },
    Platform.iOS: {
        #: (ARCH, IS_SIMULATOR): HOST
        (Arch.arm64, False): "arm64-apple-ios",
        (Arch.x86_64, True): "x86_64-apple-ios-simulator",
        (Arch.arm64, True): "arm64-apple-ios-simulator",
    }
}

#: A dictionary mapping each platform's host triplets to their corresponding aliases.
APPLE_HOST_ALIASES = {
    Platform.macOS: {
    },
    Platform.iOS: {
        "arm64-apple-ios": "arm64-iphoneos",
        "x86_64-apple-ios-simulator": "x86_64-iphonesimulator",
        "arm64-apple-ios-simulator": "arm64-iphonesimulator",
    }
}

#: A dictionary mapping each platform to its corresponding architectures.
APPLE_ARCHITECTURES = {
    Platform.macOS: {
        Arch.All: (
            Arch.x86_64, 
            Arch.arm64
        )
    },
    Platform.iOS: {
        Arch.All: (
            Arch.arm64,
        )
    }
}

#: The default deployment targets, which are the oldest system versions that
#: the built extensions support. CPython requires iOS 13.0 or later.
APPLE_DEPLOYMENT_TARGETS = {
    Platform.macOS: {
        Arch.x86_64: "10.9",
        Arch.arm64: "11.0"
    },
    Platform.iOS: {
        Arch.x86_64: "13.0",
        Arch.arm64: "13.0"
    }
}

#: A dictionary mapping each platform to its corresponding dependency URLs.
APPLE_DEPENDENCY_URLS = {
    Platform.iOS: "https://github.com/beeware/cpython-apple-source-deps/releases/download",
    Platform.macOS: "https://github.com/beeware/cpython-macOS-source-deps/releases/download"
}

#: A tuple of MacOSDependency objects representing the dependencies 
#: required for building Python for Apple platforms.
APPLE_DEPENDENCIES = {
    Platform.iOS: (
        AppleDependency("BZip2", "1.0.8", 2),
        AppleDependency("libFFI", "3.4.7", 2),
        AppleDependency("OpenSSL", "3.5.7", 1),
        AppleDependency("XZ", "5.6.4", 2),
        AppleDependency("mpdecimal", "4.0.0", 2),
        AppleDependency("zstd", "1.6.0", 1)
    ),
    Platform.macOS: (
        AppleDependency("BZip2", "1.0.8", 1),
        AppleDependency("OpenSSL", "3.0.12", 1),
        AppleDependency("XZ", "5.4.4", 1)
    )
}


def get_apple_archs(platform: Platform, arch: Arch, simulator: bool = False) -> tuple[Arch, ...]:
    """
    Get the architectures to use for an Apple platform.

    :param platform:
        The Apple platform for which architectures should be resolved.
    :param arch:
        The requested architecture to resolve.
    :param simulator:
        Whether the target is an iOS simulator.

    :return:
        A tuple containing the resolved architectures.
    """

    if platform == Platform.iOS and simulator:
        if arch == Arch.All:
            return (Arch.x86_64, Arch.arm64)

    return get_archs(arch, APPLE_ARCHITECTURES[platform])