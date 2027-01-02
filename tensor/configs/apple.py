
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
        AppleDependency("BZip2", "1.0.8", 2, {
            "iphoneos.arm64": "0b2abc502c01f98fedf2391bfe7cb37e9f3164f092457e1dcbc4d54ffec73a9c",
            "iphonesimulator.arm64": "8ebd67806f31936ea2f55f42a3a213263937d4a78b43eb5f7e831ac5bbc220c8",
            "iphonesimulator.x86_64": "fabae16351580b48604d35b8edb736927e0350004aa5f568cba22975b6e2c93f"
        }),
        AppleDependency("libFFI", "3.4.7", 2, {
            "iphoneos.arm64": "4b20898346fb5b0875f30596d98a62d418acc225ad0a518fdf440d8496ec6b71",
            "iphonesimulator.arm64": "f53aa93753df9ba910c2895da017f3313bb0cf8bb88b7e6992bf3aacd3b4342d",
            "iphonesimulator.x86_64": "77059c87664b8aeb7f83974c01690e6e31f2472aba3b464f6fa6c78f095f08bf"
        }),
        AppleDependency("OpenSSL", "3.5.7", 1, {
            "iphoneos.arm64": "a8029ddd84e722411cdceca1531d79a583991c76ba9821f9f4b7ed5a288399b3",
            "iphonesimulator.arm64": "19c8352994da8f08b4ccaf2df793c067619259c9f83a3a66b455598377ad0d6f",
            "iphonesimulator.x86_64": "362ccc160fa0ed080facec0ce7233f26b218ff12766f78db03981cd96e9f478e"
        }),
        AppleDependency("XZ", "5.6.4", 2, {
            "iphoneos.arm64": "81122ec17de37ade2c2ff79eb36924e6ffae6f0454af9aad0eb801cd18ec12f3",
            "iphonesimulator.arm64": "cd74e6ceff13158fb1e4052a75e55c83bcfa78f95df841fa2cffacc4695767ab",
            "iphonesimulator.x86_64": "d77060fccbb02ed876b47791ede3dcd9415c831eb6459a4d281800d4346c45e6"
        }),
        AppleDependency("mpdecimal", "4.0.0", 2, {
            "iphoneos.arm64": "ae5fda992ee096cec0b011bdf34d8fd7c107bd250793f755d1b3418221167f9e",
            "iphonesimulator.arm64": "1059a5821f1abed94c564af194be347ebc78c68944fb3c2598b480790667d6b7",
            "iphonesimulator.x86_64": "dc39543c85afb21534e818c9553de474dbf42b91fe1fd62c487cc4c0ecef7145"
        }),
        AppleDependency("zstd", "1.6.0", 1, {
            "iphoneos.arm64": "f3d4d23d1150fbb27a61553f702180645e5e4f4fd6eb62ea32fea444c064cdf1",
            "iphonesimulator.arm64": "f7d32b713ab8c20b659ad96b219bf81a1b6e0061d746462e83757e3b525278f3",
            "iphonesimulator.x86_64": "34b1b2f95fd448301ccc4b5f8ba935442c5ae8cd861cad1f981b429f7e8c7190"
        })
    ),
    Platform.macOS: (
        AppleDependency("BZip2", "1.0.8", 1, {
            "macosx": "9e7cf710c1bc547c5b9333d5a963876dac7a7eb54bd21795a41c48a9ff035954"
        }),
        AppleDependency("OpenSSL", "3.0.12", 1, {
            "macosx": "7d4dacdab3e1121bacc511a05b3f3a13ee022ed0d6239892b8d1242316c0e13d"
        }),
        AppleDependency("XZ", "5.4.4", 1, {
            "macosx": "b8075c65ad851d3aa3ec88f5513b2d9be9de02d3973ae6f731dea4ea2f698a2f"
        })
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