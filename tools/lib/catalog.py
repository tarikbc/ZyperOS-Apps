# SPDX-License-Identifier: CC0-1.0
"""What the catalog's tools share: an entry (apps/<id>/app.txt), a pack's
manifest, the store's list as its text, stops.txt and left.txt, and the few
file formats the tools read themselves (a PNG, a BMP, an ELF program's
imports). Python's standard library alone.

The rules of an id, of a list's line and of its numbers are the firmware's
(src/zypack.h, src/appcat.h). They are written again here only to say what
is wrong before anything is fetched or built; what decides is the
firmware's own reader, which every list is read back with (tools/make-list).
"""
import hashlib
import os
import re
import stat
import struct
import sys
import zlib


class Refused(Exception):
    """A rule broken, in words for the person who broke it."""


def die(tool, why):
    sys.stderr.write('%s: %s\n' % (tool, why))
    sys.exit(1)


# ---- words and numbers, as the firmware holds them --------------------------

ID = re.compile(r'[a-z][a-z0-9-]{2,31}\Z')
HEX40 = re.compile(r'[0-9a-f]{40}\Z')
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
BUILD_MAX = 999999999
SIZE_MAX = 999999999
SEQ_MAX = 999999999999999
PACK_MOST = 100000000            # docs/apps.md, "The pack": 100 MB
URL_MAX = 255
STOP_CHARS = 120
LINE_MAX = 1023
FILE_MAX = 2 << 20
KEYWORDS = ('zyper-catalog', 'seq', 'app', 'left', 'stop', 'end', 'sign')


def id_ok(word):
    return bool(ID.match(word))


def number(word, most):
    """A whole number from 1 to most, written with no sign and no leading 0."""
    if not re.match(r'[1-9][0-9]{0,15}\Z', word or ''):
        return None
    n = int(word)
    return n if n <= most else None


def text_ok(line):
    """A line the list can carry: no control character, none that turns the
    text around, one space between its words, none at its ends."""
    if not line or line != line.strip(' ') or '  ' in line:
        return False
    for ch in line:
        c = ord(ch)
        if c < 0x20 or 0x7f <= c <= 0x9f or c in (0xfeff, 0x2028, 0x2029):
            return False
        if 0x202a <= c <= 0x202e or 0x2066 <= c <= 0x2069:
            return False
    return len(line.encode('utf-8')) <= LINE_MAX


def https_ok(url, most=URL_MAX):
    """https:// and a host, printable ASCII with no space."""
    if not url.startswith('https://') or len(url) > most:
        return False
    if any(ord(c) <= 0x20 or ord(c) >= 0x7f for c in url):
        return False
    return bool(url[8:].split('/')[0])


def open_plain(path):
    """A file opened for reading as a stranger's: a plain file and nothing
    else. A link is not followed, wherever it points, and a fifo or a device
    is never waited on. Much of what the tools read was left by a build or a
    run of somebody's code (a picture, a log, a manifest), and a link put
    there would read a file of this computer into a report."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, 'O_CLOEXEC', 0))
    except FileNotFoundError:
        raise
    except OSError:
        raise Refused('%s is a link, or cannot be opened: only a plain file is read' % path)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise Refused('%s is no plain file' % path)
    return os.fdopen(fd, 'rb')


def is_plain(path):
    """Whether path is a plain file itself: no link, no folder, no device."""
    try:
        return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError:
        return False


def not_plain(top, names):
    """The first entry under top/<name>, for each name that is there, that is
    neither a plain file nor a folder; None when there is none. Nothing is
    opened and no link is followed to find out."""
    for name in names:
        start = os.path.join(top, name)
        if not os.path.lexists(start):
            continue
        todo = [start]
        while todo:
            path = todo.pop()
            mode = os.lstat(path).st_mode
            if stat.S_ISDIR(mode):
                todo += [os.path.join(path, n) for n in sorted(os.listdir(path))]
            elif not stat.S_ISREG(mode):
                return path
    return None


def clean(text, most=200):
    """Words somebody else wrote (an app's output, a file's name), made safe
    to put on one line of a file or a report: no control character and none
    that turns text around, no backslash, one space between words, `most`
    characters at most."""
    out = []
    for ch in text:
        c = ord(ch)
        if c < 0x20 or 0x7f <= c <= 0x9f or c in (0xfeff, 0x2028, 0x2029) or 0x202a <= c <= 0x202e \
                or 0x2066 <= c <= 0x2069 or ch == '\\':
            ch = ' '
        out.append(ch)
    text = ' '.join(''.join(out).split())
    return text if len(text) <= most else text[:most - 3] + '...'


def last_line(path, most=65536):
    """The last line with anything on it of a log, cleaned; '' for a file
    that is not there or is no plain file. Only its last `most` bytes are
    read."""
    try:
        with open_plain(path) as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - most))
            data = f.read(most)
    except (OSError, Refused):
        return ''
    for line in reversed(data.decode('utf-8', 'replace').split('\n')):
        line = clean(line)
        if line:
            return line
    return ''


def sha256_of(path):
    h = hashlib.sha256()
    with open_plain(path) as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def lines_of(path, most=FILE_MAX):
    """A text file's lines. A file that is not there has none."""
    try:
        with open_plain(path) as f:
            data = f.read(most + 1)
    except FileNotFoundError:
        return []
    if len(data) > most:
        raise Refused('%s is more than %d bytes' % (path, most))
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise Refused('%s is not UTF-8 text' % path)
    return text.replace('\r\n', '\n').split('\n')


# ---- an entry: apps/<id>/app.txt ---------------------------------------------

# Ids that are ZyperOS's own and no app of the store's: Limit Test
# (tools/limit-test/ in the firmware) fills the handheld on purpose and is on a
# test card alone. read_entry refuses them, so every tool that reads an entry
# does, and so does the list.
OURS = ('limit-test',)

ENTRY_KEYS = ('id', 'source', 'tag', 'commit', 'subdir', 'tested', 'board', 'allow')
# PLANNED, not read yet: `keys <file>`, a file of the source with the buttons
# to press while the app is started and its pictures are taken, for an app
# whose first screen waits for one. It needs the SDK's scripted input
# (`zyper run --headless --keys FILE`), which is not in the SDK yet, and the
# Board's reader of an entry, which refuses a key it does not know. Until
# both are there an entry with the line is refused, with these words.
ENTRY_PLANNED = {'keys': 'the keys line is not read yet: scripted input comes with the SDK\'s `zyper run --keys`'}
ENTRY_NEEDED = ('id', 'source', 'tag', 'commit', 'subdir', 'tested')
# What an entry may be allowed that the lint refuses otherwise
ALLOWS = ('process-start',)
# A host that is no public one, by its name
PRIVATE_ENDS = ('.local', '.localhost', '.internal', '.lan', '.home', '.corp', '.test', '.invalid',
                '.example', '.onion')
TAG = re.compile(r'[A-Za-z0-9][A-Za-z0-9._+/-]{0,63}\Z')
SEGMENT = re.compile(r'[A-Za-z0-9_+-][A-Za-z0-9._+-]*\Z')


def source_ok(url):
    """Whether an entry's source reads as a public https repository; the
    reason when it does not."""
    if not https_ok(url, 200):
        return 'it is not an https:// address of 200 bytes at most, in printable ASCII'
    rest = url[8:]
    host, _, path = rest.partition('/')
    if '@' in host or ':' in host:
        return 'its host carries a user name or a port'
    host = host.lower()
    if not re.match(r'[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+\Z', host):
        return 'its host "%s" is no public name' % host
    if re.match(r'[0-9.]+\Z', host) or host == 'localhost' or host.endswith(PRIVATE_ENDS):
        return 'its host "%s" is no public name' % host
    if not path.strip('/'):
        return 'it names a host and no repository'
    if any(c in url for c in '?#') or '..' in path or '//' in path:
        return 'it carries a query, a fragment or a path that goes up'
    # The ZyperOS Board shows a source as a link, and takes these letters in
    # its path and no other
    if not re.match(r'[A-Za-z0-9_.~/-]+\Z', path):
        return 'its path has a character other than letters, digits and . _ ~ / -'
    return None


def same_source(a, b):
    """Two addresses of one repository: the host's case, a last "/" and a
    last ".git" apart."""
    def norm(u):
        u = u.strip()
        host, _, path = u[8:].partition('/') if u.startswith('https://') else (u, '', '')
        path = path.rstrip('/')
        if path.endswith('.git'):
            path = path[:-4]
        return host.lower() + '/' + path
    return norm(a) == norm(b)


def read_entry(path):
    """An entry as a dict: its keys' values, `tested` and `allow` as lists.
    Refused for anything outside its grammar."""
    entry = {'allow': []}
    lines = lines_of(path, 4096)
    if not lines:
        raise Refused('%s: there is no such file' % path)
    if lines[-1] != '':
        raise Refused('%s: its last line does not end' % path)
    for n, line in enumerate(lines[:-1], 1):
        where = '%s line %d' % (path, n)
        if not line or line.startswith('#'):
            raise Refused('%s: an entry has no empty line and no comment' % where)
        key, _, value = line.partition(' ')
        value = value.strip(' ')
        if key in ENTRY_PLANNED:
            raise Refused('%s: %s' % (where, ENTRY_PLANNED[key]))
        if key not in ENTRY_KEYS:
            raise Refused('%s: "%s" is no key of an entry (%s)' % (where, key, ', '.join(ENTRY_KEYS)))
        if not text_ok(value):
            raise Refused('%s: %s has no value, or one that is not plain text' % (where, key))
        if key == 'allow':
            if value not in ALLOWS or value in entry['allow']:
                raise Refused('%s: allow takes one of: %s, once each' % (where, ', '.join(ALLOWS)))
            entry['allow'].append(value)
            continue
        if key in entry:
            raise Refused('%s: %s is there twice' % (where, key))
        entry[key] = value
    for key in ENTRY_NEEDED:
        if key not in entry:
            raise Refused('%s: it has no %s line' % (path, key))
    if not id_ok(entry['id']):
        raise Refused('%s: "%s" is no id: 3 to 32 lower case letters, digits and dashes, the first a letter'
                      % (path, entry['id']))
    if entry['id'] in OURS:
        raise Refused('%s: "%s" is ZyperOS\'s own test app: it is on test cards and never in the store'
                      % (path, entry['id']))
    why = source_ok(entry['source'])
    if why:
        raise Refused('%s: source %s: %s' % (path, entry['source'], why))
    if not TAG.match(entry['tag']) or '..' in entry['tag'] or entry['tag'].endswith(('/', '.', '.lock')):
        raise Refused('%s: "%s" is no tag\'s name' % (path, entry['tag']))
    if not (HEX40.match(entry['commit']) or HEX64.match(entry['commit'])):
        raise Refused('%s: commit is not a full hash: 40 digits of 0-9 and a-f (64 in a SHA-256 repository)' % path)
    sub = entry['subdir']
    if sub != '.' and not all(SEGMENT.match(p) and p not in ('.', '..') for p in sub.split('/')):
        raise Refused('%s: subdir "%s" is "." or a folder inside the repository, with no "..", '
                      'no "/" at its ends' % (path, sub))
    tested = entry['tested'].split(' ')
    if len(tested) > 16 or len(set(tested)) != len(tested) or \
            not all(re.match(r'[a-z0-9-]{1,32}\Z', w) for w in tested):
        raise Refused('%s: tested is 1 to 16 handhelds by their ids, none twice' % path)
    entry['tested'] = tested
    if 'board' in entry and number(entry['board'], BUILD_MAX) is None:
        raise Refused('%s: board is the number of an item on the ZyperOS Board' % path)
    return entry


def entries(root):
    """Every entry of the catalog at root, by id."""
    found = {}
    apps = os.path.join(root, 'apps')
    for name in sorted(os.listdir(apps)) if os.path.isdir(apps) else []:
        path = os.path.join(apps, name, 'app.txt')
        if name.startswith('.') or not os.path.isdir(os.path.join(apps, name)):
            continue
        entry = read_entry(path)
        if entry['id'] != name:
            raise Refused('%s: its id is "%s", and its folder is apps/%s' % (path, entry['id'], name))
        found[name] = entry
    return found


# ---- a pack's manifest --------------------------------------------------------

def read_manifest(path):
    """A zyper.manifest the firmware's reader already passed: its keys'
    values, with `asks` as (what, reason) pairs and `needs` as a list."""
    m = {'asks': [], 'needs': [], 'control': []}
    lines = lines_of(path, 8192)
    if not lines or lines[0] != 'zyper-pack 1':
        raise Refused('%s is no zyper.manifest' % path)
    for line in lines[1:]:
        if not line:
            continue
        key, _, value = line.partition(' ')
        if key == 'asks':
            m['asks'].append(tuple(value.split(' ', 1)) if ' ' in value else (value, ''))
        elif key in ('needs', 'control'):
            m[key].append(value)
        else:
            m[key] = value
    for key in ('id', 'name', 'by', 'kind', 'what', 'line', 'version', 'build', 'api', 'runtime',
                'license', 'source'):
        if key not in m:
            raise Refused('%s has no %s line' % (path, key))
    if number(m['build'], BUILD_MAX) is None or number(m['api'], 999) is None:
        raise Refused('%s: its build or its api is no number' % path)
    return m


# ---- the list, as its text ----------------------------------------------------

class List:
    """A list of the store as text: what the tools need of the published one
    (its seq, each app's record as its own lines, the left and stop lines).
    The firmware's reader is the judge of a list; this reads one that it
    passed, or that is about to be given to it."""

    def __init__(self):
        self.seq = 0
        self.api = 0
        self.apps = {}      # id -> {'build', 'version', 'lines': [...], and each key's first value}
        self.left = []
        self.stops = {}     # id -> (build, reason)
        self.runtimes = []  # the lines outside a record
        self.signed = False


def read_list(path):
    """The list at path. None for a file that is not there or is empty:
    nothing was published yet."""
    lines = lines_of(path)
    if not lines or lines == ['']:
        return None
    if lines[-1] != '':
        raise Refused('%s: its last line does not end: it is cut short' % path)
    lines = lines[:-1]
    got = List()
    if len(lines) < 4 or lines[0] != 'zyper-catalog 1' or not lines[1].startswith('seq ') \
            or not lines[2].startswith('api '):
        raise Refused('%s is no list of the app store (zyper-catalog 1, seq, api)' % path)
    got.seq = number(lines[1][4:], SEQ_MAX)
    got.api = number(lines[2][4:], 999)
    if got.seq is None or got.api is None:
        raise Refused('%s: its seq or its api is no number' % path)
    rec = None
    ended = None
    for n, line in enumerate(lines[3:], 4):
        where = '%s line %d' % (path, n)
        key, _, value = line.partition(' ')
        if ended is not None:
            if key == 'sign' and not got.signed:
                got.signed = True
                continue
            raise Refused('%s: there is text after the end line' % where)
        if rec is not None:
            if key == 'end-app':
                got.apps[rec['id']] = rec
                rec = None
                continue
            if key in KEYWORDS:
                raise Refused('%s: a record with no end-app' % where)
            rec['lines'].append(line)
            rec.setdefault(key, value)
            continue
        if key == 'app':
            words = value.split(' ')
            if len(words) != 3 or not id_ok(words[0]) or number(words[1], BUILD_MAX) is None:
                raise Refused('%s: an app line is an id, a build and a version' % where)
            if words[0] in got.apps:
                raise Refused('%s: %s has two records' % (where, words[0]))
            rec = {'id': words[0], 'build': int(words[1]), 'version': words[2], 'lines': []}
        elif key == 'left':
            got.left.append(value)
        elif key == 'stop':
            words = value.split(' ', 2)
            if len(words) != 3 or number(words[1], BUILD_MAX) is None:
                raise Refused('%s: a stop line is an id, a build and a reason' % where)
            got.stops[words[0]] = (int(words[1]), words[2])
        elif key == 'end':
            ended = number(value, 2048) if value != '0' else 0
            if ended != len(got.apps):
                raise Refused('%s: end counts %s apps, and there are %d' % (where, value, len(got.apps)))
        else:
            got.runtimes.append(line)
    if rec is not None or ended is None:
        raise Refused('%s: it has no end line' % path)
    return got


def read_stops(path):
    """stops.txt: id -> (build, reason). A line is "<id> <build> <reason>"."""
    stops = {}
    for n, line in enumerate(lines_of(path, 1 << 20), 1):
        if not line or line.startswith('#'):
            continue
        where = '%s line %d' % (path, n)
        words = line.split(' ', 2)
        if len(words) != 3 or not id_ok(words[0]) or number(words[1], BUILD_MAX) is None:
            raise Refused('%s: a stop is "<id> <build> <reason>"' % where)
        if not text_ok(line) or len(words[2]) > STOP_CHARS:
            raise Refused('%s: the reason is plain text of %d characters at most, one space between its words'
                          % (where, STOP_CHARS))
        if words[0] in stops:
            raise Refused('%s: %s has two stop lines: one line an app, for its newest stopped build'
                          % (where, words[0]))
        stops[words[0]] = (int(words[1]), words[2])
    if len(stops) > 1024:
        raise Refused('%s: more than 1024 stop lines, and a list holds no more' % path)
    return stops


def read_left(path):
    """left.txt: the ids, one a line."""
    left = []
    for n, line in enumerate(lines_of(path, 1 << 20), 1):
        if not line or line.startswith('#'):
            continue
        if not id_ok(line):
            raise Refused('%s line %d: a line of left.txt is one id and nothing more' % (path, n))
        if line in left:
            raise Refused('%s line %d: %s is there twice' % (path, n, line))
        left.append(line)
    if len(left) > 2048:
        raise Refused('%s: more than 2048 ids, and a list holds no more' % path)
    return left


def read_built(path):
    """built.txt, which each publish leaves beside the lists: what every
    offered app was built from. id -> {'build', 'commit', 'sha256', 'api'}."""
    built = {}
    for n, line in enumerate(lines_of(path, 1 << 20), 1):
        if not line or line.startswith('#'):
            continue
        words = line.split(' ')
        if len(words) != 5 or not id_ok(words[0]) or number(words[1], BUILD_MAX) is None \
                or not (HEX40.match(words[2]) or HEX64.match(words[2])) or not HEX64.match(words[3]) \
                or number(words[4], 999) is None:
            raise Refused('%s line %d: a line is "<id> <build> <commit> <sha256> <api>"' % (path, n))
        built[words[0]] = {'build': int(words[1]), 'commit': words[2], 'sha256': words[3], 'api': int(words[4])}
    return built


OWN_TOOLCHAIN = "the handhelds' own toolchain"


def for_trying(pack):
    """Whether a pack (its pack.txt, as read_facts gives it) was not built
    the catalog's way, and why: from a source on this computer, in an image
    not named by its digest, or with a compiler that is not the handhelds'
    own. Such a pack is for trying. It is never listed. '' for a pack that
    is the catalog's."""
    if pack.get('source') == 'local':
        return 'its source was a folder of this computer'
    if '@sha256:' not in pack.get('image', ''):
        return 'its image is not named by a digest'
    if not pack.get('toolchain', '').startswith(OWN_TOOLCHAIN):
        return 'its compiler is not the handhelds\' own (%s)' % clean(pack.get('toolchain', 'not said'), 80)
    return ''


def read_facts(path):
    """A "key value" file the tools write for each other (pack.txt and its
    like): a dict, each key's first value."""
    facts = {}
    for line in lines_of(path, 1 << 20):
        key, _, value = line.partition(' ')
        if key and not key.startswith('#'):
            facts.setdefault(key, value)
    return facts


# ---- a pull request, by the files it changes -------------------------------------

def kind_of(changes):
    """What a pull request is, from (status, path) pairs of what it changes:
    one app's entry ('app'), one app leaving ('leave'), or the catalog's own
    files ('catalog'); never two of them. The kind, and the app's id or
    None. A status is git's letter: A, M, D."""
    if not changes:
        raise Refused('this pull request changes nothing')
    in_apps = [(st, p) for st, p in changes if p.startswith('apps/')]
    if not in_apps:
        return 'catalog', None
    if len(in_apps) != len(changes):
        other = sorted(clean(p, 80) for st, p in changes if not p.startswith('apps/'))
        raise Refused('this pull request changes an app and the catalog\'s own files (%s): one or the other'
                      % ', '.join(other[:5]))
    ids = sorted(set(p.split('/')[1] for st, p in in_apps))
    if not all(id_ok(i) for i in ids):
        raise Refused('this pull request changes a folder of apps/ whose name is no id')
    if len(ids) != 1:
        raise Refused('this pull request changes %d apps (%s): one app a pull request' % (len(ids), ', '.join(ids)))
    for st, path in in_apps:
        if path != 'apps/%s/app.txt' % ids[0]:
            raise Refused('%s: an app\'s folder holds app.txt and nothing else; the rest is read from its source'
                          % clean(path, 80))
    return ('leave' if in_apps[0][0] == 'D' else 'app'), ids[0]


# ---- who owns a file: .github/CODEOWNERS ---------------------------------------------

def read_owners(path):
    """CODEOWNERS as the tools read it: (pattern, owners) in the file's
    order. Three kinds of pattern and no other, so that what this says of a
    path is what GitHub says of it: "*" (every file), "/folder/" (all under
    a folder at the top) and "/file" (one file at the top). A line with a
    pattern and no owner takes the owner away. Refused for any other
    pattern, and for a file that is not there."""
    lines = lines_of(path, 65536)
    if not lines:
        raise Refused('%s is not there: no file of the catalog has an owner' % path)
    rules = []
    for n, line in enumerate(lines, 1):
        words = line.split('#', 1)[0].split()
        if not words:
            continue
        pattern, owners = words[0], words[1:]
        if not (pattern == '*' or re.match(r'/[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*/?\Z', pattern)) \
                or not all(re.match(r'@[A-Za-z0-9][A-Za-z0-9/_-]*\Z', w) for w in owners):
            raise Refused('%s line %d: a pattern is "*", "/folder/" or "/file", and an owner is @name' % (path, n))
        rules.append((pattern, owners))
    return rules


def owners_of(rules, path):
    """Who owns `path` (as git names it, from the top, no "/" first): the
    owners of the last pattern that takes it in, as GitHub reads the file.
    None owns it: an empty list."""
    owners = []
    for pattern, who in rules:
        if pattern == '*' or (pattern.endswith('/') and path.startswith(pattern[1:])) or path == pattern[1:]:
            owners = who
    return owners


# ---- pictures -------------------------------------------------------------------

# The three shapes of screen an app is shown at, and the handheld that stands
# for each (its facts are in the SDK): tools/shots takes them, tools/report
# counts them
SHAPES = (('4x3', 'pixel2'), ('16x9', 'smartpro'), ('1x1', 'r36splus'))


def png_write(path, width, height, rows):
    """An 8-bit RGB PNG from rows of width*3 bytes, top row first."""
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    raw = b''.join(b'\x00' + bytes(row) for row in rows)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def png_size(path):
    """A PNG's width and height from its header; None for no PNG."""
    with open_plain(path) as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b'\x89PNG\r\n\x1a\n' or head[12:16] != b'IHDR':
        return None
    return struct.unpack('>II', head[16:24])


def bmp_rows(path, most=64 << 20):
    """A BMP as SDL writes it (24 or 32 bits a pixel, not compressed, or 32
    with its masks): width, height and rows of RGB bytes, top row first."""
    with open_plain(path) as f:
        data = f.read(most + 1)
    if len(data) > most or len(data) < 54 or data[:2] != b'BM':
        raise Refused('%s is no BMP picture' % path)
    start, head = struct.unpack_from('<II', data, 10)
    width, height, _planes, bits, comp = struct.unpack_from('<iiHHI', data, 18)
    down = height < 0
    height = abs(height)
    if head < 40 or width <= 0 or height <= 0 or width > 8192 or height > 8192 or bits not in (24, 32) \
            or comp not in (0, 3):
        raise Refused('%s: a BMP of a kind this does not read (%d bits, compression %d)' % (path, bits, comp))
    step = bits // 8
    stride = (width * step + 3) & ~3
    if start + stride * height > len(data):
        raise Refused('%s is cut short' % path)
    shifts = (16, 8, 0)             # where red, green and blue are in a pixel read as a little-endian number
    if comp == 3:
        at = 54 if head == 40 else 14 + 40
        masks = struct.unpack_from('<III', data, at)
        shifts = tuple((m & -m).bit_length() - 1 if m else 0 for m in masks)
    rows = []
    for y in range(height):
        line = data[start + (y if down else height - 1 - y) * stride:][:width * step]
        row = bytearray(width * 3)
        if comp == 0:
            row[0::3] = line[2::step]
            row[1::3] = line[1::step]
            row[2::3] = line[0::step]
        else:
            for x in range(width):
                px = int.from_bytes(line[x * step:x * step + step], 'little')
                row[x * 3] = (px >> shifts[0]) & 0xff
                row[x * 3 + 1] = (px >> shifts[1]) & 0xff
                row[x * 3 + 2] = (px >> shifts[2]) & 0xff
        rows.append(row)
    return width, height, rows


def colors_in(rows, most=2):
    """How many colors the rows hold, counted up to `most`."""
    seen = set()
    for row in rows:
        for x in range(0, len(row), 3):
            seen.add(bytes(row[x:x + 3]))
            if len(seen) >= most:
                return len(seen)
    return len(seen)


# ---- an ELF program's imports ---------------------------------------------------

def elf_imports(path):
    """What a 64-bit little-endian ELF asks its loader for: the names it
    leaves undefined, and the libraries it names. None for a file that is no
    such ELF. Read from its section table, as nm -D reads it."""
    with open_plain(path) as f:
        data = f.read(256 << 20)
    if len(data) < 64 or data[:4] != b'\x7fELF' or data[4] != 2 or data[5] != 1:
        return None
    shoff, = struct.unpack_from('<Q', data, 0x28)
    shentsize, shnum = struct.unpack_from('<HH', data, 0x3a)
    sections = []
    for i in range(shnum):
        at = shoff + i * shentsize
        if at + 64 > len(data):
            return None
        _name, kind, _flags, _addr, off, size, link, _info, _align, entsize = struct.unpack_from('<IIQQQQIIQQ', data, at)
        sections.append((kind, off, size, link, entsize))

    def name_at(table, at):
        _kind, off, size, _link, _ent = table
        end = data.find(b'\0', off + at, off + size)
        return data[off + at:end].decode('utf-8', 'replace') if end >= 0 else ''

    names, needed = set(), set()
    for kind, off, size, link, entsize in sections:
        if link >= len(sections) or off + size > len(data):
            continue
        if kind == 11 and entsize >= 24:          # SHT_DYNSYM
            for at in range(off, off + size - 23, entsize):
                name, _info, _other, shndx = struct.unpack_from('<IBBH', data, at)
                if shndx == 0 and name:
                    names.add(name_at(sections[link], name).split('@')[0])
        elif kind == 6 and entsize >= 16:         # SHT_DYNAMIC
            for at in range(off, off + size - 15, entsize):
                tag, value = struct.unpack_from('<qQ', data, at)
                if tag == 1:                      # DT_NEEDED
                    needed.add(name_at(sections[link], value))
    return names, needed


# ---- the command: a field for a shell script ---------------------------------------

def main(argv):
    try:
        if len(argv) == 4 and argv[1] == 'field':
            value = read_entry(argv[2]).get(argv[3], '')
            print(' '.join(value) if isinstance(value, list) else value)
        elif len(argv) == 4 and argv[1] == 'manifest':
            if not is_plain(argv[2]):
                raise Refused('%s is no plain file' % argv[2])
            value = read_manifest(argv[2]).get(argv[3], '')
            print(value if isinstance(value, str) else ' '.join(v if isinstance(v, str) else v[0] for v in value))
        elif len(argv) == 4 and argv[1] == 'fact':
            print(read_facts(argv[2]).get(argv[3], ''))
        elif len(argv) == 3 and argv[1] == 'seq':
            got = read_list(argv[2])
            print(got.seq if got else 0)
        elif len(argv) == 4 and argv[1] == 'bmp-png':
            width, height, rows = bmp_rows(argv[2])
            png_write(argv[3], width, height, rows)
            print('%d %d %s' % (width, height, 'flat' if colors_in(rows) < 2 else 'drawn'))
        elif len(argv) == 2 and argv[1] == 'shapes':
            print(' '.join('%s:%s' % pair for pair in SHAPES))
        elif len(argv) == 3 and argv[1] == 'last-line':
            print(last_line(argv[2]))
        elif len(argv) == 3 and argv[1] == 'clean':
            print(clean(argv[2]))
        elif len(argv) >= 4 and argv[1] == 'plain':
            bad = not_plain(argv[2], argv[3:])
            if bad:
                raise Refused('%s is a link, a device or a pipe: only files and folders are read'
                              % clean(os.path.relpath(bad, argv[2]), 120))
        else:
            sys.stderr.write('catalog.py: field ENTRY KEY | manifest FILE KEY | fact FILE KEY | seq LIST | '
                             'bmp-png IN.bmp OUT.png | shapes | last-line FILE | clean TEXT | '
                             'plain TOP NAME...\n')
            return 2
    except Refused as why:
        sys.stderr.write('%s\n' % why)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
