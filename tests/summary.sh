#!/bin/sh
# A cached, repeated or partial summary cannot attest to a fresh execution.
set -eu
case "$1" in 1|20) ;; *) exit 2 ;; esac
test "$2" = "ok listed=0 picked=$1 executed=$1 passed=$1 failed=0 skipped=0 refused=0"
