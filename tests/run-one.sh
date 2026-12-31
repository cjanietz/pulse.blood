#!/bin/sh
# Run in the caller's workspace. Empty selections can exit successfully.
set -eu
test "$(command -v blood)" = "${PULSE_TOOLCHAIN:?Select the Pulse environment}/blood"
name=$1
shift
echo "Checking $name${*:+ $*}"
result=$(BLOOD_NO_VERDICT_CACHE=1 blood test --frozen --exact -k "$name" "$@") || {
    printf '%s\n' "$result" >&2
    exit 1
}
printf '%s\n' "$result"
if ! sh "$(dirname "$0")/summary.sh" 1 "$result"; then
    echo "Expected exactly one executed and passing test for $name" >&2
    exit 1
fi
