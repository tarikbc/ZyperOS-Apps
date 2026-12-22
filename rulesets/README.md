# main's rules

`main.json` is the ruleset of the branch `main`, in the form GitHub exports
and imports (Settings, Rules, Rulesets, Import a ruleset).

| Rule | Why |
|---|---|
| A pull request, merged by squash | One change of the catalog is one commit on `main`, which the publish job finds its report by. |
| `checks` must pass | The job of `.github/workflows/pr.yml`: the entry, the build, the lint, the start, the pictures. |
| `board/decision` must pass | The ZyperOS Board's yes. The Board sets it on the pull request's last commit: pending while ZyperBot or a maintainer decides and during the 48 hours after a yes, green when the app may go out, red for a no. A new push has no status, so it is decided again. |
| The branch up to date before a merge | The checks ran against the list and the entries as they are now. |
| No force push, no deletion | The history of who was offered what stays. |

Two things the file cannot hold until they exist, to set by hand after the
import:

- **The Board's GitHub App on the bypass list.** It writes `stops.txt`,
  `left.txt` and an entry's `board` line straight to `main`: a stop waits for
  no pull request.
- **`board/decision` pinned to that app** (the status check's "source"), so
  a status of that name set by any other token does not count.

The one bypass in the file is the repository's admin role (`actor_id` 5),
for a change to the catalog itself, which the Board gives no decision on.
