# The working copy of the next aephea release (aephea2, pud2 in mac/; plan/docstep2.txt)
# and its tests. The pluk manual written with these macros moved to ../doc (sources,
# Makefile, tools; plan/docstep4.txt item 1).
#
#   make smoke   test/*.azm as man pages through groff (no warnings allowed) and as
#                HTML through tidy (no errors or warnings allowed); the references
#                between man pages (test/xref); the documentation of aephea2/pud2
#                (mac/doc); the operator entries of pluk.zmm as opscheck reads them
#   make oldnew  documents of another distribution built with the old macros (pud,
#                aephea) and the new (pud2, aephea2), out of tree, and compared
#                (tools/oldnew.sh; docstep2 item 2); e.g.
#                make oldnew SRC=../mcl/mcl-22-282/doc NAMES="mcl mcxio"
#   make clean   remove out/

ZOEM     = zoem
PYTHON   = python3
PLUK     = ../pluk/target/release/pluk
CARGO    = ../pluk/Cargo.toml
DATA     = ../doc
OUT      = out

# The pluk documentation's tools (runzoem.sh, mkops.py, htmllinks.py) and pluk's
# checkers (doccheck.py, opscheck.py), used here too.
DOCTOOLS = ../doc/tools
CHECKS   = ../pluk/test

# mac/ first: our copy of the aephea macros shadows the installed aephea (decision 1);
# ../doc/src for the pluk macros (pluk.zmm, used by some test pages); out/ for the
# version stamp and the operator table.
export ZOEMSEARCHPATH := $(CURDIR)/mac:$(abspath ../doc/src):$(CURDIR)/$(OUT)
export ZOEM

MACROS   = $(wildcard mac/*/*.zmm) ../doc/src/pluk.zmm
STAMP    = $(OUT)/stamp.version
STYLE    = mac/aephea2/base.css

# The operator table of pluk (docstep3 item 3), for test/optest.azm.
OPS      = $(OUT)/ops.zmm

.PHONY: smoke xref oldnew clean FORCE

# A failed zoem run (e.g. a reference to an unknown id) leaves its output file; make
# must not take that for up to date.
.DELETE_ON_ERROR:

# The version, from pluk's Cargo.toml (pluk.zmm shows it). Rewritten only when it
# changes, so that the outputs are not rebuilt for nothing.
$(STAMP): FORCE | $(OUT)
	@v=$$(sed -n 's/^version *= *"\(.*\)"/\1/p' $(CARGO) | head -n 1); \
	if [ -z "$$v" ]; then echo "no version in $(CARGO)" >&2; exit 1; fi; \
	if [ "$$(cat $@ 2>/dev/null)" != "$$v" ]; then echo "$$v" > $@; echo "version $$v"; fi

$(OUT):
	mkdir -p $@

# zoem writes its auxiliary files (<name>.<device>.zmt, .zmr) in its working
# directory; runzoem.sh reruns it until they are stable.
RUNZOEM  = sh $(abspath $(DOCTOOLS))/runzoem.sh

# Smoke test of the macros: test/*.azm as man pages, through groff with all warnings
# and the terminal device (-Tutf8; the default device ps has a font C, so that
# \fC passes there but not in man).
SMOKE    = $(patsubst test/%.azm,$(OUT)/test/%.7,$(wildcard test/*.azm))
SMOKEHTML = $(SMOKE:.7=.html)

# The operator entry test page (docstep3 item 3): also its Markdown, for opscheck.py
# (only the signatures and markers: the page has a few operators, not all) and
# doccheck.py (an example, and one after \notest that is not run). Defined before
# the smoke rule: make expands prerequisites when it reads the rule.
OPTESTMD = $(OUT)/test/optest.md

# The documentation of aephea2/pud2 (docstep2 item 5): mac/doc/<page>.azm, built out
# of tree in out/doc/, with mac/doc on the search path (aephea2.shared) and its stamp
# files copied there (aephea2.shared inserts them from the working directory).
DOC2     = aephea2-base pud2-man
DOC2MAN  = $(DOC2:%=$(OUT)/doc/%.7)
DOC2HTML = $(DOC2:%=$(OUT)/doc/%.html)
DOCPATH  = $(ZOEMSEARCHPATH):$(CURDIR)/mac/doc

# The HTML checks take every page in out/test/, including the further pages of a
# split document; the data files of ../doc are copied there for the links to them.
# The pages of out/doc/ get groff and tidy, not the link check: they link to sibling
# pages of the old documentation, which are not built here.
smoke: $(SMOKE) $(SMOKEHTML) $(OUT)/test/pluk.css $(DOC2MAN) $(DOC2HTML) xref $(OPTESTMD)
	@for f in $(SMOKE) $(DOC2MAN) $(XREFMAN); do \
	  w=$$(groff -t -ww -z -Tutf8 -man $$f 2>&1); \
	  if [ -n "$$w" ]; then echo "$$w"; exit 1; fi; \
	done; echo "smoke: groff clean ($(words $(SMOKE) $(DOC2MAN) $(XREFMAN)) page(s))"
	@n=0; for f in $(OUT)/test/*.html $(DOC2HTML) $(XREFHTML); do \
	  tidy -q -e $$f || exit 1; n=$$((n + 1)); \
	done; echo "smoke: tidy clean ($$n page(s))"
	@mkdir -p $(OUT)/test/data && cp -p $(DATA)/data/* $(OUT)/test/data/
	@$(PYTHON) $(DOCTOOLS)/htmllinks.py $(OUT)/test/*.html && echo "smoke: links resolve"
	@cp $(STYLE) $(XREF)/pluk.css
	@$(PYTHON) $(DOCTOOLS)/htmllinks.py $(XREFHTML) && echo "smoke: xref links resolve"
	@o=$$($(PYTHON) -B $(CHECKS)/opscheck.py $(PLUK) $(OPTESTMD)); \
	  echo "$$o" | grep -q '^--- operator reference' || { echo "$$o"; exit 1; }; \
	  if echo "$$o" | grep -e 'signature of' -e 'is not a pluk operator'; then exit 1; fi; \
	  echo "smoke: operator entries as opscheck reads them"
	@$(PYTHON) -B $(CHECKS)/doccheck.py $(PLUK) $(OPTESTMD)

$(OPS): $(PLUK) $(DOCTOOLS)/mkops.py | $(OUT)
	$(PLUK) --list-ops-tsv < /dev/null | $(PYTHON) -I $(DOCTOOLS)/mkops.py > $@

$(OUT)/test/optest.7 $(OUT)/test/optest.html: $(OPS)

$(OPTESTMD): test/optest.azm $(STAMP) $(MACROS) $(OPS) | $(OUT)
	@mkdir -p $(OUT)/test
	cd $(OUT)/test && $(RUNZOEM) md $(CURDIR)/$< $(notdir $@)

# Cross-references between man pages (docstep3 item 2), on a small set: test/xref/
# has two parts, a wrapper per man page (xref-a, xref-b) and the all-in-one
# document (xref-all), built in out/test/xref/. The all-in-one comes first, in all
# three devices: the wrappers load its reference table for their device
# (xref-all.<device>.zmr).
XREF      = $(OUT)/test/xref
XREFPATH  = $(ZOEMSEARCHPATH):$(CURDIR)/test/xref
XREFSRC   = $(wildcard test/xref/*.azm)
XREFMAN   = $(XREF)/xref-all.7 $(XREF)/xref-a.7 $(XREF)/xref-b.7
XREFHTML  = $(XREF)/xref-all.html $(XREF)/xref-a.html $(XREF)/xref-b.html

xref: $(XREFMAN) $(XREFHTML) $(XREF)/xref-all.md

$(XREF)/xref-all.7: $(XREFSRC) $(MACROS) | $(OUT)
	@mkdir -p $(XREF)
	cd $(XREF) && ZOEMSEARCHPATH=$(XREFPATH) $(RUNZOEM) roff $(CURDIR)/test/xref/xref-all.azm xref-all.7

$(XREF)/xref-all.html: $(XREFSRC) $(MACROS) | $(OUT)
	@mkdir -p $(XREF)
	cd $(XREF) && ZOEMSEARCHPATH=$(XREFPATH) $(RUNZOEM) html $(CURDIR)/test/xref/xref-all.azm xref-all.html

$(XREF)/xref-all.md: $(XREFSRC) $(MACROS) | $(OUT)
	@mkdir -p $(XREF)
	cd $(XREF) && ZOEMSEARCHPATH=$(XREFPATH) $(RUNZOEM) md $(CURDIR)/test/xref/xref-all.azm xref-all.md

$(XREF)/xref-%.7: $(XREFSRC) $(MACROS) $(XREF)/xref-all.7
	cd $(XREF) && ZOEMSEARCHPATH=$(XREFPATH) $(RUNZOEM) roff $(CURDIR)/test/xref/xref-$*.azm xref-$*.7

$(XREF)/xref-%.html: $(XREFSRC) $(MACROS) $(XREF)/xref-all.html
	cd $(XREF) && ZOEMSEARCHPATH=$(XREFPATH) $(RUNZOEM) html $(CURDIR)/test/xref/xref-$*.azm xref-$*.html

$(OUT)/doc/stamp.year: mac/doc/stamp.year | $(OUT)
	@mkdir -p $(OUT)/doc
	cp mac/doc/stamp.* $(OUT)/doc/

$(OUT)/doc/%.7: mac/doc/%.azm mac/doc/aephea2.shared $(MACROS) $(OUT)/doc/stamp.year
	cd $(OUT)/doc && ZOEMSEARCHPATH=$(DOCPATH) $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(OUT)/doc/%.html: mac/doc/%.azm mac/doc/aephea2.shared $(MACROS) $(OUT)/doc/stamp.year
	cd $(OUT)/doc && ZOEMSEARCHPATH=$(DOCPATH) $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(OUT)/test/%.7: test/%.azm $(STAMP) $(MACROS) | $(OUT)
	@mkdir -p $(OUT)/test
	cd $(OUT)/test && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(OUT)/test/%.html: test/%.azm $(STAMP) $(MACROS) | $(OUT)
	@mkdir -p $(OUT)/test
	cd $(OUT)/test && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(OUT)/test/pluk.css: $(STYLE) | $(OUT)
	@mkdir -p $(OUT)/test
	cp $< $@

# Old against new macros, out of tree, into out/oldnew/<label>/{old,new}, with a
# summary in out/oldnew/<label>/report (item 2 of docstep2; tools/oldnew.sh). SRC:
# the documents' directory; NAMES: their base names; DEVICES: "roff html" (the
# default, manual pages) or html (documents without a man page, simpledocument's).
DEVICES  = roff html

oldnew:
	@if [ -z "$(SRC)" ] || [ -z "$(NAMES)" ]; then \
	  echo 'usage: make oldnew SRC=<dir> NAMES="<name> .." [DEVICES=html]' >&2; exit 2; fi
	DEVICES="$(DEVICES)" sh tools/oldnew.sh $(SRC) $(NAMES)

clean:
	rm -rf $(OUT)
