# Source from the checkout root. Select the same pair for shell and Python children.
: "${PULSE_TOOLCHAIN:?Set PULSE_TOOLCHAIN to the private Blood 0.0.25 directory}"
: "${PULSE_CACHE:?Set PULSE_CACHE to an empty private directory for this run}"
case "$PULSE_TOOLCHAIN" in /*) ;; *) echo 'Use an absolute PULSE_TOOLCHAIN' >&2; exit 1 ;; esac
case "$PULSE_CACHE" in /*) ;; *) echo 'Use an absolute PULSE_CACHE' >&2; exit 1 ;; esac
PULSE_TOOLCHAIN=$(cd -P "$PULSE_TOOLCHAIN" && pwd -P) || exit 1
PULSE_CACHE=$(cd -P "$PULSE_CACHE" && pwd -P) || exit 1
export PULSE_TOOLCHAIN PULSE_CACHE
case "$PATH" in "$PULSE_TOOLCHAIN":*) ;; *) export PATH="$PULSE_TOOLCHAIN:$PATH" ;; esac
unset BLOOD_TOOLCHAIN_ACTIVE BLOOD_DB BLOOD_STD_STORE BLOOD_PKG_OFFICIAL_REPO BLOOD_TOOLCHAIN_REPO
unset BLOOD_RELEASE_REPO BLOOD_PKG_ALLOW_LOCAL GIT_CONFIG_PARAMETERS GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_CONFIG GIT_ASKPASS SSH_ASKPASS
unset PULSE_GIT_PROTOCOL
pulse_git_program="$(pwd -P)/tests/git-transport.sh"
export BLOOD_TOOLCHAIN=local BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export BLOOD_CACHE_DIR="$PULSE_CACHE/workspaces" BLOOD_GIT=/usr/bin/false BLOOD_OFFLINE=1
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=0
export GIT_ALLOW_PROTOCOL=file GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
export PLAYWRIGHT_BROWSERS_PATH="$PULSE_CACHE/browsers" PLAYWRIGHT_SKIP_BROWSER_GC=1
export PIP_CACHE_DIR="$PULSE_CACHE/pip" PYTHONDONTWRITEBYTECODE=1

pulse_graph() {
    pulse_digest=$(shasum -a 256 "$1") || exit 1
    export BLOOD_PKG_CACHE="$PULSE_CACHE/0.0.25/${pulse_digest%% *}"
}

# Keep each disposable client's build database out of both source and package trees.
pulse_scratch() {
    pulse_work=$work
    trap 'rm -rf "$pulse_work"' EXIT
    trap 'exit 1' HUP INT TERM
    pulse_build=$(mktemp -d "$PULSE_CACHE/session.XXXXXXXX")
    export BLOOD_CACHE_DIR="$pulse_build"
    trap 'rm -rf "$pulse_work" "$pulse_build"' EXIT
}

# Call only inside a preparation subshell. Ordinary replays keep Git disabled.
pulse_acquire() {
    case "${1:-}" in
        file) ;;
        https) test "${PULSE_OFFLINE:-0}" != 1 || { echo 'Preparation disabled during offline replay' >&2; exit 1; } ;;
        *) echo 'Unknown package transport' >&2; exit 2 ;;
    esac
    test -x "$pulse_git_program" || { echo 'Missing executable tests/git-transport.sh' >&2; exit 1; }
    unset BLOOD_OFFLINE
    export BLOOD_GIT="$pulse_git_program" PULSE_GIT_PROTOCOL="$1" GIT_ALLOW_PROTOCOL="$1"
}

pulse_fetch() (
    pulse_acquire https
    blood pkg fetch
)

pulse_replay() {
    cmp "$1" package.lock || return 1
    blood pkg lock --offline || return 1
    cmp "$1" package.lock
}

pulse_graph package.lock
python3 -B tests/runtime.py || exit 1
