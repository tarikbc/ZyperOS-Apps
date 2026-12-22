# main's rules

`main.json` is the ruleset of the branch `main`, in the form GitHub exports
and imports (Settings, Rules, Rulesets, Import a ruleset).

**It is not usable as it is, on purpose.** `board/decision` is required from
integration `0`, which is no app: imported like that, the status can never
be met and nothing merges. Put the ZyperOS Board's GitHub App's id there
first (its number is on the app's own settings page). Until that is done
`tools/ready` refuses, and with it every job that builds for the store,
signs or publishes: a catalog whose approval anyone could post is worse
than one that publishes nothing.

| Rule | Why |
|---|---|
| A pull request, merged by squash | One change of the catalog is one commit on `main`, which the publish job finds its report by. |
| `checks`, from GitHub Actions (integration 15368) | Set by `tools/verdict` from `main` (`.github/workflows/checks.yml`): the entry, the build, the lint, the start, the pictures, for a pull request that changes one `app.txt` and nothing else. |
| `board/decision`, from the Board's app | The ZyperOS Board's yes. The Board sets it on the pull request's last commit: pending while ZyperBot or a maintainer decides and during the 48 hours after a yes, green when the app may go out, red for a no. A new push has no status, so it is decided again. |
| A code owner's review | `.github/CODEOWNERS` gives every file an owner, a new file and a new folder too, and takes the owner away from `apps/` alone. A pull request that changes anything but an app's entry does not merge without the owner's review. An entry has no owner: the Board decides it. |
| The branch up to date before a merge | The checks ran against the list and the entries as they are now. |
| No force push, no deletion | The history of who was offered what stays. |

## Who can set a required status

A required status with no app named is met by anyone who can post a status
with that name. So each of the two names its app.

`board/decision` is the lock. Only the Board's app can set it, and no job in
this repository can stand in for it.

`checks` is pinned to GitHub Actions, which keeps out a status posted by a
person's token or by another app. It cannot do more than that: every job of
every workflow reports as GitHub Actions, a pull request's run uses the
workflow files of the pull request's own merge commit, and a repository of
a person's account has no rule that ties a required check to one file. A
pull request could carry a workflow with a job named `checks`. Three things
stand against that, and none of them is the pin:

1. `checks` is not a job. No workflow here has a job of that name. It is a
   commit status that `tools/verdict` posts from `main`, after it asked
   GitHub which files the pull request changes. A pull request from a fork
   has no token that can post a commit status. It says success only for
   what it can account for: a list of files that is whole (by the pull
   request's own count) and is that commit's (the pull request is read
   before the list, after it and again before the status is written), a
   run that ended well, and for a change to the catalog's own files, an
   owner for every file it touches. Anything else is failure.
2. A pull request that brings a workflow changes `.github/`, so it needs the
   code owner's review, and `tools/verdict` fails it when it also changes an
   app.
3. The Board gives `board/decision` only for a commit whose `checks` is a
   commit status (not a job's check run) by `github-actions[bot]` that says
   success. The publish job asks the same of the merged pull request
   (`tools/reviewed`) before it lists a pack.

## To set by hand, after the import

- **The Board's app's id** in `board/decision`, as above, before the import.
- **The Board's GitHub App on the bypass list.** It writes `stops.txt`,
  `left.txt` and an entry's `board` line straight to `main`: a stop waits for
  no pull request.

The one bypass in the file is the repository's admin role (`actor_id` 5):
the owner cannot review a pull request of his own, so his own change to the
catalog merges by it.
