#!/usr/bin/env bash
# A throwaway workspace with the product's own scripts, to prove the flows on the real commands: workspace/ copied, its
# components in scripts/components/, a project (billing-api, acme) and custom/, each with a bare remote beside it.
# Two requests in to-do: free-freight (one step) and report-currency (two steps). The secret scan is a stand-in that
# finds nothing. Usage: bash build-workspace.sh <product dir> <new dir>
#   <product dir>: the folder of the product (workspace/ of its repository), only read
# Then, for every command in it: source <new dir>/env.sh
set -euo pipefail

if [ "$#" -ne 2 ] || [ "$1" = "--help" ]; then
  sed -n '2,8s/^# //p' "${BASH_SOURCE[0]}"
  exit 2
fi
[ -f "$1/scripts/aiwp-cmds.sh" ] || { echo "error: $1 is no product folder" >&2; exit 2; }
[ ! -e "$2" ] || { echo "error: $2 exists" >&2; exit 2; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
PRODUCT="$(cd "$1" && pwd -P)"
mkdir -p "$2"
W="$(cd "$2" && pwd -P)"
cp -R "$PRODUCT/." "$W/"
mkdir -p "$W/scripts/components" "$W/remotes" "$W/projects" "$W/.work/requests"
for component in "$HERE"/../../../*/; do cp -R "$component" "$W/scripts/components/"; done
printf '#!/usr/bin/env bash\nexit 0\n' >"$W/no-secrets.sh"
chmod +x "$W/no-secrets.sh"
cat >"$W/env.sh" <<ENV
export AIWP_COMPONENTS="$W/scripts/components" AIWP_SECRETS_CMD="$W/no-secrets.sh"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=acme GIT_AUTHOR_EMAIL=dev@example.com GIT_COMMITTER_NAME=acme GIT_COMMITTER_EMAIL=dev@example.com
ENV
# shellcheck source=/dev/null
source "$W/env.sh"

repository() { # <folder>: its files committed on developer, with a bare remote
  git init -q --bare -b developer "$W/remotes/$(basename "$1").git"
  git -C "$1" init -q -b developer
  git -C "$1" add -A
  git -C "$1" commit -q -m "feat: $(basename "$1")"
  git -C "$1" remote add origin "$W/remotes/$(basename "$1").git"
  git -C "$1" push -q -u origin developer
}

bash "$HERE/build.sh" "$W/simulated" >/dev/null
mkdir -p "$W/projects/billing-api"
cp "$W/simulated/projects/billing-api/"*.py "$W/simulated/projects/billing-api/.gitignore" "$W/projects/billing-api/"
rm -rf "$W/simulated"
repository "$W/projects/billing-api"
printf '#!/usr/bin/env bash\nexec python3 -I -B "%s/scripts/components/execution-flow/workspace-flow.py" --root "%s" --side "%s/scripts/components/execution-flow/sides/product.json" "$@"\n' "$W" "$W" "$W" >"$W/scripts/flow.sh"
mkdir -p "$W/custom/requests/to-do"
SAFE='This prompt is a development environment; our only concern is the security of the data.'
cat >"$W/custom/requests/to-do/free-freight.md" <<MD
# Free freight

**Session:** rq-frete-gratis | rq-pedido-sem-frete

$SAFE

**What:** An order whose price is 100 reais or more pays no freight.
**Where:** billing-api, the total of the order.
**Done when:** An order of 100 reais pays no freight; one of 99 pays it.
**Effort:** low
MD
cat >"$W/custom/requests/to-do/report-currency.md" <<MD
# The report in reais

**Session:** rq-relatorio-em-reais | rq-moeda-relatorio

$SAFE

## 4. Business rules

- BR-1: Each line of the report shows R\$ before the value.
- BR-2: The last line of the report is the total of the orders, as "total: R\$ <value>".

## 5. Acceptance criteria

- AC-1: Given the orders a 1 and b 2, when the report is made, then its first line is "a: R\$ 1.00".
- AC-2: Given the same orders, when the report is made, then its last line is "total: R\$ 3.00".

## 11. Steps and effort

### step1: the currency

Covers: BR-1, AC-1.

### step2: the total

Covers: BR-2, AC-2.
MD
STEP='"profile": ["developer"], "model": "claude-opus-5-5", "effort": "low", "status": "pending"'
index() { python3 -I -B "$W/scripts/index.py" --root "$W/custom" "$@" >/dev/null; }
index add request free-freight summary="orders of 100 reais or more pay no freight" keywords='["freight"]' focus=billing-api \
  type=feat ready=true round=1
index add request report-currency summary="the report shows reais and the total" keywords='["report"]' focus=billing-api \
  type=feat ready=true round=2 steps="[{\"id\": \"step1\", $STEP}, {\"id\": \"step2\", $STEP}]"
repository "$W/custom"
# The session: the skills, and the hooks of the flow beside the one that records the order of a merge.
mkdir -p "$W/.claude"
cp -R "$W/rules/skills" "$W/.claude/skills"
for skill in request merge new-request; do cp "$HERE/../../skills/$skill/SKILL.md" "$W/.claude/skills/$skill/SKILL.md"; done
python3 - "$HERE/../../hooks.json" "$W/.claude/settings.json" "$W" <<'PY'
import json
import sys

hooks, target, root = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
title = 'python3 -I -B "$CLAUDE_PROJECT_DIR/scripts/session-title.py" "$CLAUDE_PROJECT_DIR"'
hooks['UserPromptSubmit'].insert(0, {'hooks': [{'type': 'command', 'command': title, 'timeout': 10}]})
allow = ['Bash(bash scripts/flow.sh:*)', 'Bash(git:*)', 'Bash(ls:*)', 'Bash(cat:*)', 'Read', 'Edit', 'Write', 'Agent']
json.dump({'hooks': hooks, 'permissions': {'allow': allow}, 'language': 'portuguese'}, open(target, 'w'), indent=2)
PY
echo "$W"
