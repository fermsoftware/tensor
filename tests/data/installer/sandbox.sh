#!/usr/bin/env bash

# Runs a command with the apt and dpkg directories of the machine replaced by
# those in $SANDBOX. Must be started with `unshare --map-root-user --mount`.

set -e

for directory in /etc/apt /var/lib/dpkg /var/backups /var/log; do
    mount --bind "$SANDBOX$directory" "$directory"
done

exec "$@"
