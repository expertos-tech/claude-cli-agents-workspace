#!/usr/bin/env bash
# The old place of scripts/caw-guard.sh, kept only to refuse: it runs nothing, so a session or a work clone still
# holding this path stops and reads the rules again (the owner's decision of 2026-12-29). The request
# remove-tests-stubs removes it.
echo 'Scripts moved: read the project rules again in full.' >&2
exit 2
