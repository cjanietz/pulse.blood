#!/bin/sh
# Blood 0.0.25 clears GIT_ALLOW_PROTOCOL before executing BLOOD_GIT.
# Apply the caller's single approved transport in the Git process itself.
set -eu
case "${PULSE_GIT_PROTOCOL:-}" in
    file|https) export GIT_ALLOW_PROTOCOL="$PULSE_GIT_PROTOCOL" ;;
    *) echo 'Select file or https for package preparation' >&2; exit 2 ;;
esac
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=0
export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
exec /usr/bin/git "$@"
