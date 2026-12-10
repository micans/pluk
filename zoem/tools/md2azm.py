#!/usr/bin/env python3
"""Convert doc/PLUK-MANUAL.md into the zoem parts (plan/docstep3.txt item 5).

    md2azm.py MANUAL.md README.md PARTDIR

A one-off, kept as a record of the conversion; the parts are edited by hand afterwards
and are the source from then on. Writes PARTDIR/pluk.azm, pluk-pick.azm,
pluk-options.azm and pluk-ops.azm, and in PARTDIR/pluk-sam.azm replaces everything
before \\sec{na} (the NA text of docstep 1 stays). Design in plan/docstep3-notes.txt
(item 5): the man page a section goes to, heading levels, ids, blocks, inline markup
and the references 'section N' by name. What it cannot convert is reported on stderr.
"""

import re
import sys

PAGES = {        # manual section -> man page
    **{n: 'pluk' for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13)},
    10: 'pluk-sam', 11: 'pluk-sam',
    14: 'pluk-pick', 15: 'pluk-options', 16: 'pluk-ops',
}
PREFIX = {'pluk': '', 'pluk-sam': '', 'pluk-pick': 'pick-', 'pluk-options': 'opt-',
          'pluk-ops': 'ops-'}
WHOLE_PAGE = {14: 'pluk-pick', 15: 'pluk-options', 16: 'pluk-ops'}
STOP = {'a', 'an', 'the'}

warnings = []


def warn(msg):
    warnings.append(msg)


def esc(text):
    """Text as zoem source: backslash and curly braces escaped."""
    return text.replace('\\', '\\\\').replace('{', '\\{').replace('}', '\\}')


# __o__o__o__O  sections and ids

class Section:
    def __init__(self, level, caption, num, line):
        self.level = level        # 2, 3, 4 (the Markdown #)
        self.caption = caption    # Markdown, number removed
        self.num = num            # manual section (1..16)
        self.line = line
        self.id = None
        self.refs = []            # section 14 headings: references taken out


ids = set()


def slug(caption):
    text = caption.split(':')[0]
    text = re.sub(r'[`*]', '', text).lower()
    words = [w for w in re.split(r'[^a-z0-9]+', text) if w and w not in STOP]
    return '-'.join(words[:5])


def make_id(sec, parent):
    page = PAGES[sec.num]
    if sec.level == 2 and sec.num in (10, 11):
        base = {10: 'sam', 11: 'bio'}[sec.num]
    elif sec.level == 2 and page != 'pluk-sam' and (page != 'pluk' or sec.num == 1):
        base = {'pluk': 'description', 'pluk-pick': 'pick-description',
                'pluk-options': 'options-description',
                'pluk-ops': 'ops-description'}[page]
    else:
        base = PREFIX[page] + slug(sec.caption)
    cand = base
    if cand in ids and parent is not None:
        cand = parent.id + '-' + base[len(PREFIX[page]):]
    n = 2
    while cand in ids:
        cand = '%s-%d' % (base, n)
        n += 1
    if cand != base:
        warn('id %s for "%s" (line %d): %s taken' % (cand, sec.caption, sec.line, base))
    ids.add(cand)
    return cand


# __o__o__o__O  inline markup

REF_RE = re.compile(r'\b([Ss])ections?\s+(\d+)(?:\s+and\s+(\d+))?(?:,\s+([A-Z][A-Za-z ]*))?')


def ref_one(num, sub=None):
    if sub is not None:
        return '\\secref{%s}' % sub
    if num in WHOLE_PAGE:
        return '\\xr{%s}' % WHOLE_PAGE[num]
    if num not in TOP:
        warn('reference to an unknown section %d' % num)
        return 'section %d' % num
    return '\\secref{%s}' % TOP[num].id


def refs(text):
    def sub(m):
        a = int(m.group(2))
        b = m.group(3)
        tail = m.group(4)
        sublink = None
        if tail and b is None:
            for s in SUBS.get(a, []):
                if tail.startswith(s.caption):
                    sublink = s.id
                    rest = tail[len(s.caption):]
                    return ref_one(a, sublink) + rest
        out = ref_one(a)
        if b is not None:
            out += ' and ' + ref_one(int(b))
        if tail:
            out += ', ' + tail
        return out
    return REF_RE.sub(sub, text)


def link(text, url):
    if url.startswith('http'):
        return '\\aref{%s}{%s}' % (url, text)
    if url == 'SAM-NA.md':
        return '\\secref{na}'
    if url == '../README.md' and text == 'README.md':
        return '\\readme'
    if '/' not in url and not url.endswith('.md'):
        if text != url:
            warn('data file link with text %s: %s' % (text, url))
        return '\\file{%s}' % url
    warn('link not converted: [%s](%s)' % (text, url))
    return '[%s](%s)' % (text, url)


def inline_text(text):
    """Plain Markdown text (no code spans): escapes, links, emphasis, references."""
    text = esc(text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m: link(m.group(1), m.group(2)), text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\\bf{\1}', text)
    text = re.sub(r'(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])', r'\\it{\1}', text)
    text = refs(text)
    if re.search(r'[*_]\S|\]\(', re.sub(r'\\\w+\{[^}]*\}', '', text)):
        if re.search(r'(^|\s)[*_][^\s*_]', text):
            warn('emphasis left? %s' % text.strip()[:70])
    return text


def inline(text):
    parts = re.split(r'(`` .+? ``|`[^`]+`)', text)
    out = []
    for i, p in enumerate(parts):
        if i % 2:
            code = p[3:-3] if p.startswith('`` ') else p[1:-1]
            out.append('\\v{%s}' % esc(code))
        else:
            out.append(inline_text(p))
    return ''.join(out)


def indent(text, n=3):
    return '\n'.join((' ' * n + l) if l.strip() else '' for l in text.split('\n'))


# __o__o__o__O  blocks

def convert_blocks(lines, start):
    """Markdown body lines (no headings) into zoem source."""
    out = []
    i = 0
    notest = False
    while i < len(lines):
        line = lines[i]
        lno = start + i
        if not line.strip():
            i += 1
            continue
        if line.strip() == '<!-- notest -->':
            notest = True
            i += 1
            continue
        if line.startswith('```'):
            lang = line[3:].strip()
            j = i + 1
            while not lines[j].startswith('```'):
                j += 1
            body = esc('\n'.join(lines[i + 1:j]))
            if lang == 'console':
                if notest:
                    out.append('\\notest')
                out.append('\\console{\n%s\n}' % body)
            else:
                out.append('\\verbatim{\n%s\n}' % body)
            notest = False
            i = j + 1
            continue
        if line.startswith('|') and i + 1 < len(lines) \
                and re.match(r'\|[-|]+\|$', lines[i + 1]):
            j = i
            while j < len(lines) and lines[j].startswith('|'):
                j += 1
            out.append(table(lines[i:j], lno))
            i = j
            continue
        m = re.match(r'(- |\d+\. )', line)
        if m:
            numbered = m.group(1)[0].isdigit()
            items = []
            while i < len(lines) and re.match(r'(- |\d+\. |  +\S)', lines[i]):
                if re.match(r'(- |\d+\. )', lines[i]):
                    items.append([re.sub(r'^(- |\d+\. )', '', lines[i])])
                else:
                    items[-1].append(lines[i].strip())
                i += 1
            # (fixed in item 7: these had one brace pair too many, which dropped them)
            opts = '{type}{arabic}{flow}{compact}' if numbered else '{flow}{compact}'
            body = '\n'.join('\\item\n' + indent(inline('\n'.join(it))) for it in items)
            out.append('\\begin{itemize}{%s}\n%s\n\\end{itemize}' % (opts, body))
            continue
        if line.startswith('<!--') or line.startswith('#') or line.startswith('>'):
            warn('line %d not converted: %s' % (lno, line[:60]))
        j = i
        while j < len(lines) and lines[j].strip() and not lines[j].startswith('```') \
                and not (j > i and re.match(r'(- |\d+\. )', lines[j])):
            j += 1
        out.append('\\par{\n%s}' % indent(inline('\n'.join(lines[i:j]))))
        i = j
    return out


def table(rows, lno):
    cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
    head, body = cells[0], cells[2:]
    secs = head[-1] == 'Section'
    # the reports table (Section) has long code in its first column: it wraps too
    spec = ('{lx}' if secs else '{l}') + '{lx}' * (len(head) - 1)
    out = ['\\begin{table}{{spec}{%s}}' % spec,
           '\\thead{%s}' % ''.join('{%s}' % inline(c) for c in head)]
    for r in body:
        if len(r) != len(head):
            warn('table line %d: %d cells' % (lno, len(r)))
        conv = [inline(c) for c in r]
        if secs:
            conv[-1] = ', '.join(ref_one(int(p)) if p.isdigit() else inline(p)
                                 for p in r[-1].split(', '))
        out.append('\\trow{\n%s}' % '\n'.join('   {%s}' % c for c in conv))
    out.append('\\end{table}')
    return '\n'.join(out)


# __o__o__o__O  main

def main():
    manual, readme, partdir = sys.argv[1:4]
    md = open(manual).read().split('\n')
    # headings
    secs = []
    fence = False
    for n, line in enumerate(md, 1):
        if line.startswith('```'):
            fence = not fence
        if fence:
            continue
        m = re.match(r'(#{2,4}) (.*)', line)
        if m:
            level, cap = len(m.group(1)), m.group(2)
            num = None
            mm = re.match(r'(\d+)\.(\d+)? (.*)', cap) if level < 4 else None
            if mm:
                cap = mm.group(3)
                if level == 2:
                    num = int(mm.group(1))
            secs.append(Section(level, cap, num, n))
    cur = None
    for s in secs:
        if s.level == 2:
            cur = s.num
        s.num = cur
    # section 14 headings: the references go out of the caption
    for s in secs:
        m = re.match(r'(.*?) \(sections? (\d+)(?: and (\d+))?\)$', s.caption)
        if m:
            s.caption = m.group(1)
            s.refs = [int(x) for x in m.group(2, 3) if x]
    # ids: the NA ids of pluk-sam first
    sam = open(partdir + '/pluk-sam.azm').read()
    ids.update(re.findall(r'\\sec[23]?\{([^}]+)\}', sam[sam.index('\\sec{na}'):]))
    global TOP, SUBS
    TOP, SUBS = {}, {}
    parent = {2: None, 3: None}
    for s in secs:
        if s.level == 4 and s.num == 16:
            continue
        s.id = make_id(s, parent.get(s.level - 1) if s.level > 2 else None)
        if s.level < 4:
            parent[s.level] = s
        if s.level == 2:
            TOP[s.num] = s
        elif s.level == 3:
            SUBS.setdefault(s.num, []).append(s)
    # bodies
    out = {p: [] for p in PREFIX}
    for k, s in enumerate(secs):
        end = secs[k + 1].line - 1 if k + 1 < len(secs) else len(md)
        body = md[s.line:end]
        page = PAGES[s.num]
        rel = s.level - (1 if page in ('pluk', 'pluk-sam') else 2)
        if page == 'pluk-ops' and s.level == 4:
            m = re.match(r'`(.+)`$', s.caption)
            if not m or not body[0].startswith('<!-- op %s -->' % m.group(1)):
                warn('line %d: operator heading not as expected' % s.line)
            out[page].append('\\op{%s}' % esc(m.group(1)))
            body = body[2:]
        elif rel == 0 or (s.level == 2 and s.num == 1):
            out[page].append('\\sec{%s}{DESCRIPTION}' % s.id)
        else:
            cap = inline(s.caption)
            out[page].append('\\sec%s{%s}{%s}' % ('' if rel == 1 else rel, s.id, cap))
        if s.refs:
            out[page].append('\\par{See %s.}' % ' and '.join(ref_one(r) for r in s.refs))
        out[page].extend(convert_blocks(body, s.line + 1))
    # HISTORY from README.md: the italic paragraph after the title
    rd = open(readme).read()
    m = re.search(r'\n\*(This software is.*?)\*\n', rd, re.S)
    if m:
        out['pluk'].append('\\sec{history}{HISTORY}')
        out['pluk'].extend(convert_blocks(m.group(1).split('\n'), 0))
    else:
        warn('README.md: the history paragraph not found')
    # write
    for page in ('pluk', 'pluk-pick', 'pluk-options', 'pluk-ops'):
        path = '%s/%s.azm' % (partdir, page)
        old = open(path).read()
        head = re.match(r'((?:\\:.*\n)*)', old).group(1)
        head = re.sub(r' *A stub until docstep3 item 5\.', '', head)
        head += '\\: Converted from doc/PLUK-MANUAL.md by tools/md2azm.py (item 5).\n'
        open(path, 'w').write(head + '\n' + '\n\n'.join(out[page]) + '\n')
    k = sam.index('\\sec{sam}')
    sam = sam[:k] + '\n\n'.join(out['pluk-sam']) + '\n\n' + sam[sam.index('\\sec{na}'):]
    open(partdir + '/pluk-sam.azm', 'w').write(sam)
    for w in warnings:
        print('md2azm: ' + w, file=sys.stderr)


if __name__ == '__main__':
    main()
