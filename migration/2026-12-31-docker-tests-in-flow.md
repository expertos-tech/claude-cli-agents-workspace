# Migration guide: 2026-12-31-docker-tests-in-flow

- Work: 2026-12-31-docker-tests-in-flow
- Branch: fix-main/docker-tests-in-flow
- Target: main
- Lower: qa

## Repository: claude-cli-agents-workspace

## C-1: a test of a flow that uses docker runs, or is asked about, and counts

Merge: `qa` changed none of its files since the base of the fix. The two components go together: `workbranch` says in
its refusal that the step ends with `barred`, and `execution-flow` turns that into the question.
