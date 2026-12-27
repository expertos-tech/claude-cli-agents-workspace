# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, product side: the productions of the git flow. A fragment whose way to run is
# that of product-flow.sh (the head of the git flow's suite of the product and its groups: promote_fixture, promote,
# promote_order, promote_remote, prod_qa, prod_push, has, rc_is, eq, check). Each one writes the command lines of today
# and asserts what the command does today; the parity compares the rest.
# SC2319, SC2154, SC2034, SC2329: as in product-flow.sh.
# shellcheck disable=SC2319,SC2154,SC2034,SC2329

# S-400 (I-763, I-764): the first production of a repository whose main holds a commit of developer the candidate
# lacks: main is joined to the candidate, and developer, whose tip the final commit holds through that join but qa as
# it was does not, gets a close commit of its own (the join holds its commits without their code).
test_s_400() {
  promote_fixture
  parity_flow_owner
  local remote old
  remote="$(promote_remote globex/shop-web)"
  prod_qa globex --untested globex/shop-web
  old="$(prod_push globex/shop-web developer legacy.txt "- Legacy export.")"
  git -C "$remote" update-ref refs/heads/main "$old"
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 0
  has "developer gets a close commit of v1.0.1 (a join holds its commits without their code)"
  eq "the close commit of developer" "chore(release): close v1.0.1" "$(git -C "$remote" log -1 --format=%s developer)"
  git -C "$remote" cat-file -e "developer:legacy.txt"
  check "developer keeps the code the join left out of main" $?
}
