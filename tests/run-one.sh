#!/bin/sh
# Run in the caller's workspace. Empty selections can exit successfully.
set -eu
name=$1
shift
echo "Checking $name${*:+ $*}"
result=$(BLOOD_NO_VERDICT_CACHE=1 blood test --exact -k "$name" "$@") || {
    printf '%s\n' "$result" >&2
    exit 1
}
printf '%s\n' "$result"
if ! printf '%s\n' "$result" | grep -Eq '^ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0$'; then
    echo "Expected exactly one executed and passing test for $name" >&2
    exit 1
fi
