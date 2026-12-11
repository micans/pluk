#!/usr/bin/env python3
"""Update the console examples of a zoem document from pluk's actual output
(zoem/plan/docstep1.txt item 7, decision 3).

    azmupdate.py PLUK [--in DIR] DOCUMENT.md SOURCE.azm ..

DOCUMENT.md is the Markdown made from the SOURCE files (make, in doc/): one document,
or the parts of the manual in the order pluk-manual.azm inputs them (docstep3 item 6;
the order of the arguments, before: one .azm, given before the .md). It is copied
beside itself (so that its links resolve as in make check) and doccheck.py --update
runs on the copy, in a copy of DIR if given (--in, as doccheck's: the data files,
doc/data; docstep4 item 1b): the expected output of failing examples is
rewritten there, and docalign.py aligns it. The k-th ```console block of the Markdown
is the k-th \\console block of the sources taken in sequence; each block whose content
changed is written back into its source, its text escaped for zoem (\\ { } as \\\\ \\{
\\}). Blocks that did not change are left exactly as written.

Before writing, each changed block is checked against the .azm: the .azm text,
unescaped, must equal the block of DOCUMENT.md as it was. Otherwise the .md is stale
(the .azm was edited after it was made) or the block uses zoem escapes other than
these three; nothing is written then.

Exit status: 1 if doccheck still reports failures (for instance a 'pluk:' line, which
--update does not rewrite) or the .azm cannot be updated, else 0.
"""

import os
import re
import shutil
import subprocess
import sys

FENCE = re.compile(r'^( {0,3})(`{3,})\s*(\S*)')
CONSOLE_OPEN = re.compile(r'^\s*\\console\{\s*$')
CONSOLE_CLOSE = re.compile(r'^\}\s*$')


def md_blocks(path):
    """The bodies (lists of lines, fence indentation removed) of the ```console blocks."""
    lines = open(path, encoding='utf-8').read().split('\n')
    blocks, i = [], 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            i += 1
            continue
        indent, fence, lang = len(m.group(1)), m.group(2), m.group(3)
        body = []
        i += 1
        while i < len(lines) and not re.match(r'^ {0,3}' + fence + r'`*\s*$', lines[i]):
            text = lines[i]
            k = 0
            while k < indent and k < len(text) and text[k] == ' ':
                k += 1
            body.append(text[k:])
            i += 1
        i += 1
        if lang == 'console':
            blocks.append(body)
    return blocks


def azm_blocks(lines):
    """(first, end) per \\console block: lines[first:end] are its content lines."""
    found, start = [], None
    for n, line in enumerate(lines):
        if start is None:
            if CONSOLE_OPEN.match(line):
                start = n + 1
        elif CONSOLE_CLOSE.match(line):
            found.append((start, n))
            start = None
    return found


def unescape(line):
    return re.sub(r'\\([\\{}])', r'\1', line)


def escape(line):
    return re.sub(r'([\\{}])', r'\\\1', line)


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    args = sys.argv[1:]
    pluk, place = args.pop(0), []
    if args and args[0] == '--in':
        place, args = args[:2], args[2:]
    if len(args) < 2:
        sys.exit(__doc__)
    md, sources = args[0], args[1:]
    # pluk's own doccheck.py (and the docalign.py beside it), pluk/test of this repository.
    tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pluk', 'test')
    copy = os.path.join(os.path.dirname(os.path.abspath(md)), '.update-' + os.path.basename(md))
    shutil.copyfile(md, copy)
    try:
        r = subprocess.run([sys.executable, os.path.join(tools, 'doccheck.py'), '--update', pluk] + place + [copy])
        old, new = md_blocks(md), md_blocks(copy)
    finally:
        os.remove(copy)

    texts = {azm: open(azm, encoding='utf-8').read().split('\n') for azm in sources}
    spans = [(azm, first, end) for azm in sources for first, end in azm_blocks(texts[azm])]
    if not (len(spans) == len(old) == len(new)):
        sys.exit('azmupdate.py: %s have %d \\console blocks, %s %d (%d after the update); '
                 'remake the .md' % (' '.join(sources), len(spans), md, len(old), len(new)))

    changed = [k for k in range(len(old)) if old[k] != new[k]]
    for k in changed:
        azm, first, end = spans[k]
        if [unescape(line) for line in texts[azm][first:end]] != old[k]:
            sys.exit('azmupdate.py: %s:%d: console block %d differs from %s; remake the .md '
                     '(nothing written)' % (azm, first, k + 1, md))
    for k in reversed(changed):
        azm, first, end = spans[k]
        texts[azm][first:end] = [escape(line) for line in new[k]]
    for azm in sorted({spans[k][0] for k in changed}):
        open(azm, 'w', encoding='utf-8').write('\n'.join(texts[azm]))
    for k in changed:
        print('%s:%d: console block %d updated' % (spans[k][0], spans[k][1], k + 1))
    return 1 if r.returncode else 0


if __name__ == '__main__':
    sys.exit(main())
