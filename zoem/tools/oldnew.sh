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
  for f in "$src"/*.azm "$src"/*.zmm "$src"/stamp.*; do
    [ -f "$f" ] || continue
    if [ "$v" = new ]; then
      sed -e 's#\(import\|input\){pud/#\1{pud2/#g' \
          -e 's#\(import\|input\){aephea/#\1{aephea2/#g' "$f" > "$d/$(basename "$f")"
    else
      cp "$f" "$d/"
    fi
  done
done

build() {   # version name: build name in $top/version
  v=$1; name=$2
  (
    cd "$top/$v" || exit 1
    sec=$(sed -n 's/.*{section}{\([0-9]\)}.*/\1/p' "$name.azm" | head -n 1)
    : "${sec:=1}"
    if [ "$v" = old ]; then
      # the old pud/man.zmm: one .zmt/.zmr for both devices; two runs per device
      for dev in roff html; do
        [ $dev = roff ] && out="$name.$sec" || out="$name.html"
        touch "$name.zmt" "$name.zmr"
        "$zoem" -d $dev -i "$name.azm" -o "$out" > /dev/null 2>&1
        "$zoem" -d $dev -i "$name.azm" -o "$out" > "$name.zoem-$dev.log" 2>&1
      done
    else
      sh "$here/tools/runzoem.sh" roff "$name.azm" "$name.$sec" > "$name.zoem-roff.log" 2>&1
      sh "$here/tools/runzoem.sh" html "$name.azm" "$name.html" > "$name.zoem-html.log" 2>&1
    fi
    groff -t -ww -z -Tutf8 -man "$name.$sec" > "$name.groff.log" 2>&1
    tidy -q -e "$name.html" > "$name.tidy.log" 2>&1
    groff -t -man -Tutf8 -P-cbou "$name.$sec" 2>/dev/null > "$name.txt"
  )
}

count() {   # pattern file: number of matching lines (0 if the file is missing)
  if [ -f "$2" ]; then grep -c "$1" "$2"; else echo 0; fi
}

{
  printf '%-16s %15s %15s %15s   %s\n' document 'zoem old/new' 'groff old/new' \
    'tidy old/new' 'text lines differ'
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
