# ZyperOS apps

The catalog of apps and games made for [ZyperOS](https://github.com/tarikbc/ZyperOS):
what the store on a handheld lists, and where a maker sends an app.

**The catalog is open, with its first two apps:** Files, a file manager, and
Books, a reader. The store comes with ZyperOS 1.1.3, on the Apps shelf.

**Apps from other makers are not taken yet.** The review on the ZyperOS
Board, which decides about each one, is not switched on, so a pull request
sent now waits. You can start today all the same: make your app with
[the SDK](https://github.com/tarikbc/ZyperOS/tree/main/sdk/docs) and run it
on your computer. The test versions of ZyperOS 1.1.3 start an app of your own
only on an R36S and the handhelds that use its image, in Developer Mode
([the list](https://github.com/tarikbc/ZyperOS/blob/main/sdk/docs/what-an-app-is.md#an-app-never-asks-which-handheld-it-is-on)).
This page says so when the door opens.

What an app may do, and how the store and a handheld treat it, is in the
firmware's
[docs/apps.md](https://github.com/tarikbc/ZyperOS/blob/main/docs/apps.md).

## What it is, if you make an app

You make an app with the ZyperOS SDK and keep its source in a public git
repository of your own, under an open license. You never upload a program
here. You send one small text file that says where the source is and which
commit to take. The catalog fetches that commit, builds it, checks it, and
puts it in the store's list.

So what a player installs is built from the source everybody can read, by a
machine that is not yours and not mine. Anyone can build the same commit and
get the same file, byte for byte.

There is one catalog, and no money in it. Every app runs in a box on the
handheld: it has its own folder, and what it asks for the player sees
before the install, with your reason beside it.

| In `zyper.manifest` | What the app gets | |
|---|---|---|
| `asks rumble` | The motor. | |
| `asks lights` | The LEDs. | |
| `asks internet` | The network. | A maintainer decides an app's first use of it. |
| `folder Books` | One folder at the top of the card, the player's own. | |
| the folder picker | The folders the player picks, one at a time. No line in the manifest. | |
| `asks card` | The whole card: the player's folders on it, to read and to write. The system's own folders stay hidden or read only. | **A maintainer decides every version**, new or not. |

`asks card` is the most an app can ask for, and it is for an app that
cannot do its work with less: a file manager. An app with books, pictures
or saves of its own names one `folder`, or asks for the folder picker. If
yours asks for the whole card, say in the pull request why one folder or
the picker is not enough.

A player learns a button once. In every ZyperOS screen and in every app, A
does the thing under the cursor, B goes back, and X is **Details**: a short
menu for that item, with Delete and Favorite inside it where the app has
them. An app that gives X, A or B another job is sent back. The SDK's design
rules have the whole map (`sdk/docs` in the firmware).

## How to submit

1. Make the app with the SDK
   ([sdk/docs](https://github.com/tarikbc/ZyperOS/tree/main/sdk/docs)). Run it
   on your computer as each shape of handheld (`zyper run --as pixel2`,
   `--as smartpro`, `--as r36splus`), then on a real handheld in Developer
   Mode (`zyper push`).
2. Make `zyper check --strict` pass. It is most of what the catalog checks.
3. Publish the source, and tag the version.
4. Open a pull request here that adds one file, `apps/<id>/app.txt`:

   ```
   id        block-drop
   source    https://git.example.org/kaori/block-drop
   tag       v3.2.0
   commit    3f1c9e0d2b7a4c58e6f1a9d0b2c3e4f5a6b7c8d9
   subdir    .
   tested    pixel2
   ```

   | Line | |
   |---|---|
   | `id` | The id in your `zyper.manifest`, and the folder's name. |
   | `source` | Your repository: an `https://` address anyone can clone. |
   | `tag` | The version's tag. |
   | `commit` | The commit the tag points at, its full hash. The tag can move; the hash cannot. |
   | `subdir` | The folder of the repository that holds `zyper.manifest`. `.` for its top. |
   | `tested` | The handhelds you ran it on, by their ids, with a space between them. |

   Everything else (the name, the version, the build number, what it asks
   for, the license) is read from your `zyper.manifest` at that commit.
   Two more lines exist, and neither is yours to add alone: `board`, the
   number of your app's item on the ZyperOS Board, which the Board writes;
   and `allow process-start`, for an app that has to start another program,
   which a maintainer decides.
   The pull request's form asks three things: which handheld you tested on,
   what each permission is for, and how much of the app a language model
   wrote.
5. Read the report the checks leave on the pull request. Fix what it finds
   in your repository, tag again, and push the new tag and commit to the
   same pull request.

An update is the same file with a new `tag` and `commit`, and a higher
`build` in your manifest. One app a pull request.

To take your app out, open a pull request that deletes `apps/<id>/`. It is
no longer offered, and copies on handhelds keep working.

## What is checked

On every push to a pull request. A pull request's jobs have no secret and no
token that can write; your code is built and run in a container with no
network.

| Check | | Tool |
|---|---|---|
| Entry | The file's lines. The id free, or your repository's already. The source an `https://` address of a public host. The commit a full hash. Nothing else in the pull request but that one file. | `tools/entry-check` |
| Source | The tag points at the commit, and the commit can be fetched. | `tools/build-app` |
| Files from elsewhere | A file in the source's `sources.txt` is fetched only when `tools/lib/fetched.txt` names it, held to its size and SHA-256, with its license in the app's folder. | `tools/fetch-sources` |
| Build | From that commit, in the SDK's container, with no network, twice: both packs must be the same bytes. | `tools/build-app` |
| Manifest, icon, pictures, program | `zyper check --strict`, on the source and on the pack. A build number higher than the one in the store. | `tools/build-app` |
| Lint | No path outside the SDK's folders (in a library the source carries in `parts/`, a note: its makers name every system's). No network call without `asks internet`. No other program started (a maker's own tests in `check/` may: they are in no pack). An open license with its text. A pack of 100 MB at most. | `tools/lint-app` |
| Start | In a ZyperOS release's QEMU image, in the box: a first picture within 20 s, pause and resume answered, quit within 2 s, memory under the manifest's `memory` line (256 MB with none). | `tools/start-test` |
| Pictures of it | At 4:3, 16:9 and 1:1, from the build for a computer. That build has ten minutes, and each picture 20 s once the program is there. | `tools/shots` |

The report is one comment on the pull request (`tools/report`): the size,
the API level, what the app asks for with what is new marked, the pictures,
the lint's findings, and a link to your source's changes since the version
in the store.

You can run every tool on your own computer. Each says what it does with
`--help`, and `tools/build-app` says how to name a compiler of your own.

Not there yet: **the start.** No released QEMU image has the parts that
start an app, and the firmware's `tools/qemu-run.sh` has only started a VM
on a Mac. Until both are there the start is off (the repository variable
`CATALOG_START_TEST`), and the report says "skipped" and why, never
"passed".

## How a decision is made

A machine decides when it is sure, in the open, and a maintainer can undo
it. Every decision is a row on the [ZyperOS Board](https://zyperos.com/board),
with who made it and why.

| Step | Who decides |
|---|---|
| A new app, a new version | The checks above, then ZyperBot, which reads the report's facts and a summary of your source's changes. It is in the store 48 hours after its yes. |
| ZyperBot is not sure | A maintainer. |
| A first use of `internet` by an app, an app that starts another program | A maintainer, always. |
| Any version of an app that asks for the whole card (`asks card`) | A maintainer, always: the report says so on every one. |
| The merge | Nobody: the Board merges the pull request it approved, by squash, at the commit that was reviewed. |
| Signing and publishing | Nobody: they follow the merge. |
| A report of an app, by anyone | It stops the 48 hours at once. A maintainer stops the app, refuses the version, approves it, or sets the report aside. |

Here that is one required status on the pull request, `board/decision`,
which only the Board's own GitHub App can set: pending while it waits, and
during the 48 hours; green when the app may go out. The status `checks` must
be green too. It is not the pull request's own run that sets it: that run
uses the pull request's copy of the workflow, which a pull request can
change. `checks` is set from `main` after the run, and only for a pull
request that changes one `app.txt` and nothing else
([rulesets/README.md](rulesets/README.md) says what holds the rest). A pull
request merges only with both, and a new push to it has no status yet, so
it is decided again. Nothing in this repository approves an app.

Nobody merges an app's pull request by hand, and no workflow here does: the
Board merges it itself after its yes, by squash, naming the commit it
reviewed, so a pull request that moved since is not merged. Please do not
ask for a merge, and do not push after the yes unless you mean to be
decided again.

The merge publishes it (`.github/workflows/publish.yml`): the app is built
again and must be the same bytes the report showed, the list is made, a job
that sees only the list signs it, and the release that handhelds read gets
the new list and the pack. The Board then writes the entry's `board` line.

Your app gets an item on the Board, in your name, when its first version is
published. Bugs and ideas for it go there.

## How to report an app

If an app in the store does harm, lies about what it does, or is broken:

- Post on its item on the [ZyperOS Board](https://zyperos.com/board), or with
  Report a Bug on the handheld, which can name the app.
- For something that should not be public yet, write to the address in the
  firmware's
  [SECURITY.md](https://github.com/tarikbc/ZyperOS/blob/main/SECURITY.md).

An unsafe app is stopped at once, with no 48 hours: a line in `stops.txt`,
signed and published within minutes (`.github/workflows/stop.yml`). A
handheld that reads the new list does not start that build or an older one,
says why, and offers the safe version or Remove. A handheld that is never on
a network does not hear of it.

An app that is broken, with no answer from its maker on its Board item in 14
days, leaves the store. Copies on handhelds keep working.

## What is in this repository

```
apps/<id>/app.txt     one entry an app
stops.txt             builds that must not start; the Board writes it
left.txt              apps that left; the Board writes it
sdk-image.txt         the container apps are built in, and the ZyperOS it is from
sdk/Dockerfile        that container; sdk/build-image builds it from sdk-image.txt
tools/                the checks, the list and its signing; tools/selftest runs them all
rulesets/main.json    main's rules, as GitHub imports them
.github/CODEOWNERS    every file has an owner who must review a change to it, but apps/
.github/workflows/    pr.yml, checks.yml, publish.yml, stop.yml, sdk-image.yml
```

No pack is kept here. The packs, the icons and the pictures are files of
the catalog's releases, and the list names each by its size and SHA-256.

### The list

`apps-<level>.txt`, one for each API level, at
`https://github.com/tarikbc/ZyperOS-Apps/releases/latest/download/`, where a
handheld's store looks. Its grammar is the firmware's
([src/appcat.h](https://github.com/tarikbc/ZyperOS/blob/main/src/appcat.h)),
and `tools/make-list` reads every list back with the firmware's own reader
before it is signed. Its `seq` only grows: a handheld refuses a list older
than the one it keeps, so an old list cannot hide a stop.

An app whose new version needs a later API level stays in the lists of the
levels below with the version they have, until its entry is removed: a
handheld on an older ZyperOS goes on with that one, and it can still be
installed there.

A new API level needs no app to change. Its first list starts from the
signed list of the level below, with the same packs, in the first publish
that has a firmware of that level in `sdk-image.txt`.

`built.txt` beside it is the catalog's own note of what each offered app was
built from. No handheld reads it.

### The key

Ed25519, the store's own and never System Update's. Its public half is in
every ZyperOS image. Its private half is the secret `CATALOG_SIGNING_KEY` of
this repository's protected environment `catalog`, and it is read by one
job, `sign`, which gets a list's text and nothing else: no pack, no source,
no picture, and no token that can write. `tools/sign-list` refuses to run in
a pull request's job.

## What the Board reads and writes here

The Board's side is in the firmware's repository (`portal/README.md`,
"Apps"). What it takes from this one, and what this one must keep so:

| | |
|---|---|
| The status `checks` | A commit status on the pull request's last commit, set by `tools/verdict` from `main`. The Board counts it only from GitHub Actions' own account, known by its login, its kind and its number, and never as a check run. Its link is the run whose report is read: `https://github.com/<this repository>/actions/runs/<number>`, the run of `pr.yml`. |
| The report | The file `report.json` in that run's artifact `report-<id>`. Its keys are in `tools/report --help`; the Board refuses a check, a flag or a `passed` it does not know, so those change there first. |
| The pull request's files | One `apps/<id>/app.txt`, added, changed or removed, and nothing else, by GitHub's own list, whole. |
| What it writes | The status `board/decision`; the merge, by squash; `stops.txt`, `left.txt` and an entry's `board` line, on `main`. |
| What it is told | A webhook of this repository, with the events Pull requests, Statuses and Workflow runs. |
| The publish | The last run of `publish.yml` on `main`: an app's item says In the store only when it ended well. |

## For a maintainer

Once, when this repository goes up:

1. Import `rulesets/main.json` (Settings, Rules, Rulesets, Import). It
   names the Board's GitHub App by its id, for the status `board/decision`
   and on the bypass list, so that the app can write `stops.txt`,
   `left.txt` and an entry's `board` line. After the import, look at the
   ruleset's bypass list: the app must be on it by its name.
   [rulesets/README.md](rulesets/README.md) has the why.
2. Install the Board's GitHub App on this repository alone, with the
   repository permissions its own page names (`portal/README.md` in the
   firmware: Commit statuses, Contents and Pull requests to read and write,
   Actions and Metadata to read), and add the webhook: the Board's address
   for it, JSON, a secret of its own, and the events Pull requests,
   Statuses and Workflow runs.
3. Make the environment `catalog`: deployments from `main` only, the secret
   `CATALOG_SIGNING_KEY` (the text of the key `tools/catalog-key.sh new`
   made, in the firmware). No reviewer: signing follows the approval.
4. Fill in `sdk-image.txt`: the commit of ZyperOS, the Debian base, and the
   toolchain file of a ZyperOS release with its SHA-256. That file's name
   ends with the CPU it runs on, and apps are built on that CPU. For a
   `linux-aarch64` file, set the repository variable `CATALOG_BUILD_RUNNER`
   to `ubuntu-24.04-arm`, GitHub's own arm64 runner (never a runner of
   your own: a pull request's code is built on it); for a
   `linux-x86_64` file, leave it unset. Then run the workflow "SDK image",
   and put the digest it prints in `sdk-image.txt` by pull request.
5. For the catalog's very first list only, set the repository variable
   `CATALOG_FIRST_LIST` to `yes`, and remove it after the first release.
   Without it, a list with nothing published before it is refused: a `seq`
   that started again by mistake is a list every handheld would refuse.
6. `CATALOG_START_TEST` stays unset until a release's QEMU image starts
   apps (What is checked, above).

Do not merge an app's pull request yourself, and do not approve it on
GitHub: decide it on the Board, which merges it.

`tools/ready` says what of this is still missing. The jobs that build for
the store, sign and publish run it first and stop on a placeholder: in
`sdk-image.txt`, in the ruleset, or in the rules GitHub holds `main` to.

### The pin: whose code publishes and signs

The jobs of `publish.yml` and `stop.yml`, the one that holds the signing key
among them, do not run `main`'s tools. Each checks out ONE commit, named by
its whole sum in the line `CODE:` of both workflows, and runs that commit's
`tools/`, with its `sdk/`, `sdk-image.txt` (which names the firmware's
commit and the build's container), `rulesets/` and `CODEOWNERS`. From `main`
a job takes data alone, with `tools/take-data`: the entries `apps/<id>/`,
`stops.txt` and `left.txt`, as plain files within a size, and it runs none
of it.

Why: the Board's GitHub App may write to `main` past the ruleset, because it
merges an approved app and writes stops. Without the pin, whoever held the
App's key could change `tools/sign-list` on `main`, and the next run would
run it beside the signing key.

| | What it can do with the pin |
|---|---|
| The Board's App, as it is meant | Merge an approved app; write `stops.txt`, `left.txt` and an entry's `board` line. All of it is data. |
| A stolen key of the Board's App | Write data: put an entry on `main` unapproved, or stop an app. The pinned tools still build an entry from its named source, lint it and report it, and `tools/reviewed` still refuses a pack whose commit no maintainer approved. It cannot change a tool, the container, the firmware's commit or a workflow, so it cannot reach the signing key. Take the App's key away on GitHub, and remove what it wrote. |
| A change to a workflow, the pin among them | Only an account with the right to change workflows: the App has none. |

To change the catalog's code: merge the change to `main` as any other, read
it there, then `tools/pin COMMIT` and commit the two workflow files by
themselves. Until then the jobs go on with the pinned code and say, as a
warning on the run, which code files `main` has otherwise. `tools/pin` alone
says where the pin is; `tools/ready` refuses the placeholder.

`tools/selftest` runs the whole path on one computer, with a key it makes
for the run and no network: see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

The catalog's own files are under [CC0 1.0](LICENSE): do what you like with
them. Each app is under its own license, which its entry's source says.

The image the apps are built in (`sdk/Dockerfile`) carries software of
others, each under its own license, the GPL among them: Debian's packages
(`/usr/share/doc`) and the handhelds' C toolchain, whose license texts are
in its folder in the image (`/opt/zyper-toolchain/licenses`) and whose
sources are in the ZyperOS release the toolchain file comes from. FFmpeg is
one of Debian's, for the pictures of an app with video: as Debian builds it,
it is under the GPL (`/usr/share/doc/libavcodec59/copyright`). No pack has any
of these but what the toolchain's compiler puts in every program.
