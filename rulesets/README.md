# main's rules

`main.json` is the ruleset of the branch `main`, in the form GitHub exports
and imports (Settings, Rules, Rulesets, Import a ruleset).

`board/decision` is required from integration `6370255`, the ZyperOS Board's
own GitHub App (its number is on the app's settings page). With no app
named there, anyone who can post a status could approve an app, so
`tools/ready` refuses a file with `0` or none, and with it every job that
builds for the store, signs or publishes.

| Rule | Why |
|---|---|
| A pull request, merged by squash | One change of the catalog is one commit on `main`, which the publish job finds its report by. |
| `checks`, from GitHub Actions (integration 15368) | Set by `tools/verdict` from `main` (`.github/workflows/checks.yml`): the entry, the build, the lint, the start, the pictures, for a pull request that changes one `app.txt` and nothing else. |
| `board/decision`, from the Board's app | The ZyperOS Board's yes. The Board sets it on the pull request's last commit: pending while ZyperBot or a maintainer decides and during the 48 hours after a yes, green when the app may go out, red for a no. A new push has no status, so it is decided again. |
| A code owner's review | `.github/CODEOWNERS` gives every file an owner, a new file and a new folder too, and takes the owner away from `apps/` alone. A pull request that changes anything but an app's entry does not merge without the owner's review. An entry has no owner: the Board decides it. |
| The branch need not be up to date before a merge | The Board merges, and it cannot update a maker's branch. With the rule on, every merge would leave each other open pull request behind `main`, its maker would have to push, and a push is decided again from the start, 48 hours and all. Nothing is lost by it: an app's pull request changes one file that no other app's does, and the publish job builds what was merged again and holds it to the report. |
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
   commit status (not a job's check run) that says success, by GitHub
   Actions' own account: its login, its kind and its number. The publish
   job asks the same of the merged pull request (`tools/reviewed`) before
   it lists a pack.

## Who merges

The Board. After its yes it merges the pull request itself, by squash, at
the commit it reviewed: GitHub refuses the merge of a pull request that
moved. No workflow here merges anything, and a maintainer does not merge
an app's pull request by hand. The Board's GitHub App needs no bypass for
that: both statuses are green by then, and an entry has no code owner. It
needs the bypass for what it writes straight to `main`.

What the Board asks GitHub before its yes, and again before the merge, is
what `tools/verdict` and `tools/reviewed` ask here (`tools/lib/pulls.py`):
the pull request open, into `main`, still at the commit reviewed, one entry
changed by a list that is whole, and `checks` green as a commit status by
GitHub Actions' own account, linked to the run whose report it reads.

## To look at, after the import

The bypass list on GitHub must show both of the file's bypasses. Add one
that the import left out.

- **The Board's GitHub App** (`actor_id` 6370255). It writes `stops.txt`,
  `left.txt` and an entry's `board` line straight to `main`: a stop waits for
  no pull request.
- **The repository's admin role** (`actor_id` 5). The owner cannot review
  their own pull request, so their own change to the catalog merges by it.
