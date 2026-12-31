#!/usr/bin/env python3
"""Run the console examples of the pluk documents and compare their output
(plan/MANUAL.design.txt section 4).

    doccheck.py [--update] PLUK DOCUMENT.. [--in DIR DOCUMENT..] [--copy DIR DOCUMENT..]

    PLUK      path of the pluk binary to test, e.g. ../target/release/pluk; its
              directory is put first on the PATH, so that 'pluk' in the examples is it.
    DOCUMENT  a markdown file whose ```console examples are run. By default each runs
              in a scratch copy of the files of the document's own directory, so its
              examples name files as 'harvest.txt'.
    --in DIR  the documents after it run instead in a scratch copy of DIR, so their
              examples name its files as 'harvest.txt'. For doc/md/*.md, whose
              data files are in doc/data.
    --copy DIR  the documents after it run instead in a scratch directory that holds a
              copy of DIR at its path relative to the document's directory, so their
              examples name files as 'doc/data/harvest.txt'. For README.md (--copy
              ../../doc/data from pluk/test).
    --update  rewrite the expected output of failing examples in place (see below).

    Usually run via make (in pluk/): make test, or make docupdate after editing an
    example. See README.txt in this directory.

Every ```console block (any fence of three or more backticks) is run, except one
preceded by a line <!-- notest -->. In a block, a line starting with '$ ' is a command
(a trailing backslash joins the next line); the lines up to the next command are its
expected output. The commands of one document run in order, in a fresh copy of the
document's directory, with PLUK's directory first on the PATH. After --in DIR they run
in a fresh copy of DIR (the manual: doc/data; zoem/plan/docstep4.txt item 1b). After
--copy DIR the documents that follow run instead in a fresh directory that holds a copy
of DIR at its path relative to the document (README.md at the top of the repository:
--copy doc/data, so that its examples name doc/data/harvest.txt and the whole repository
is not copied; plan/step34.txt decision 4).

Expected lines starting with 'pluk:' are compared with stderr: each must occur, in order.
The other lines are compared with stdout, all of them (in a command that contains 2>&1
every expected line is compared with stdout, where pluk's messages then are); a line '...' stands for any number
of lines. Runs of white space count as one separator. The exit status is not compared.

Outside the code blocks two references are checked as well (plan/step31.txt decision 5):
a relative link [text](FILE) must name an existing file relative to the document, the ID in
a link to #ID or FILE.md#ID must be an id or a heading there, and in a
document with numbered sections (## N. Title, ### N.M ...) 'section N' and 'sections N,
M and K' must name one of them; a reference preceded by a file name (plan/X.txt section
6) is to that file and is not checked.

With --update (plan/step34.txt decision 5) the expected output of an example that does
not match is rewritten in the document with the actual output, and docalign.py aligns
the changed documents. A '...' line is kept: the lines shown before and after it keep
their count, refilled from the actual output (all of it if that is not longer). Expected
'pluk:' lines are kept as written, at the same place among the other lines; when stderr
does not match them the example is reported as a failure, for the author to fix. In a
command with 2>&1 all expected lines are stdout and all are rewritten. An example whose
stdout is empty where output was shown is not rewritten but reported (a missing file or
a broken command would otherwise wipe the output).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

FENCE = re.compile(r'^( {0,3})(`{3,})\s*(\S*)')


def examples(path):
    """(line number, command, expected lines, start, end, indent) for each command of a
    console block; lines[start:end] of the document hold the expected lines (0-based),
    each preceded by indent spaces."""
    lines = open(path, encoding='utf-8').read().split('\n')
    found = []
    i = 0
    notest = False
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            if lines[i].strip() == '<!-- notest -->':
                notest = True
            elif lines[i].strip():
                notest = False
            i += 1
            continue
        indent, fence, lang = len(m.group(1)), m.group(2), m.group(3)
        body = []
        i += 1
        while i < len(lines) and not re.match(r'^ {0,3}' + fence + r'`*\s*$', lines[i]):
            # As CommonMark: the fence's indentation is removed from the content lines.
            text = lines[i]
            k = 0
            while k < indent and k < len(text) and text[k] == ' ':
                k += 1
            body.append((i + 1, text[k:]))
            i += 1
        i += 1
        if lang != 'console' or notest:
            notest = False
            continue
        k = 0
        while k < len(body):
            lineno, text = body[k]
            if not text.startswith('$ '):
                k += 1
                continue
            command = text[2:]
            while command.endswith('\\') and k + 1 < len(body):
                k += 1
                command = command[:-1] + ' ' + body[k][1].strip()
            k += 1
            # The closing fence is line i - 1 (0-based), the first line after the body.
            start = body[k][0] - 1 if k < len(body) else i - 1
            expected = []
            while k < len(body) and not body[k][1].startswith('$ '):
                expected.append(body[k][1])
                k += 1
            while expected and not expected[-1].strip():
                expected.pop()
            found.append((lineno, command, expected, start, start + len(expected), indent))
    return found


LINK = re.compile(r'\]\(([^)\s]+)\)')
NUM = r'\d+(?:\.\d+)?'
# The file name may end a link, [plan/X.txt](URL) section 6, hence the optional ')'
# (zoem docstep1 item 6).
SECTION = re.compile(r'(\S+\.(?:txt|md)\)?\s+)?\b[Ss]ections?\s+(' + NUM + r'(?:(?:,\s*|\s+and\s+|\s+to\s+)' + NUM + r')*)')
HEADING = re.compile(r'^#{2,4}\s+(' + NUM + r')\.?\s')


def anchors(path):
    """The targets of #fragment links to a Markdown file: its <a id=".."> and, as GitHub
    makes them, its headings in lower case, without punctuation, spaces as '-'."""
    text = open(path, encoding='utf-8').read()
    found = set(re.findall(r'<a id="([^"]*)"', text))
    for heading in re.findall(r'^#+ +(.*?) *$', text, re.M):
        found.add(re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-'))
    return found


def references(path):
    """Failures of the link and section references of one document (text)."""
    lines = open(path, encoding='utf-8').read().split('\n')
    here = os.path.dirname(os.path.abspath(path))
    prose, inside, fence = [], False, None
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if m and not inside:
            inside, fence = True, m.group(2)
            continue
        if inside:
            if re.match(r'^ {0,3}' + fence + r'`*\s*$', line):
                inside = False
            continue
        prose.append((i + 1, line))
    sections = {m.group(1) for _, line in prose for m in [HEADING.match(line)] if m}
    failures = []
    for lineno, line in prose:
        for target in LINK.findall(line):
            if re.match(r'^[a-z]+:', target):
                continue
            name, _, fragment = target.partition('#')
            file = os.path.join(here, name) if name else path
            if not os.path.exists(file):
                failures.append('%s:%d: link to [%s], which does not exist relative to %s' % (path, lineno, target, here))
            elif fragment and file.endswith('.md') and fragment not in anchors(file):
                failures.append('%s:%d: link to [%s]: no such id or heading' % (path, lineno, target))
        if not sections:
            continue
        for m in SECTION.finditer(line):
            if m.group(1):
                continue
            for n in re.findall(NUM, m.group(2)):
                if n not in sections:
                    failures.append('%s:%d: reference to section %s, which the document does not have' % (
                        path, lineno, n))
    return failures


def norm(line):
    return ' '.join(line.split())


def matches(expected, actual):
    """Whether actual (lines) matches expected (lines, '...' any number of lines)."""
    if not expected:
        return not actual
    if expected[0] == '...':
        return any(matches(expected[1:], actual[k:]) for k in range(len(actual) + 1))
    return bool(actual) and expected[0] == actual[0] and matches(expected[1:], actual[1:])


def subsequence(expected, actual):
    it = iter(actual)
    return all(any(e == a for a in it) for e in expected)


def refill(expected, actual, merged):
    """The expected lines rewritten from actual (stdout lines, without TAB alignment):
    '...' kept with the line counts around it, 'pluk:' lines kept in place (unless merged)."""
    shown = [e for e in expected if merged or not e.startswith('pluk:')]
    if '...' in shown:
        first = shown.index('...')
        after = len(shown) - 1 - max(k for k, e in enumerate(shown) if e == '...')
        if len(actual) > first + after:
            new = actual[:first] + ['...'] + (actual[len(actual) - after:] if after else [])
        else:
            new = list(actual)
    else:
        new = list(actual)
    if merged:
        return new
    # Each 'pluk:' line goes back after as many other lines as preceded it (at most all).
    result, taken = [], 0
    for e in expected:
        if e.startswith('pluk:'):
            result.append(e)
        elif taken < len(new):
            result.append(new[taken])
            taken += 1
    return result + new[taken:]


def subdirs(directory, names):
    """For copytree: the files of a directory only (the document's own directory, which
    may hold anything in subdirectories)."""
    return [n for n in names if os.path.isdir(os.path.join(directory, n))]


def check(pluk, document, place=None, update=False):
    """Run the examples of one document; the number run, the list of failures (text) and,
    with update, the replacements (start, end, indent, lines). place: None (a copy of
    the files of the document's directory), ('--in', DIR) (a copy of DIR) or ('--copy',
    DIR) (a directory holding a copy of DIR at its path relative to the document)."""
    failures, replacements = [], []
    work = tempfile.mkdtemp(prefix='doccheck-')
    try:
        if place is None:
            here = os.path.join(work, 'doc')
            shutil.copytree(os.path.dirname(os.path.abspath(document)), here, ignore=subdirs)
        elif place[0] == '--in':
            here = os.path.join(work, 'doc')
            shutil.copytree(place[1], here)
        else:
            here = work
            rel = os.path.relpath(os.path.abspath(place[1]), os.path.dirname(os.path.abspath(document)))
            if rel.startswith('..'):
                sys.exit('doccheck.py: --copy %s is not below the directory of %s' % (place[1], document))
            shutil.copytree(place[1], os.path.join(work, rel))
        env = dict(os.environ)
        env['PATH'] = os.path.dirname(os.path.abspath(pluk)) + os.pathsep + env.get('PATH', '')
        runs = examples(document)
        for lineno, command, expected, start, end, indent in runs:
            r = subprocess.run(command, shell=True, cwd=here, env=env, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL)
            merged = '2>&1' in command
            want_err = [norm(e) for e in expected if e.startswith('pluk:') and not merged]
            want_out = [norm(e) for e in expected if merged or not e.startswith('pluk:')]
            got_out = [norm(o) for o in r.stdout.split('\n')]
            got_err = [norm(e) for e in r.stderr.split('\n')]
            while got_out and not got_out[-1]:
                got_out.pop()
            out_ok, err_ok = matches(want_out, got_out), subsequence(want_err, got_err)
            # Empty output where some was shown (a missing file, a broken command) is
            # reported rather than written: it would wipe the example.
            if update and not out_ok and (r.stdout.strip() or not want_out):
                actual = r.stdout.rstrip('\n').split('\n') if r.stdout.strip() else []
                replacements.append((start, end, indent, refill(expected, actual, merged)))
                print('%s:%d: updated: $ %s' % (document, lineno, command))
                out_ok = True
            if not out_ok or not err_ok:
                failures.append('%s:%d: $ %s\n  expected:\n%s\n  stdout:\n%s\n  stderr:\n%s' % (
                    document, lineno, command,
                    '\n'.join('    ' + e for e in expected),
                    '\n'.join('    ' + o for o in r.stdout.rstrip('\n').split('\n')),
                    '\n'.join('    ' + e for e in r.stderr.rstrip('\n').split('\n'))))
        return len(runs), failures, replacements
    finally:
        shutil.rmtree(work)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    update = sys.argv[1] == '--update'
    if update:
        del sys.argv[1]
        if len(sys.argv) < 3:
            sys.exit(__doc__)
    pluk, args = sys.argv[1], sys.argv[2:]
    if not (os.path.isfile(pluk) and os.access(pluk, os.X_OK)):
        sys.exit('doccheck.py: PLUK [%s] is not an executable file (e.g. ../target/release/pluk)' % pluk)
    total, failed = 0, []
    place = None
    while args:
        document = args.pop(0)
        if document in ('--copy', '--in'):
            if not args or not os.path.isdir(args[0]):
                sys.exit('doccheck.py: %s needs a directory' % document)
            place = (document, args.pop(0))
            continue
        failed.extend(references(document))
        n, failures, replacements = check(pluk, document, place, update)
        total += n
        failed.extend(failures)
        if replacements:
            lines = open(document, encoding='utf-8').read().split('\n')
            for start, end, indent, new in sorted(replacements, reverse=True):
                lines[start:end] = [' ' * indent + line if line else line for line in new]
            open(document, 'w', encoding='utf-8').write('\n'.join(lines))
            import docalign
            docalign.align_document(document)
    for f in failed:
        print(f)
    if failed:
        print('--- %d of %d documentation examples failed ---' % (len(failed), total))
        sys.exit(1)
    print('--- %d documentation examples run ---' % total)


if __name__ == '__main__':
    main()
