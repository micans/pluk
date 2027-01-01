#!/bin/sh
# runzoem.sh DEVICE INPUT.azm OUTPUT
#
# Run zoem in the current directory until its auxiliary files are stable. pud2/man.zmm
# writes <base>.<device>.zmt (table of contents) and .zmr (references) during a run and
# reads them at the start of the next, so a change in sections or references needs a
# second run (zoem/plan/docstep1-notes.txt, item 3). Missing auxiliary files are created
# empty first, so that the first run does not report 'failure opening (rerun?)'.

set -eu

dev=$1
in=$2
out=$3
zoem=${ZOEM:-zoem}
# Further zoem options, e.g. ZOEMFLAGS='-allow date' for a document that calls
# \system{date} (split on white space).
flags=${ZOEMFLAGS:-}

# Markdown: the device directive \I (indent) is worth two spaces, the indent of the
# continuation lines of a list item ('- '); zoem's default tab length is 0.
tl=0
[ "$dev" = md ] && tl=2

base=$(basename "$in" .azm)
aux="$base.$dev"
touch "$aux.zmt" "$aux.zmr"

# The checksum of the auxiliary files; <base>.fqf-<device> is that of pud2/faq.zmm (the
# contents of a faq), there only for a faq.
auxsum() {
  cat "$aux.zmt" "$aux.zmr" "$base.fqf-$dev" 2>/dev/null | cksum
}

# zoem's messages are shown for the last run only: an earlier run reports the
# references that the .zmr does not hold yet (item 9). A reference still missing in
# the last run is an error (decision 5): zoem's ref.zmm reports it as '[REF] ...'.
msgs=$(mktemp)
trap 'rm -f "$msgs"' EXIT

i=0
while :; do
  before=$(auxsum)
  if ! "$zoem" $flags -tl "$tl" -d "$dev" -i "$in" -o "$out" 2> "$msgs"; then
    cat "$msgs" >&2
    exit 1
  fi
  after=$(auxsum)
  [ "$before" = "$after" ] && break
  i=$((i + 1))
  if [ $i -ge 3 ]; then
    cat "$msgs" >&2
    echo "runzoem.sh: the auxiliary files of $aux still changing after 3 runs" >&2
    exit 1
  fi
done
cat "$msgs" >&2
if grep -q '\[REF\]' "$msgs"; then
  echo "runzoem.sh: $in: reference to an unknown id (device $dev)" >&2
  exit 1
fi
# An id defined twice (refload's warning, when the .zmr is read): ids must be unique,
# across all man pages of a set too (docstep3 item 2). The warning goes through the
# device mapping (in md: \_\_\_ label ...), hence the loose pattern.
if grep -q 'label .* already defined' "$msgs"; then
  echo "runzoem.sh: $in: an id defined twice (device $dev)" >&2
  exit 1
fi
