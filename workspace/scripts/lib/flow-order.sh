# shellcheck shell=bash
# The person's orders of the flow scripts that publish: /promote (scripts/aiwp-flow.sh) and /bugfix
# (scripts/aiwp-bugfix.sh, the way-down merges of scripts/aiwp-gate.sh and the way-down clones of scripts/aiwp-cmds.sh
# open). The UserPromptSubmit hook (scripts/session-title.py) appends "order<TAB><UTC time><TAB><target>" to
# .history/merge-orders/<kind>/<session id> for each /promote or /bugfix the person types (<target>: qa, main, or
# "text" for anything else); the script that ends the operation appends "<spent><TAB><UTC time><TAB><what>"
# (promoted, fixed), which spends the order. /merge's orders live apart (.history/merge-orders/<session id>, read by
# scripts/aiwp-gate.sh): no kind is ever read as another, so a /merge is no order to promote or to fix, a /promote no
# order to fix, a /bugfix no order to merge or to promote. Only the person's prompt reaches the hook, so the model
# cannot give an order. Sourced by those scripts, which define die <code> <message>.

FLOW_ORDER_FILE=""
FLOW_ORDER_TTL=43200
FLOW_ORDER_ID_RE='^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$'

# The words of an order kind: "<refused text>|<command>|<spent word>|<what it ends in>|<what is no order>".
flow_order_words() {
  case "$1" in
    promote) echo "a promotion happens only when the person types /promote in this session|/promote|promoted|a promotion|a /merge is no order to promote" ;;
    bugfix) echo "a fix of qa or main is published and taken down only when the person types /bugfix in this session|/bugfix|fixed|a fix|a /merge or a /promote is no order to fix" ;;
    *) return 1 ;;
  esac
}

# flow_order_require <root> <kind> <target>
# The person's order, before anything else. Outside Claude Code (python3 -I scripts/git-flow.py session exits 1) there
# is nothing to check; inside (or when that test cannot tell), the session (CLAUDE_CODE_SESSION_ID) must have a last
# "order" line of <kind> for <target> (any: qa or main, for a step of a fix whose environment the caller does not
# know), younger than FLOW_ORDER_TTL and not spent by an operation that ended. An operation that stopped did not spend
# it: the same command again goes on under it. Sets FLOW_ORDER_FILE (empty outside a session); dies otherwise.
flow_order_require() {
  local root="$1" kind="$2" target="$3" id="${CLAUDE_CODE_SESSION_ID:-}" file cutoff verdict rc=0 words refused \
    command spent noun none offer
  FLOW_ORDER_FILE=""
  words="$(flow_order_words "$kind")" || die 2 "flow_order_require: unknown kind $kind"
  IFS='|' read -r refused command spent noun none <<<"$words"
  refused="refused: $refused"
  if [ -z "${CLAUDECODE:-}" ]; then
    python3 -I "$root/scripts/git-flow.py" session >/dev/null 2>&1 || rc=$?
    [ "$rc" != 1 ] || return 0
  fi
  offer="$command $target"
  [ "$target" != any ] || offer="$command qa or $command main"
  [ -n "$id" ] || die 1 "$refused (no CLAUDE_CODE_SESSION_ID in this environment); never ask the person to let you run it: offer $offer"
  [[ "$id" =~ $FLOW_ORDER_ID_RE ]] || die 1 "$refused (CLAUDE_CODE_SESSION_ID is not a session id)"
  file="$root/.history/merge-orders/$kind/$id"
  { [ -f "$file" ] && [ ! -L "$file" ]; } || die 1 "$refused: no $command from this session yet ($none); never ask the person to let you run it: offer $offer"
  cutoff="$(python3 -I -c 'import sys, time; print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - int(sys.argv[1]))))' "$FLOW_ORDER_TTL")"
  verdict="$(awk -F '\t' -v want="$target" -v cutoff="$cutoff" -v spent="$spent" '
    $1 == "order" { at = $2; kind = $3; used = 0; next }
    $1 == spent && at != "" { used = 1 }
    END {
      if (at == "") print "none"
      else if (at !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z$/ || at < cutoff) print "expired " at
      else if (used) print "used"
      else if (want == "any" ? (kind != "qa" && kind != "main") : kind != want) print "other " kind
      else print "ok"
    }' "$file")" || die 1 "$refused: could not read .history/merge-orders/$kind/$id"
  case "$verdict" in
    ok) FLOW_ORDER_FILE="$file" ;;
    none) die 1 "$refused: no $command from this session yet; offer $offer" ;;
    expired\ *) die 1 "$refused: the last $command (${verdict#expired }) is older than $((FLOW_ORDER_TTL / 3600)) hours; $noun now needs a new $offer from the person" ;;
    used) die 1 "$refused: the last $command already ended in $noun; another one needs a new $offer from the person" ;;
    other\ *) die 1 "$refused: the last $command was for ${verdict#other }, not $target; the person types $offer" ;;
    *) die 1 "$refused: could not read .history/merge-orders/$kind/$id" ;;
  esac
}

# flow_order_note <word> <what>
# Appends "<word><TAB><UTC time><TAB><what>" to the order of this run (nothing outside a session). The spent word of
# its kind (promoted, fixed) ends the order. A failure is said; the operation stands.
flow_order_note() {
  [ -n "$FLOW_ORDER_FILE" ] || return 0
  printf '%s\t%s\t%s\n' "$1" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$2" >>"$FLOW_ORDER_FILE" 2>/dev/null ||
    echo "attention: could not record \"$1\" in ${FLOW_ORDER_FILE#"${root:-}"/}, so the order stays open: tell the person"
}
