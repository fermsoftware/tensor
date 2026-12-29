# This script must be sourced from the project root.
project_root="$(pwd)"

# This script must be sourced with the following variables already set:
: "${PLATFORM:?}"  # Apple platform: macOS or iOS
: "${HOST:?}"      # GNU target triplet

# You may also override the following:
: "${APPLE_SDK_PATH:=}"  # Path to the Apple SDK, instead of the one from xcrun
: "${APPLE_SDK_VERSION:=}"
: "${APPLE_DEPLOYMENT_TARGET:=}"
: "${PREFIX:=}"

# The directory containing the Apple compiler launcher scripts.
resources_dir="$project_root/.cpython/Platforms/Apple/$PLATFORM/Resources/bin"

# Print all messages on stderr so they're visible when stdout is captured.
log() {
    echo "$1" >&2
}

fail() {
    log "$1"
    exit 1
}

case "$PLATFORM" in
    macOS)
        sdk_name="macosx"
        deployment_target_var="MACOSX_DEPLOYMENT_TARGET"
        ;;
    iOS)
        case "$HOST" in
            *-apple-ios*-simulator)
                sdk_name="iphonesimulator"
                ;;
            *-apple-ios*)
                sdk_name="iphoneos"
                ;;
            *)
                fail "The $HOST target is not supported."
                ;;
        esac
        deployment_target_var="IPHONEOS_DEPLOYMENT_TARGET"
        ;;
    *)
        fail "The $PLATFORM is not supported."
        ;;
esac

if [ -n "$APPLE_SDK_PATH" ]; then
    [ -d "$APPLE_SDK_PATH" ] || fail "The SDK '$APPLE_SDK_PATH' does not exist"
    sdk_path="$APPLE_SDK_PATH"
else
    # Resolve the Apple SDK path using xcrun.
    sdk_path="$(xcrun --sdk "$sdk_name" --show-sdk-path)" || fail "Failed to locate the $sdk_name SDK"

    # Resolve the Apple SDK version if it was not explicitly specified.
    if [ -z "$APPLE_SDK_VERSION" ]; then
        sdk_version="$(xcrun --sdk "$sdk_name" --show-sdk-version)" || fail "Failed to determine the $sdk_name SDK version"

        export APPLE_SDK_VERSION="$sdk_version"
    fi
fi

# Set the deployment target variable for the selected Apple platform.
if [ -n "${APPLE_DEPLOYMENT_TARGET:-}" ]; then
    export "$deployment_target_var=$APPLE_DEPLOYMENT_TARGET"
fi

# Set up the cross-compilation toolchain environment variables.
if [ "$PLATFORM" = "iOS" ]; then
    if [ -d "$resources_dir" ]; then
        export PATH="$resources_dir:$PATH"
    fi
fi

# Use clang with an explicit target when cross-compiling.
case "$HOST" in
    *-apple-*)
        export CC="clang -target $HOST"
        export CXX="clang++ -target $HOST"
        ;;
    *)
        fail "The $HOST is not supported."
        ;;
esac

# Set the Apple SDK and target architecture.
export SDKROOT="$sdk_path"
export CFLAGS="-target $HOST -isysroot $SDKROOT"
export CXXFLAGS="-target $HOST -isysroot $SDKROOT"
export LDFLAGS="-target $HOST -isysroot $SDKROOT"

# Make sure the Apple development tools are available in PATH.
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/Library/Apple/usr/bin:$PATH"

# If `PREFIX` is set, add its include and lib directories to `CFLAGS` and `LDFLAGS`.
if [ -n "${PREFIX:-}" ]; then
    abs_prefix="$(realpath "$PREFIX")"

    export CFLAGS="-I$abs_prefix/include $CFLAGS"
    export LDFLAGS="-L$abs_prefix/lib $LDFLAGS"

    export PKG_CONFIG="pkg-config --define-prefix"
    export PKG_CONFIG_LIBDIR="$abs_prefix/lib/pkgconfig"

    export PATH="$abs_prefix/bin:$PATH"
fi

# Use the same variable name as conda-build.
if [ "$(uname)" = "Darwin" ]; then
    CPU_COUNT="$(sysctl -n hw.ncpu)"
else
    CPU_COUNT="$(nproc)"
fi

export CPU_COUNT