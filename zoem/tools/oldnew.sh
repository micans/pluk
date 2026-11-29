#!/bin/sh
# oldnew.sh SRCDIR NAME..
#
# Build the zoem documents NAME.azm of SRCDIR (e.g. ../mcl/mcl-22-282/doc) twice, with
# the old macros (pud/, aephea/: 12-248) and with the new (pud2/, aephea2/), as man page
# and HTML, out of tree (plan/docstep2.txt item 2): SRCDIR is not touched. The sources
# (*.azm, *.zmm, stamp.*) are copied into out/oldnew/<NAME>/old and .../new; in the
# copies for new, the imports of pud/ and aephea/ become pud2/ and aephea2/ (the one
# change a document needs to move over). Then for each: groff -t -ww on the man page,
# tidy on the HTML, and the rendered man pages compared (old against new).
#
# Run from pluk/zoem (the Makefile's ZOEMSEARCHPATH, mac/ first, finds both versions).

set -u

[ $# -ge 2 ] || { echo "usage: oldnew.sh SRCDIR NAME.." >&2; exit 2; }
src=$1; shift
here=$(pwd)
zoem=${ZOEM:-zoem}
export ZOEMSEARCHPATH="$here/mac"

for name in "$@"; do
  top="$here/out/oldnew/$name"
  for v in old new; do
    d="$top/$v"
    mkdir -p "$d"
    cp -p "$src"/*.azm "$src"/*.zmm "$d"/ 2>/dev/null
    cp -p "$src"/stamp.* "$d"/ 2>/dev/null
    chmod u+w "$d"/*
    if [ "$v" = new ]; then
      for f in "$d"/*.azm "$d"/*.zmm; do
        sed -e 's#\(import\|input\){pud/#\1{pud2/#g' \
            -e 's#\(import\|input\){aephea/#\1{aephea2/#g' "$f" > "$f.tmp" && mv "$f.tmp" "$f"
      done
    fi
    (
      cd "$d" || exit 1
      sec=$(sed -n 's/.*{section}{\([0-9]\)}.*/\1/p' "$name.azm" | head -n 1)
      : "${sec:=1}"
      if [ "$v" = old ]; then
        # the old pud/man.zmm: one .zmt/.zmr for both devices; two runs per device
        for dev in roff html; do
          [ $dev = roff ] && out="$name.$sec" || out="$name.html"
          touch "$name.zmt" "$name.zmr"
          "$zoem" -d $dev -i "$name.azm" -o "$out" > /dev/null 2>&1
          "$zoem" -d $dev -i "$name.azm" -o "$out" > "zoem.$dev.log" 2>&1
        done
      else
        sh "$here/tools/runzoem.sh" roff "$name.azm" "$name.$sec" > zoem.roff.log 2>&1
        sh "$here/tools/runzoem.sh" html "$name.azm" "$name.html" > zoem.html.log 2>&1
      fi
      groff -t -ww -z -Tutf8 -man "$name.$sec" > groff.log 2>&1
      tidy -q -e "$name.html" > tidy.log 2>&1
      groff -t -man -Tutf8 -P-cbou "$name.$sec" 2>/dev/null > "$name.txt"
      if [ "$v" = new ]; then
        # A preview of the new look until item 4 makes it aephea2's default: the
        # embedded <style> replaced by a link to (a copy of) azm/pluk.css.
        cp -p "$here/azm/pluk.css" .
        python3 -I -c 'import re, sys
s = open(sys.argv[1], encoding="utf-8").read()
s = re.sub(r"<style[^>]*>.*?</style>", "<link rel=\"stylesheet\" href=\"pluk.css\">", s, count=1, flags=re.S)
open(sys.argv[2], "w", encoding="utf-8").write(s)' "$name.html" "$name.modern.html"
      fi
      echo "$v" > sec
      echo "$sec" >> sec
    )
  done
  echo "== $name"
  for v in old new; do
    d="$top/$v"
    printf '   %s: zoem %s/%s lines, groff %s warnings, tidy %s lines\n' "$v" \
      "$(grep -c . "$d/zoem.roff.log" 2>/dev/null)" "$(grep -c . "$d/zoem.html.log" 2>/dev/null)" \
      "$(grep -c . "$d/groff.log")" "$(grep -c . "$d/tidy.log")"
  done
  n=$(diff "$top/old/$name.txt" "$top/new/$name.txt" | grep -c '^[<>]')
  echo "   rendered man page: $n lines differ ($top/{old,new}/$name.txt)"
done
