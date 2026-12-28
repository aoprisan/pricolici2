# Run from the repository root: fixture paths are relative to it.

default: all

check:
    blood check --all-errors

test:
    blood test

lint:
    blood lint

# `caps: []` stops the library providing host access, but not asking a caller
# for it with `needs`. This rejects both, and FFI, in every non-test file.
pure:
    #!/usr/bin/env sh
    set -eu
    files=$(git ls-files -co --exclude-standard -- '*.blood' ':!:*_tests.blood' ':!:pricolici-dump/*' ':!:package.blood' ':!:workspace.blood')
    [ -n "$files" ] || { echo "pure: no library files found" >&2; exit 1; }
    if grep -nE '^[^/]*(\b(needs|provide|extern|service|layer)\b|@c_fn|std\.(sys|os|tasks|Unsafe)\b)' $files; then
        echo "pure: the library must not use host services or FFI" >&2
        exit 1
    fi
    echo "ok: pure"

all: check test lint pure
