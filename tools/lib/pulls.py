# SPDX-License-Identifier: CC0-1.0
"""What GitHub says of a pull request, asked through the GitHub CLI (gh),
for the two tools that decide from it: tools/verdict, which sets the status
`checks`, and tools/reviewed, which the publish job asks before it lists a
pack. Both read which files a pull request changes, and both are only as
good as that list. So the list is held to three things, here and nowhere
else:

- It is whole. GitHub gives a pull request's files a page at a time and no
  more than 3000 of them. The pull request itself says how many files it
  changes (changed_files): a list with another count is refused, and so is
  a pull request of 3000 files or more, whose list cannot be known to be
  whole.
- It is the list of one commit. A pull request moves: a push between two
  questions makes the answers be about two different things. The pull
  request is read before its files are listed and again after, and both
  times it must end at the commit that is being decided, into the
  repository's default branch, with the same count of files. `still` asks
  once more, for the moment just before something is written.
- Nothing in it is read past. A file listed in a way this does not know is
  refused, not left out.

CATALOG_GH names another program than gh (tools/selftest's stand-in).
"""
import os
import subprocess

import catalog
from catalog import Refused

MOST_FILES = 3000
# The three ways the ZyperOS Board takes a file as listed, and no other
LETTER = {'added': 'A', 'modified': 'M', 'removed': 'D'}
FACTS = ('state', 'merged', 'head', 'base', 'default', 'files', 'merge')


class Moved(Refused):
    """The pull request is no longer at the commit that was asked about:
    whatever was being decided is decided again by its newer run."""


def gh(*args, **kw):
    """gh with these words: its status and what it printed. A failure is
    refused unless may_fail is given."""
    done = subprocess.run((os.environ.get('CATALOG_GH', 'gh'),) + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode and not kw.get('may_fail'):
        raise Refused('gh %s: %s' % (' '.join(args[:2]), catalog.clean(done.stderr.decode('utf-8', 'replace'))))
    return done.returncode, done.stdout.decode('utf-8', 'replace')


def pull(repo, number):
    """The pull request as it is now: its state, whether it merged, the
    commit it ends at, the branch it goes into, the repository's default
    branch, how many files it changes, and its merge commit."""
    _, out = gh('api', 'repos/%s/pulls/%d' % (repo, number), '--jq',
                '[.state, (.merged | tostring), .head.sha, .base.ref, .base.repo.default_branch, '
                '(.changed_files | tostring), (.merge_commit_sha // "")] | @tsv')
    words = out.strip('\n').split('\t')
    if len(words) != len(FACTS) or not words[5].isdigit() or not catalog.HEX40.match(words[2]):
        raise Refused('GitHub described pull request #%d in a way this cannot read' % number)
    facts = dict(zip(FACTS, words))
    facts['files'] = int(facts['files'])
    return facts


def held(facts, number, head, merged):
    """One reading of the pull request, held to the commit and the branch."""
    if facts['head'] != head:
        raise Moved('pull request #%d now ends at %s, not at %s' % (number, facts['head'][:12], head[:12]))
    if merged:
        if facts['merged'] != 'true':
            raise Refused('pull request #%d did not merge' % number)
    elif facts['state'] != 'open':
        raise Moved('pull request #%d is no longer open' % number)
    if not facts['default'] or facts['base'] != facts['default']:
        raise Refused('pull request #%d goes into %s, which is not the default branch'
                      % (number, catalog.clean(facts['base'], 60)))


def listed(repo, number, count):
    """The files GitHub lists for the pull request, as (letter, path) pairs
    with git's letters A, M and D; a rename is the old name gone and the new
    one there. Refused unless the list has `count` files and is under
    GitHub's most."""
    if count >= MOST_FILES:
        raise Refused('pull request #%d changes %d files, and GitHub lists %d at most: its list cannot be '
                      'known to be whole' % (number, count, MOST_FILES))
    _, out = gh('api', 'repos/%s/pulls/%d/files' % (repo, number), '--paginate', '--jq',
                '.[] | [.status, .filename, (.previous_filename // "")] | @tsv')
    changes, entries = [], 0
    for line in out.split('\n'):
        if not line:
            continue
        words = line.split('\t')
        if len(words) != 3 or not words[1]:
            raise Refused('GitHub listed a changed file this cannot read')
        entries += 1
        status, name, before = words
        if status == 'renamed' and before:
            changes += [('D', before), ('A', name)]
        elif status in LETTER:
            changes.append((LETTER[status], name))
        else:
            raise Refused('GitHub listed a file as "%s", which this does not know' % catalog.clean(status, 20))
    if entries != count:
        raise Refused('pull request #%d changes %d files, and GitHub listed %d: the list is not whole'
                      % (number, count, entries))
    return changes


def changes_at(repo, number, head, merged=False):
    """What pull request `number` changes, as it is at the commit `head`:
    the (letter, path) pairs and the pull request's facts. The pull request
    is read before the listing and after it, and the two readings agree."""
    before = pull(repo, number)
    held(before, number, head, merged)
    changes = listed(repo, number, before['files'])
    after = pull(repo, number)
    held(after, number, head, merged)
    if after != before:
        raise Moved('pull request #%d changed while its files were listed' % number)
    return changes, before


def still(repo, number, head, facts, merged=False):
    """Asked again, just before something is written for the commit: the
    pull request is what it was when its files were listed."""
    now = pull(repo, number)
    held(now, number, head, merged)
    if now != facts:
        raise Moved('pull request #%d changed since its files were listed' % number)
