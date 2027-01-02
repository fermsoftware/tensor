
from pathlib import Path

from ..models import Arch, AndroidDependency

from .path import TOOLCHAIN_DIR


#: Default Android API level to target when building for Android.
ANDROID_API = 24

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

#: The SHA-256 of the Android command line tools package.
ANDROID_CMD_TOOL_SHA256 = "4e4c464f145a7512b57d088ac6c278c03c9eea610886b35a5e0804e74eedf583"

#: The URL to download the Android NDK.
ANDROID_NDK_URL = "https://dl.google.com/android/repository/android-ndk-r27d-linux.zip"

#: The SHA-256 of the Android NDK.
ANDROID_NDK_SHA256 = "601246087a682d1944e1e16dd85bc6e49560fe8b6d61255be2829178c8ed15d9"

#: The URL to download Android source dependencies.
ANDROID_DEPENDENCY_URL = "https://github.com/beeware/cpython-android-source-deps/releases/download"

#: A tuple of AndroidDependency objects representing the dependencies 
#: required for building Python for Android.
ANDROID_DEPENDENCIES = (
    AndroidDependency("bzip2", "1.0.8", 3, {
        "aarch64-linux-android": "2385f46e173d525f079946957c007000a8ad11d8496ba66bae99129183d74bd9",
        "arm-linux-androideabi": "6a337ab443e2639bdcc24e1db867728bfcf15661ee7a5319fe41157249aa79c7",
        "i686-linux-android": "1ee54c1166281c58e876b8d921da6dac9f8fede2218658d7f5e0c65ef1930d15",
        "x86_64-linux-android": "1b79e8b78037e8905947d474cc1adc098c815a8a0e46c0a93c3251ca9fdcaded"
    }),
    AndroidDependency("libffi", "3.4.4", 3, {
        "aarch64-linux-android": "9f2c0255ce025c177d44db16174ad5158c7560efe3c7ef0c8c0c64b2196e6a9d",
        "arm-linux-androideabi": "38ab0cab3ec6e94d26ca5fe9e7556130745cce8448c3b5ecf5c48e5238e92f37",
        "i686-linux-android": "556133e368a31319160e7ddc8275df12d923801a9afbd375290a378421819dcd",
        "x86_64-linux-android": "4daa87ab39ca065273aca85b31e25fbb60d899eb2d8e9ef1fb13e9a8247f1bd2"
    }),
    AndroidDependency("openssl", "3.5.7", 0, {
        "aarch64-linux-android": "3d62143ba57f17dfa25816b1ce06256944cb23e5bad1212a419cfd073b1eebab",
        "arm-linux-androideabi": "ee0d7671feb3fa999fe7e08880709f9267f588fbe45f4cc6dc8e7751698f4dd8",
        "i686-linux-android": "f1f414ba7ca734fac8900dfbb284373f8f1382ed7ead6047ced86a9d24856862",
        "x86_64-linux-android": "c5fd4d48c096f9f0216162c15e42e2c988401e9133da6406743593d11824977e"
    }),
    AndroidDependency("sqlite", "3.53.2", 0, {
        "aarch64-linux-android": "ddf299efc5971b94c64d3806dbb1e561657ed8c42b44e9edb32d55685dbe5d7e",
        "arm-linux-androideabi": "aa2cdb35aa7370a0c2116346fb276f9fdc2d4f2628b776cad33ce700877be9a8",
        "i686-linux-android": "13ee360e30c3dd20219207b45b520af891a2860f99d1eb0750bf9dbd34ed013f",
        "x86_64-linux-android": "f31cd0048d4b0bb5ad7a0cba0f62fe4ae381d98082fc6b9d78e90f1ad74653f3"
    }),
    AndroidDependency("xz", "5.4.6", 1, {
        "aarch64-linux-android": "320b76d45dc3499cf855e5310f875cba61c2608e4a98bb280cc4f1b8f189da1a",
        "arm-linux-androideabi": "07a5b575dcef750f1decf6cdce1f18aa6e1b6a5080c4ce5ee283b1a40104ba2c",
        "i686-linux-android": "afd923e8dd6172d275b1712305ceb97e8230afd19caeb6a83465ea96f44aed89",
        "x86_64-linux-android": "4a5564d85e26cd24efc5bb23b8490c4a76a3d4791957f8d13be235a0fdb0fc2b"
    }),
    AndroidDependency("zstd", "1.6.0", 0, {
        "aarch64-linux-android": "3b8544185a69174402881eea7d955ec2470ed26e94b39a26c1671bc7e9faec7d",
        "arm-linux-androideabi": "cdfd64b8ff37bf1a58e65bd18763d7b00d0a51a74371e52ade63c292c98af75f",
        "i686-linux-android": "aed8055150573884377ad8bd119a803b2f9da450b1b0f328f1594f7ad219798b",
        "x86_64-linux-android": "e5b075e01acd732b979cc2ddc624b85246268043446d727659693c9e577f1ef8"
    })
)