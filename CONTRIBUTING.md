# Contributing

There are two kinds of pull request here, and one pull request is never
both.

## An app

One file, `apps/<id>/app.txt`, and nothing else: a new app, a new version,
or the file's removal. [README.md](README.md) has the steps and what is
checked. Fill in the pull request's form; the checks and the ZyperOS Board
do the rest.

What saves a round:

- Run `zyper check --strict` first. A warning there is a refusal here.
- `commit` is the full hash the tag points at. If you move the tag, the
  entry no longer matches, and the build is refused.
- Raise `build` in `zyper.manifest` with every version. The handheld
  compares builds, never versions.
- Put one to five pictures in `shots/` (640 x 480 or 1024 x 768). The store
  shows them.
- Ask for the least that does the work. One `folder`, or the folder picker,
  before the whole card (`asks card`): a maintainer decides every version
  of an app that asks for the card, and asks why less is not enough.
- Nobody merges your pull request by hand. The ZyperOS Board does, 48 hours
  after its yes, at the commit it reviewed. A push after the yes starts
  the decision again.
- The build has no network. What your app needs is in its source at that
  commit: no download in a build step, no submodule. A file too large for a
  repository, such as a typeface, can come from its own project's release: a
  line of your `sources.txt` that `tools/lib/fetched.txt` has too. Ask for that
  line in a pull request of its own.
- The same source must make the same pack twice. A date, a random number or
  a path of your computer compiled in makes two packs, and is refused.

## The catalog itself

The tools, the workflows, the SDK's container, these pages. The firmware's
rules hold here too
([CONTRIBUTING.md](https://github.com/tarikbc/ZyperOS/blob/main/CONTRIBUTING.md)):
the root cause and not a workaround, and every change with its check.

- Start from an item on the [ZyperOS Board](https://zyperos.com/board), and
  put its line in the pull request ("Fixes zyperos.com/board/123").
- The tools are POSIX `sh` and `python3` with its standard library, nothing
  to install. Each one runs on a maker's computer as it runs in a workflow,
  and says what it does with `--help`.
- A rule of the list, of a manifest or of an id is the firmware's
  (`src/appcat.h`, `src/zypack.h`). Do not write a second one here: the tools
  say what is wrong early, and the firmware's own reader decides
  (`tools/make-list` reads every list back with it).
- Every action in a workflow is pinned to a commit, with its version in a
  comment. A pull request's jobs get no secret and no token that can write.
  The job that holds the key reads a list and nothing else.
- What a build or a run of an app leaves behind is a stranger's file: a
  plain file and never a link, held to a size, its text cleaned before it
  goes on a line of a report (`open_plain`, `clean` in
  `tools/lib/catalog.py`). A tool writes text it did not make with
  `printf '%s'`, never `echo`.
- A tool and a workflow run Python as `python3 -I`: nothing is imported
  from the folder of the moment. What a job fetches or is handed goes into a
  folder of its own outside the checkout.
- Every file but an app's entry has a code owner, and a pull request that
  changes one needs the owner's review (`.github/CODEOWNERS`).
- Run the selftest, and say in the pull request what it printed:

  ```sh
  ZYPEROS_FIRMWARE=/path/to/ZyperOS tools/selftest
  ```

  It needs a ZyperOS checkout with the SDK, python3, a C compiler, make,
  pkg-config, SDL2 and SDL2_ttf, and OpenSSL 3 with its headers. It makes
  its own key, uses no network and publishes nothing. A change to a tool
  adds its case there: what it now does, and what it now refuses.

## The license of what you contribute

The catalog's own files are under [CC0 1.0](LICENSE). By opening a pull
request you agree that what you add to them is under it too. An entry only
points at your app: the app keeps its own license.
