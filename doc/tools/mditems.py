#!/usr/bin/env python3
"""Put the text of a list item on the line of its bullet (Markdown made by zoem).

    mditems.py < IN.md > OUT.md

In the sources an item often reads '\\item \\car{text}'. \\car starts a paragraph, which
in Markdown is a blank line, so the bullet ends up on a line of its own:

    -

      text

The zoem macros cannot tell that nothing was printed since the bullet, so it is mended
here: a line with a bullet ('-') only, the blank line after it and the indent of the text
become '- text'. Fenced blocks are copied as they are. The text must be indented two
spaces beyond the bullet; anything else is left alone.
"""

import re
import sys

FENCE = re.compile(r'^ *(`{3,})')
BULLET = re.compile(r'^( *)- *$')


def join(lines):
    out, fence, i = [], None, 0
    while i < len(lines):
        line = lines[i]
        m = FENCE.match(line)
        if fence:
            if m and len(m.group(1)) >= len(fence) and not line.strip().strip('`'):
                fence = None
        elif m:
            fence = m.group(1)
        else:
            b = BULLET.match(line)
            if b and i + 2 < len(lines) and not lines[i + 1].strip():
                indent, text = b.group(1) + '  ', lines[i + 2]
                if text.startswith(indent) and text[len(indent):len(indent) + 1].strip() \
                        and not FENCE.match(text):
                    out.append(b.group(1) + '- ' + text[len(indent):])
                    i += 3
                    continue
        out.append(line)
        i += 1
    return out


def main():
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stdout.write('\n'.join(join(sys.stdin.read().split('\n'))))


if __name__ == '__main__':
    main()
