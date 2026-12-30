#!/bin/sh
# ps -o pid --no-headers --ppid <pid>, the one call of Stryker, for an image with no ps (execution_flow/mutation.py):
# the children of a process, from /proc. Exit: 0 it has one; 1 it has none.
for last; do :; done
found=1
for file in /proc/[0-9]*/stat; do
  read -r line <"$file" 2>/dev/null || continue
  rest=${line##*) }
  # shellcheck disable=SC2086 # the fields, one word each
  set -- $rest
  [ "$2" = "$last" ] && echo "${line%% *}" && found=0
done
exit "$found"
