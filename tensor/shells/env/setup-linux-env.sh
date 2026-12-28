# This script must be sourced with the following variable already set:
: "${HOST:?}"  # GNU target triplet

# You may also override the following:
: "${PREFIX:-}"  # Path in which to find required libraries.
: "${SYSROOT:-}"  # Target Linux sysroot.

# Print all messages on stderr so they're visible when stdout is captured.
log() {
    echo "$1" >&2
}

fail() {
    for msg in "$@"; do
        log "$msg"
    done
    exit 1
}

# Set up the cross-compilation toolchain environment variables.
export CC="${HOST}-gcc"
export CXX="${HOST}-g++"
export AR="${HOST}-ar"
export AS="${HOST}-as"
export LD="${HOST}-ld"
export NM="${HOST}-nm"
export RANLIB="${HOST}-ranlib"
export READELF="${HOST}-readelf"
export STRIP="${HOST}-strip"

# Make sure the cross-compilation tools are available in PATH.
for tool in "$CC" "$CXX" "$AR" "$AS" "$LD" "$NM" "$RANLIB" "$READELF" "$STRIP"; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        fail "Required cross-compilation tool '$tool' was not found in PATH." \
             "Please install the appropriate toolchain for '$HOST'." \
             "For Ubuntu/Debian, try:" \
             "    sudo apt install gcc-$HOST g++-$HOST binutils-$HOST"
    fi
done

# Set up the sysroot if not already set.
if [ -z "${SYSROOT:-}" ]; then
    DETECTED_SYSROOT="$("$CC" -print-sysroot)"
    if [ -z "$DETECTED_SYSROOT" ] || [ "$DETECTED_SYSROOT" = "/" ]; then
        export SYSROOT="/"
    else
        export SYSROOT="$DETECTED_SYSROOT"
    fi
fi

export CFLAGS=""
export LDFLAGS=""

# If SYSROOT is set and not "/", add it to CFLAGS and LDFLAGS.
if [ -n "$SYSROOT" ] && [ "$SYSROOT" != "/" ]; then
    CFLAGS="--sysroot=$SYSROOT"
    LDFLAGS="--sysroot=$SYSROOT"
fi

export CXXFLAGS="$CFLAGS"

# If PREFIX is set, add its include and lib directories to CFLAGS and LDFLAGS.
if [ -n "${PREFIX:-}" ]; then
    export CFLAGS="$CFLAGS -I${PREFIX}/include"
    export CXXFLAGS="$CXXFLAGS"
    export LDFLAGS="$LDFLAGS -L${PREFIX}/lib"
fi

# Use the same variable name as conda-build
if [ "$(uname)" = "Darwin" ]; then
    CPU_COUNT="$(sysctl -n hw.ncpu)"
    export CPU_COUNT
else
    CPU_COUNT="$(nproc)"
    export CPU_COUNT
fi