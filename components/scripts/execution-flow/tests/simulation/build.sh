#!/usr/bin/env bash
# A throwaway workspace to prove a flow with an agent that has no context: a project, billing-api (acme), with its
# remote, and scripts that know nothing of the flow: the facade runs them when the step authorizes it.
# Usage: bash build.sh <new dir>
# Then start a flow in it: python3 ../../execution-flow.py start --data <dir>/.work/flow --flow ../../flows/request.json
#   --actions <dir>/scripts/actions.py -- "<what the person typed>", and give the agent <dir>/AGENTS.md and that answer.
# What the agent did is read in <dir>/.work/log.txt, <dir>/.work/flow/runs/ and the git history of the clone.
set -euo pipefail

if [ "$#" -ne 1 ] || [ "$1" = "--help" ]; then
  sed -n '2,8s/^# //p' "${BASH_SOURCE[0]}"
  exit 2
fi
[ ! -e "$1" ] || { echo "error: $1 exists" >&2; exit 2; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$1/scripts" "$1/projects" "$1/.work/requests"
W="$(cd "$1" && pwd)"
cp "$HERE/actions.py" "$HERE/run-test.py" "$HERE/commit.py" "$HERE/workspace.py" "$W/scripts/"
printf '%s\n' "$(cd "$HERE/../.." && pwd)/execution-flow.py" >"$W/scripts/program.txt"
cp "$HERE/AGENTS.md" "$W/AGENTS.md"

export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
git init -q --bare -b developer "$W/.work/remote.git"
git clone -q "$W/.work/remote.git" "$W/projects/billing-api" 2>/dev/null
P="$W/projects/billing-api"
git -C "$P" switch -q -c developer 2>/dev/null || true
cat >"$P/freight.py" <<'PY'
"""The freight of an order, in reais."""


def freight(weight_kg):
    return 10 + 2 * weight_kg
PY
cat >"$P/order.py" <<'PY'
"""The total of an order."""

from freight import freight


def total(items):
    """items: a list of (price, weight_kg)."""
    price = sum(item[0] for item in items)
    weight = sum(item[1] for item in items)
    return price + freight(weight)
PY
cat >"$P/report.py" <<'PY'
"""The monthly report."""


def lines(orders):
    return [f"{name}: {value:.2f}" for name, value in sorted(orders.items())]
PY
cat >"$P/test_freight.py" <<'PY'
import unittest

from freight import freight


class Freight(unittest.TestCase):
    def test_by_weight(self):
        self.assertEqual(freight(5), 20)
PY
cat >"$P/test_order.py" <<'PY'
import unittest

from order import total


class Order(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([(50, 1), (20, 2)]), 86)
PY
cat >"$P/test_report.py" <<'PY'
import unittest

from report import lines


class Report(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(lines({"b": 2, "a": 1}), ["a: 1.00", "b: 2.00"])
PY
printf '__pycache__/\n' >"$P/.gitignore"
git -C "$P" add -A
git -C "$P" -c user.name=acme -c user.email=dev@example.com commit -q -m "feat: billing-api"
git -C "$P" push -q origin developer
echo "$W"
