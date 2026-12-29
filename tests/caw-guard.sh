#!/usr/bin/env bash
# The old place of the root guard's hook command, kept so a session started before the move of the maintenance's
# scripts to scripts/ (its hooks read at start: bash tests/caw-guard.sh bash|write) is still judged: a missing file is
# a non-blocking hook error, and the guard would stop judging that session. It runs scripts/caw-guard.sh with the same
# arguments and stdin. The request remove-tests-stubs removes it.
exec bash "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/scripts/caw-guard.sh" "$@"
