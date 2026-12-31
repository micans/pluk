#!/usr/bin/env python3
"""Check that the section FILTERS of pluk(1) names every filter operator of pluk.

    filtcheck.py PLUK MANUAL.md

The other operators are listed in tables generated from pluk; the filters are described
by hand in FILTERS. Each operator of the category filter in pluk --list-ops-tsv must
occur as a word in a code span of the section '## FILTERS' (up to the next '## '), or
start one with its parameters (/ep/V/E, ~PATTERN).
"""

import re
import subprocess
import sys


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    pluk, manual = sys.argv[1:]
    out = subprocess.run([pluk, '--list-ops-tsv'], capture_output=True, text=True, check=True,
                         stdin=subprocess.DEVNULL).stdout
    ops = [f[0] for f in (line.split('\t') for line in out.splitlines()) if f[1] == 'filter']
    m = re.search(r'^## FILTERS\b.*?(?=^## |\Z)', open(manual, encoding='utf-8').read(), re.S | re.M)
    if not m:
        sys.exit('%s: no section \'## FILTERS\'' % manual)
    # A word is reduced to its operator: /ep/V/E to /ep/, ~PATTERN to ~.
    words = set()
    for span in re.findall(r'`([^`]+)`', m.group(0)):
        for w in span.split():
            words.add(w)
            words.update(re.findall(r'^(/[a-z]+/|/?~)(?=[A-Z])', w))
    missing = [op for op in ops if op not in words]
    for op in missing:
        print('%s: filter operator [%s] is not in FILTERS' % (manual, op))
    print('--- filters: %d operators, %d missing from FILTERS ---' % (len(ops), len(missing)))
    if missing or not ops:
        sys.exit(1)


if __name__ == '__main__':
    main()
