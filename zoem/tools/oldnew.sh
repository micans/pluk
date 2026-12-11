#!/bin/sh
# oldnew.sh SRCDIR NAME..
#
# Build the zoem documents NAME.azm of SRCDIR (e.g. ../mcl/mcl-22-282/doc) twice, with
# the old macros (pud/, aephea/: 12-248) and with the new (pud2/, aephea2/), as man page
# and HTML, out of tree (plan/docstep2.txt item 2): SRCDIR is not touched.
#
#   out/oldnew/<label>/old/    a copy of the sources (*.azm, *.zmm, stamp.*), the
#                              documents built with the old macros
#   out/oldnew/<label>/new/    a copy in which the imports of pud/ and aephea/ become
#                              pud2/ and aephea2/ (the one change a document needs to
#                              move over), the documents built with the new macros
#   out/oldnew/<label>/report  per document: zoem messages, groff -t -ww warnings and
#                              tidy lines, old and new, and the number of lines in
#                              which the rendered man pages (plain text) differ
#
# <label> is the name of SRCDIR, or of its parent when SRCDIR is called doc (for mcl:
# mcl-22-282). The copies are refreshed on every run, so that edits to the sources
# count. Per document the files beside its outputs are <name>.zoem-roff.log,
# <name>.zoem-html.log, <name>.groff.log, <name>.tidy.log, and <name>.txt (the
# rendered man page). The documents share one directory per version: their auxiliary
# files are named after them.
#
# Run from pluk/zoem (the Makefile's ZOEMSEARCHPATH, mac/ first, finds both versions).

set -u

[ $# -ge 2 ] || { echo "usage: oldnew.sh SRCDIR NAME.." >&2; exit 2; }
src=$1; shift
here=$(pwd)
zoem=${ZOEM:-zoem}
export ZOEMSEARCHPATH="$here/mac"

label=$(basename "$(cd "$src" && pwd)")
[ "$label" = doc ] && label=$(basename "$(cd "$src/.." && pwd)")
top="$here/out/oldnew/$label"

for v in old new; do
  d="$top/$v"
  mkdir -p "$d"
  for f in "$src"/*.azm "$src"/*.zmm "$src"/*.shared "$src"/stamp.*; do
    [ -f "$f" ] || continue
    # Imports relative to aephea's own tree (webindex.azm: ../aephea/) go through
    # the search path, for old and new alike.
    if [ "$v" = new ]; then
      sed -e 's#\(import\|input\){\.\./\(aephea\|pud\)/#\1{\2/#g' \
          -e 's#\(import\|input\){pud/#\1{pud2/#g' \
          -e 's#\(import\|input\){aephea/#\1{aephea2/#g' \
          -e 's#{aephea2/simpledocument2\.zmm}#{aephea2/simpledocument.zmm}#g' \
          "$f" > "$d/$(basename "$f")"
    else
      sed -e 's#\(import\|input\){\.\./\(aephea\|pud\)/#\1{\2/#g' "$f" > "$d/$(basename "$f")"
    fi
  done
done

# DEVICES: roff and html (manual pages), or html alone (simpledocument's documents,
# which have no man page); for html alone the text comparison is made on the
# visible text of the HTML pages (tools/htmltext.py, one word per line).
devices=${DEVICES:-roff html}

build() {   # version name: build name in $top/version
  v=$1; name=$2
  (
    cd "$top/$v" || exit 1
    sec=$(sed -n 's/.*{section}{\([0-9]\)}.*/\1/p' "$name.azm" | head -n 1)
    : "${sec:=1}"
    for dev in $devices; do
      [ $dev = roff ] && out="$name.$sec" || out="$name.html"
      if [ "$v" = old ]; then
        # the old macros: one .zmt/.zmr for both devices; two runs per device
        touch "$name.zmt" "$name.zmr"
        "$zoem" -d $dev -i "$name.azm" -o "$out" > /dev/null 2>&1
        "$zoem" -d $dev -i "$name.azm" -o "$out" > "$name.zoem-$dev.log" 2>&1
      else
        sh "$here/../doc/tools/runzoem.sh" $dev "$name.azm" "$out" > "$name.zoem-$dev.log" 2>&1
      fi
    done
    tidy -q -e "$name.html" > "$name.tidy.log" 2>&1
    if [ "$devices" = html ]; then
      python3 -I "$here/tools/htmltext.py" "$name.html" > "$name.txt"
    else
      groff -t -ww -z -Tutf8 -man "$name.$sec" > "$name.groff.log" 2>&1
      groff -t -man -Tutf8 -P-cbou "$name.$sec" 2>/dev/null > "$name.txt"
    fi
  )
}

count() {   # pattern file: number of matching lines (0 if the file is missing)
  if [ -f "$2" ]; then grep -c "$1" "$2"; else echo 0; fi
}

if [ "$devices" = html ]; then what='html words differ'; else what='text lines differ'; fi
{
  printf '%-16s %15s %15s %15s   %s\n' document 'zoem old/new' 'groff old/new' \
    'tidy old/new' "$what"
  for name in "$@"; do
    build old "$name"
    build new "$name"
    o="$top/old/$name"; n="$top/new/$name"
    zo=$(cat "$o.zoem-roff.log" "$o.zoem-html.log" 2>/dev/null | grep -c '___\|>>>')
    zn=$(cat "$n.zoem-roff.log" "$n.zoem-html.log" 2>/dev/null | grep -c '___\|>>>')
    d=$(diff "$o.txt" "$n.txt" | grep -c '^[<>]')
    printf '%-16s %15s %15s %15s   %s\n' "$name" "$zo/$zn" \
      "$(count . "$o.groff.log")/$(count . "$n.groff.log")" \
      "$(count . "$o.tidy.log")/$(count . "$n.tidy.log")" "$d"
  done
} > "$top/report"

cat "$top/report"
echo "(details: $top/{old,new}/<document>.*)"
