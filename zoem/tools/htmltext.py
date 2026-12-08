#!/usr/bin/env python3
"""The visible text of an HTML page, one word per line (zoem/plan/docstep2.txt item 6).

    htmltext.py PAGE.html > PAGE.words

For comparing the HTML that the old and the new macros make of one document
(tools/oldnew.sh, HTML-only documents such as simpledocument's): markup, styles and
scripts are left out, the words of the text kept in order, so that a diff shows text
that was lost, added or moved, and nothing else.
"""

import sys
from html.parser import HTMLParser


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.words = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('style', 'script', 'head', 'title'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('style', 'script', 'head', 'title') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.words.extend(data.split())


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    t = Text()
    t.feed(open(sys.argv[1], encoding='utf-8', errors='replace').read())
    sys.stdout.write(''.join(w + '\n' for w in t.words))


if __name__ == '__main__':
    main()
