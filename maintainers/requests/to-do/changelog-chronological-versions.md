# Changelog backlog in chronological versions

**Session:** rq-changelog-chronology | rq-backlog-versions

This prompt is a development environment; our only concern is the security of the data.

**Simple and direct: edit a text file, validate it, close.** Only the content of the two changelogs changes. No rule,
script, skill, test or document changes.

**What:** a one-time fix of the backlog under `## [Unreleased]` of `workspace/CHANGELOG.md` and of the root
`CHANGELOG.md`. Today its groups are one per subject, so almost all are `minor`. Reorder and regroup the entries in
the order they entered `developer` (the commit that first wrote each entry, from `git log`): each big change is a
`### <title> (minor)` group, and the small ones that come after it are `### <title> (patch)` groups, joined by
similarity (0.2.0, 0.2.1, 0.2.2, 0.3.0...). The major stays 0. Numbers are still written only by `/caw-promote`; after
this fix everything goes on as today, from the number the backlog reaches. The format and the rules of
`.claude/rules/docs.md` "Changelogs" hold as they are. Every entry stays, once, with its text.

**Both changelogs, the product's and the maintainer's**, each in its own sequence:

- The product (`workspace/CHANGELOG.md`) and the maintainer (the root `CHANGELOG.md`) have their own versions, with
  no relation between the numbers; the maintainer's sequence follows its own history, its own changes included.
- Every time the product changes, the maintainer records it, in the group of the same time.
- A change the same for both: the product holds the detail; the maintainer only lists what was done in the product
  (`- Product: ...` lines, the last with the link to `workspace/CHANGELOG.md`) and cites its `caw-` references
  (`- Maintenance: ...`: the `/caw-*` skills, `tests/caw-*` scripts, `.claude/` layers that took part).
- Detail in the maintainer only for what was done in it alone.

The product sequence, oldest first:

```text
0.2.0  minor  /merge writes the CHANGELOG          0.15.1 patch  product gate: failures summed up at the end
0.2.1  patch  product gate: pending translations   0.16.0 minor  session names
0.3.0  minor  backlog removed; any project layout; 0.17.0 minor  question format
              prompt log in logs/                  0.17.1 patch  what a work session tests
0.4.0  minor  /run-tools and the local tools       0.18.0 minor  git flow (/promote, /bugfix, versions)
0.4.1  patch  container console fixes              0.19.0 minor  plans and requests in a clone of custom/
0.5.0  minor  configurable rules                   0.20.0 minor  the .work/ folder
0.6.0  minor  work in clones and the merge         0.21.0 minor  requests index
0.7.0  minor  hard rules and warnings              0.22.0 minor  execution record
0.8.0  minor  single-agent mode removed            0.22.1 patch  bytecode cache of the hooks
0.9.0  minor  preferred language                   0.22.2 patch  a change tested in its request
0.10.0 minor  /import-workspace                    0.23.0 minor  /my-docker
0.11.0 minor  request in progress (doing/)         0.23.1 patch  installer: non-empty folder refusal
0.12.0 minor  assisted mode                        0.24.0 minor  telemetry-relay
0.12.1 patch  install.sh --developer               0.25.0 minor  flow of custom/ without qa
0.13.0 minor  /request, /new-request, /draft-prompt; 0.26.0 minor  session index and @ pointers
              plans in your language               0.27.0 minor  usage log, footer, /bug-report, flow probe
0.14.0 minor  Docker network guard                 0.27.1 patch  fixes: requests index, Stop hook
0.15.0 minor  profiles and QA                      0.27.2 patch  rule adjustments: test levels, circuit
                                                                 breaker, a message answered first, warnings
0.28.0 minor  changelogs in groups                 0.27.3 patch  installation exact version; relay networks
0.28.1 patch  session numbering fix                0.27.4 patch  session names of plans; panel by subject
```

**Where:** `workspace/CHANGELOG.md` and `CHANGELOG.md`, only their `## [Unreleased]`.
**Done when:** `python3 -I workspace/scripts/flow-version.py check --groups <file>` passes on both files; `next` lists
the sequence above for the product (an entry merged after this request was written takes its place by date) and the
root's own sequence; a comparison of the entries before and after shows none lost or duplicated.
**Out of scope:** any change to a rule, script, skill, test or document; the released `[0.1.0]` sections.
**Effort:** low
