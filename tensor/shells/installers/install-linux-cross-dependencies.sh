#!/usr/bin/env bash

# Installs the packages for cross-compiling to another Linux architecture, runs
# a command, and then restores the original apt settings of the machine:
#
#   ARCH=arm64 bash install-linux-cross-dependencies.sh COMMAND [ARGUMENTS...]
#
# The settings are also restored if the command fails or is interrupted. If the
# machine was turned off before that, restore them with `--restore`, which is
# what `tensor Linux apt-restore` runs:
#
#   bash install-linux-cross-dependencies.sh --restore
#
# The cross-compilers stay installed, because they do not need these settings.
# Nothing is changed if all packages are already installed.
#
# `tensor Linux build` runs this script by itself (see `linux/cross.py`).

# Paths that are deleted are written in full below, never as variables.
SOURCES_DIR="/etc/apt/sources.list.d"
BACKUP_DIR="/var/backups/tensor-apt"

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

# List the installed packages of the given architecture.
list_packages() {
    dpkg-query -W -f '${db:Status-Status} ${Package}:${Architecture}\n' 2>/dev/null \
        | sed -n "s/^[^ ]* \(.*:$1\)\$/\1/p" | sort
}

backup() {
    # `complete` is written last, so an unfinished backup is never used.
    sudo mkdir -p "$BACKUP_DIR/sources" &&
    sudo cp -a "$SOURCES_DIR/." "$BACKUP_DIR/sources" &&
    echo "$TARGET_ARCH" | sudo tee "$BACKUP_DIR/target" > /dev/null &&
    dpkg --print-foreign-architectures | sudo tee "$BACKUP_DIR/architectures" > /dev/null &&
    list_packages "$TARGET_ARCH" | sudo tee "$BACKUP_DIR/packages" > /dev/null &&
    sudo touch "$BACKUP_DIR/complete"
}

delete_backup() {
    sudo rm -rf /var/backups/tensor-apt
}

restore() {
    [ -d "$BACKUP_DIR" ] || return 0
    if [ ! -e "$BACKUP_DIR/complete" ]; then
        # Nothing was changed yet.
        delete_backup
        return
    fi
    log "Restoring the original apt settings..."

    local target added
    target="$(cat "$BACKUP_DIR/target")" || return 1

    sudo cp -a "$BACKUP_DIR/sources/ubuntu.sources" "$SOURCES_DIR/ubuntu.sources" || return 1
    if [ -e "$BACKUP_DIR/sources/ubuntu-ports.sources" ]; then
        sudo cp -a "$BACKUP_DIR/sources/ubuntu-ports.sources" "$SOURCES_DIR/ubuntu-ports.sources" || return 1
    else
        sudo rm -f /etc/apt/sources.list.d/ubuntu-ports.sources || return 1
    fi

    # An architecture can only be removed together with its packages.
    # `dpkg` is used instead of `apt-get`, because it never removes other packages.
    added="$(list_packages "$target" | comm -13 "$BACKUP_DIR/packages" -)"
    if [ -n "$added" ]; then
        # `libgcc-s1` is protected, even for an architecture that the machine does not use.
        # shellcheck disable=SC2086
        sudo dpkg --purge --force-remove-protected $added >&2 || return 1
    fi
    if ! grep -qx "$target" "$BACKUP_DIR/architectures" &&
       dpkg --print-foreign-architectures | grep -qx "$target"; then
        sudo dpkg --remove-architecture "$target" || return 1
    fi

    sudo apt-get update >&2 || log "Failed to update package lists. Run 'sudo apt-get update' later."
    delete_backup || return 1
    log "The original apt settings were restored."
}

finish() {
    local status=$?
    trap - EXIT
    trap '' INT TERM HUP
    if ! restore; then
        log "Failed to restore the apt settings. The backup is in '$BACKUP_DIR'."
        log "Try again with: tensor Linux apt-restore"
        [ "$status" -ne 0 ] || status=1
    fi
    [ -z "${KEEPALIVE_PID:-}" ] || kill "$KEEPALIVE_PID" 2>/dev/null
    exit "$status"
}

[ "$#" -gt 0 ] || fail "Usage: ARCH=arm64 bash $0 COMMAND [ARGUMENTS...]" "       bash $0 --restore"

# Two runs at the same time would restore each other's settings.
exec 9> "${XDG_RUNTIME_DIR:-/tmp}/tensor-apt.lock"
flock -n 9 || fail "Another cross-compilation setup is running."

if [ "$1" = "--restore" ]; then
    [ -d "$BACKUP_DIR" ] || log "There is nothing to restore."
    restore || fail "Failed to restore the apt settings. The backup is in '$BACKUP_DIR'."
    exit 0
fi

: "${ARCH:?}" # Linux cross-compilation architecture (x86, x86_64, armv7a, arm64)

case "$ARCH" in
    x86)
        TARGET_ARCH="i386"
        TRIPLET_ARCH="i686-linux-gnu"
        ;;
    x86_64)
        # The default architecture for Linux cross-compilation is x86_64, 
        # so no special packages are needed.
        exec "$@"
        ;;
    armv7a)
        TARGET_ARCH="armhf"
        TRIPLET_ARCH="arm-linux-gnueabihf"
        ;;
    arm64)
        TARGET_ARCH="arm64"
        TRIPLET_ARCH="aarch64-linux-gnu"
        ;;
    *)
        fail "The architecture '$ARCH' is not supported for Linux cross-compilation."
esac

[ -f "$SOURCES_DIR/ubuntu.sources" ] || fail "'$SOURCES_DIR/ubuntu.sources' was not found. Ubuntu 24.04 is required."

PACKAGES=(
    "gcc-$TRIPLET_ARCH"
    "g++-$TRIPLET_ARCH"
    "binutils-$TRIPLET_ARCH"
    "libffi-dev:$TARGET_ARCH"
    "libreadline-dev:$TARGET_ARCH"
    "liblzma-dev:$TARGET_ARCH"
    "libzstd-dev:$TARGET_ARCH"
    "zlib1g-dev:$TARGET_ARCH"
)

# Tells `tensor Linux build` that the packages are installed.
export TENSOR_CROSS_ARCH="$ARCH"

# With a backup, the packages are from a run that did not finish and must be removed.
if [ ! -d "$BACKUP_DIR" ] &&
   STATUS="$(dpkg-query -W -f '${db:Status-Status}\n' "${PACKAGES[@]}" 2>/dev/null)" &&
   ! grep -qvx "installed" <<< "$STATUS"; then
    exec "$@"
fi

log "Setting up Linux cross-compilation environment for architecture '$ARCH' (target: '$TARGET_ARCH', triplet: '$TRIPLET_ARCH')."

sudo -v || fail "Administrator access is required."

# Restore the settings of an earlier run that did not finish.
restore || fail "Failed to restore the apt settings. The backup is in '$BACKUP_DIR'."

backup || fail "Failed to back up the apt settings. Nothing was changed."
trap finish EXIT
trap 'exit 130' INT TERM HUP

# Keep the administrator access, so that a long build does not end with a password prompt.
( while sleep 60 && kill -0 $$; do sudo -n true || exit; done ) 9>&- > /dev/null 2>&1 &
KEEPALIVE_PID=$!

sudo dpkg --add-architecture "$TARGET_ARCH" || fail "Failed to add architecture '$TARGET_ARCH'."

if [[ "$ARCH" == "armv7a" || "$ARCH" == "arm64" ]]; then
    # Use Ubuntu Ports for ARM target packages while restricting the default Ubuntu repository 
    # to AMD64 packages to avoid architecture conflicts.
    sudo tee "$SOURCES_DIR/ubuntu-ports.sources" > /dev/null <<EOF || fail "Failed to add the Ubuntu Ports repository."
Types: deb
URIs: http://ports.ubuntu.com/ubuntu-ports/
Suites: noble noble-updates noble-backports noble-security
Components: main restricted universe multiverse
Architectures: $TARGET_ARCH
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
    sudo sed -i -e '/^Architectures:/d' -e '/^Components:/a Architectures: amd64' \
        "$SOURCES_DIR/ubuntu.sources" || fail "Failed to change the default Ubuntu repository."
fi

log "Installing cross-compilation packages for architecture '$ARCH'..."

sudo apt-get update || fail "Failed to update package lists."
sudo apt-get install -y "${PACKAGES[@]}" || fail "Failed to install cross-compilation packages for '$ARCH'."

"$@" 9>&-
