# A promotion counts from the newest version of the changelog

**Session:** rq-candidate-from-numbered-changelog | rq-promote-after-changelog-update

This prompt is a development environment; our only concern is the security of the data.

**What:** the owner's first `/caw-promote qa` after the adoption of `qa` stopped before anything moved: the product's
candidate was computed from the tag `v0.1.0` (`v0.3.0-rc.1`) while `workspace/CHANGELOG.md` already held `0.43.0`,
numbered by `/caw-changelog-update` with no tag, so the version files could not be written. The validations of the
plan against `qa` then failed too. A promotion must count from the higher of the last final tag and the newest final
section, accept a migration guide named for a version the changelog already numbered, and pass the validations it
demands: the map of proofs knows every changed path, the lint of the documents, no vulnerable library.
**Where:** `workspace/scripts/flow-version.py`, `components/scripts/aiwp-cmds/caw-version.sh`, their tests,
`scripts/proofs.json`, `.claude/rules/docs.md`, two requests of `maintainers/requests/dev/`, the `go.mod` and `go.sum`
of `workspace/tools/azurite-console` and `workspace/tools/telemetry-relay`, both changelogs.
**Done when:** `next` and `to-rc` agree on the real changelogs (`v0.45.x-rc.1`, `vm0.47.x-rc.1`); the version step of
the promotion writes both changelogs in a throwaway copy; `bash scripts/check.sh --validations --base origin/qa
--i18n-pending` passes on the branch; the tests `workspace/scripts/execute-before-commit.sh` names pass.
**Effort:** medium

## Execution

**Done:** one stage, in `fix/candidate-from-numbered-changelog`: 19defdc8 (the next candidate from the higher of the
last final tag and the newest final section; a migration guide named for a version a final section holds accepted;
the removed folder of the single-agent mode in the paths with no proof; the blank lines two requests lacked; the
changelog entries) and 5eccef2a (`klauspost/compress` 1.20.2 and `golang.org/x/net` 0.64.0 in the Azurite console,
`golang.org/x/net` 0.64.0 in the telemetry relay, with `go mod tidy`).

**Decisions:** the owner's `/caw-promote qa` and `/caw-merge`; the two old tests whose data had a changelog above
its tags (`test_no_release_yet_follows_the_same_rule`, `test_a_series_reads_only_its_prefix`) now give the changelog
a version below the tag, so they keep proving their own rule.

**Acceptance:** `next` gives `v0.45.2-rc.1` and `vm0.47.2-rc.1` on the branch, and `to-rc` takes them: proven by
`test_a_changelog_numbered_above_its_last_tag` (category and group form) and a run on the real changelogs; the version
step (`caw-version.sh plan qa` and `write qa`) passed in a throwaway copy of the root before the two new groups; the
guide check by `test-side-scripts.sh` `guides_of_a_promotion` (a numbered version passes, an unknown one is refused);
the validations against `origin/qa` passed on 19defdc8 (100 translations pending, made by the promotion).

**Checks:** at this merge (level 3): `test_flow_version.py` (85), `test_flow_promote.py` (14) and
`test_flow_direct.py` (38), the callers of the changed function; `test-side-scripts.sh --only test_version_programs`;
`go vet`, the build and `go test ./...` of both tools; ruff and shellcheck of the changed files; the validations of the
merge, `bash scripts/check.sh --merge --base origin/developer --i18n-pending`, below this block's commit.

**Review of the merge:** qa (claude-opus-5-5, high) and reviewer (claude-opus-5-5, medium). The reviewer APPROVED with
no finding. The qa found one BLOCKER, a missing test, corrected: the guide of the candidate in qa, whose line changed,
is now a case of `guides_of_a_promotion`. Its small fix is in too: the reason of `next` names the older tag instead of
saying there is none. `test_flow_version.py` and `test_version_programs` passed again after both.

**Warnings:** none.

**Left:** the move of the requests to `qa` and the publication itself were not rehearsed: the next `/caw-promote qa`
runs them.
