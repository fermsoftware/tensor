
def make_dep_host(host: str) -> str:
    """
    Convert a compiler host triple to the dependency host name.

    >>> make_dep_host("aarch64-linux-android")
    'aarch64-linux-android'

    >>> make_dep_host("arm-linux-androideabi")
    'arm-linux-androideabi'

    >>> make_dep_host("i686-linux-android")
    'i686-linux-android'

    >>> make_dep_host("x86_64-linux-android")
    'x86_64-linux-android'

    >>> make_dep_host("arm64-apple-ios")
    'iphoneos.arm64'

    >>> make_dep_host("arm64-apple-ios-simulator")
    'iphonesimulator.arm64'

    >>> make_dep_host("x86_64-apple-ios-simulator")
    'iphonesimulator.x86_64'

    >>> make_dep_host("arm64-apple-darwin")
    'macos.arm64'

    >>> make_dep_host("x86_64-apple-darwin")
    'macos.x86_64'
    """

    parts = host.split("-")

    if parts[-2:] == ["apple", "darwin"]:
        return f"macosx"

    if parts[-3:] == ["apple", "ios", "simulator"]:
        arch = "-".join(parts[:-3])
        return f"iphonesimulator.{arch}"

    if parts[-2:] == ["apple", "ios"]:
        arch = "-".join(parts[:-2])
        return f"iphoneos.{arch}"

    if len(parts) == 2:
        arch, target = parts
        return f"{target}.{arch}"

    return host