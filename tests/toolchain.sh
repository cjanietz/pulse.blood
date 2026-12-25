#!/bin/sh
set -eu

compiler=$(blood -V)
echo "$compiler"
case "$compiler" in
    "blood 0.0.20 "*) ;;
    *) echo "Expected Blood 0.0.20" >&2; exit 1 ;;
esac

# Resolve the Blood installer symlink before looking for the standard store.
binary=$(realpath "$(command -v blood)")
store="$(dirname "$binary")/std-store/sysroot.k2"
# The compiler reports its expected vintage even when the store is absent.
sysroot_sha=53e9a58c9f649818f7acc212ee9dd99c9215927006e5194245e68cadc7395a9a
if [ ! -r "$store" ] || ! printf '%s  %s\n' "$sysroot_sha" "$store" | shasum -a 256 -c -q -; then
    echo "Expected Blood 0.0.20 standard store at $store" >&2
    exit 1
fi

clang_version=$(clang --version)
echo "$clang_version" | head -n 1
major=$(echo "$clang_version" | sed -n '1s/.*clang version \([0-9][0-9]*\).*/\1/p')
if [ -z "$major" ] || [ "$major" -lt 16 ]; then
    echo "Expected Clang 16 or newer" >&2
    exit 1
fi
