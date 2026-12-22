# Archive

What left the work: `requests/` (requests in production for more than the days of `/archive`), `plans/` (plans
promoted for more than those days) and `dropped/` (requests and plans dropped by `/request --drop` and
`/draft-prompt --drop`), each with its entry in `index.json`, written only by `scripts/index.py`.

Nothing here is read unless the person asks: no skill, rule or session lists these folders or opens their files on
its own. `/new-request --status --archive <days>` lists what was archived in the last days.
