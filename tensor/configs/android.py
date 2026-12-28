
from pathlib import Path

from ..models import Arch, AndroidDependency

from .path import TOOLCHAIN_DIR


#: Default Android API level to target when building for Android.
ANDROID_API = 24

#: The path to the Android SDK directory.
ANDROID_SDK = TOOLCHAIN_DIR

#: The path to the Android NDK directory.
ANDROID_NDK = Path(TOOLCHAIN_DIR, "ndk-tools")

#: A dictionary mapping each architecture to its corresponding 
#: Android host string.
ANDROID_HOSTS = {
    Arch.x86: "i686-linux-android",
    Arch.x86_64: "x86_64-linux-android",
    Arch.armv7a: "arm-linux-androideabi",
    Arch.arm64: "aarch64-linux-android"
}

#: A dictionary mapping each architecture to its corresponding 
#: Android ABI string.
ANDROID_ABIS = {
    Arch.x86: "x86",
    Arch.x86_64: "x86_64",
    Arch.armv7a: "armeabi-v7a",
    Arch.arm64: "arm64"
}

#: A dictionary mapping each architecture to its corresponding 
#: Android architecture.
ANDROID_ARCHITECTURES = {
    Arch.All: (
        Arch.x86,
        Arch.x86_64,
        Arch.armv7a,
        Arch.arm64
    )
}

#: The URL to download the Android command line tools package.
ANDROID_CMD_TOOL_URL = "https://dl.google.com/android/repository/commandlinetools-linux-15859902_latest.zip"

#: The URL to download the Android NDK.
ANDROID_NDK_URL = "https://dl.google.com/android/repository/android-ndk-r27d-linux.zip"

#: The URL to download Android source dependencies.
ANDROID_DEPENDENCY_URL = "https://github.com/beeware/cpython-android-source-deps/releases/download"

#: A tuple of AndroidDependency objects representing the dependencies 
#: required for building Python for Android.
ANDROID_DEPENDENCIES = (
    AndroidDependency("bzip2", "1.0.8", 3), 
    AndroidDependency("libffi", "3.4.4", 3), 
    AndroidDependency("openssl", "3.5.7", 0), 
    AndroidDependency("sqlite", "3.53.2", 0), 
    AndroidDependency("xz", "5.4.6", 1), 
    AndroidDependency("zstd", "1.6.0", 0)
)