# The pluk documentation in zoem/aephea format (plan/docstep1.txt, docstep3.txt).
#
#   make         all outputs in out/: the all-in-one manual (Markdown, HTML, roff),
#                then the five man pages and their HTML pages
#   make check   lint the sources for Markdown (tools/azmlint.py), check the links of
#                the HTML pages; on the manual's Markdown: run the console examples
#                (tools/doccheck.py), the operator and option references against
#                pluk (tools/opscheck.py, tools/optcheck.py --strict)
#   make update  write the actual output of failing examples back into the parts
#                (tools/azmupdate.py)
#   make smoke   test/*.azm as man pages through groff (no warnings allowed) and as
#                HTML through tidy (no errors or warnings allowed)
#   make oldnew  documents of another distribution built with the old macros (pud,
#                aephea) and the new (pud2, aephea2), out of tree, and compared
#                (tools/oldnew.sh; docstep2 item 2); e.g.
#                make oldnew SRC=../mcl/mcl-22-282/doc NAMES="mcl mcxio"
#   make roundtrip  the generated Markdown against doc/PLUK-MANUAL.md, word by word
#                (tools/mdcompare.py; docstep3 item 5): the differences left are the
#                intended ones, listed in plan/docstep3-notes.txt
#   make clean   remove out/

ZOEM     = zoem
PYTHON   = python3
PLUK     = ../pluk/target/release/pluk
CARGO    = ../pluk/Cargo.toml
DATA     = ../doc
OUT      = out

# mac/ first: our copy of the aephea macros shadows the installed aephea (decision 1);
# azm/ for the shared pluk macros (pluk.zmm); out/ for the version stamp.
export ZOEMSEARCHPATH := $(CURDIR)/mac:$(CURDIR)/azm:$(CURDIR)/$(OUT)
export ZOEM

# The manual (docstep3 decisions 2 and 6): five man pages, each a wrapper
# azm/<page>.azm around its text azm/parts/<page>.azm, and the all-in-one
# azm/pluk-manual.azm, which inputs every part. The all-in-one is made first, in all
# three devices: the wrappers load its reference table for their device
# (pluk-manual.<device>.zmr), for references to the other pages. Its Markdown is the
# manual of the repository (doc/PLUK-MANUAL.md, docstep4), its HTML the all-in-one
# web page; its roff output only feeds the table.
PAGES    = pluk.1 pluk-sam.7 pluk-pick.7 pluk-options.7 pluk-ops.7
MANUAL   = $(OUT)/pluk-manual
PARTS    = $(patsubst %,azm/parts/%.azm,$(basename $(PAGES)))

MAN      = $(PAGES:%=$(OUT)/%)
HTML     = $(addprefix $(OUT)/,$(addsuffix .html,$(basename $(PAGES)))) $(MANUAL).html
MD       = $(MANUAL).md
MACROS   = $(wildcard mac/*/*.zmm) azm/pluk.zmm
STAMP    = $(OUT)/stamp.version
CSS      = $(OUT)/pluk.css

# The operator table of pluk (docstep3 item 3): the signatures of \op (pluk.zmm),
# generated from the pluk binary at build time (the user), remade when pluk is.
OPS      = $(OUT)/ops.zmm

.PHONY: all check smoke xref update oldnew roundtrip clean data FORCE

# A failed zoem run (e.g. a reference to an unknown id, item 9) leaves its output
# file; make must not take that for up to date.
.DELETE_ON_ERROR:

all: data $(STAMP) $(CSS) $(MANUAL).7 $(MD) $(MAN) $(HTML)

# The version, from pluk's Cargo.toml (decision 9). Rewritten only when it changes, so
# that the outputs are not rebuilt for nothing.
$(STAMP): FORCE | $(OUT)
	@v=$$(sed -n 's/^version *= *"\(.*\)"/\1/p' $(CARGO) | head -n 1); \
	if [ -z "$$v" ]; then echo "no version in $(CARGO)" >&2; exit 1; fi; \
	if [ "$$(cat $@ 2>/dev/null)" != "$$v" ]; then echo "$$v" > $@; echo "version $$v"; fi

# The data files the examples use, beside the documents (decisions 3 and 8).
data: | $(OUT)
	@find $(DATA) -maxdepth 1 -type f ! -name '*.md' -exec cp -p {} $(OUT)/ \;

$(OUT):
	mkdir -p $@

# The stylesheet the HTML pages link to (item 4), shipped beside them: aephea2's
# (docstep2 item 4), under the name the pages link to.
STYLE    = mac/aephea2/base.css

$(CSS): $(STYLE) | $(OUT)
	cp $< $@

# zoem runs in out/, where it writes its auxiliary files (<name>.<device>.zmt, the table
# of contents, and .zmr, the references) for the next run to read; tools/runzoem.sh
# reruns it until they are stable.
RUNZOEM  = sh $(CURDIR)/tools/runzoem.sh

DEPS     = $(PARTS) $(STAMP) $(MACROS) $(OPS)

# The all-in-one first (explicit rules: they take precedence over the patterns).
$(MANUAL).7: azm/pluk-manual.azm $(DEPS)
	cd $(OUT) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(MANUAL).html: azm/pluk-manual.azm $(DEPS)
	cd $(OUT) && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(MANUAL).md: azm/pluk-manual.azm $(DEPS)
	cd $(OUT) && $(RUNZOEM) md $(CURDIR)/$< $(notdir $@)

# The man pages, after the all-in-one of their device.
$(OUT)/%.1: azm/%.azm $(DEPS) $(MANUAL).7
	cd $(OUT) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(OUT)/%.7: azm/%.azm $(DEPS) $(MANUAL).7
	cd $(OUT) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(OUT)/%.html: azm/%.azm $(DEPS) $(MANUAL).html
	cd $(OUT) && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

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
# split document (item 9); the data files are copied there for the links to them.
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
	@find $(DATA) -maxdepth 1 -type f ! -name '*.md' -exec cp -p {} $(OUT)/test/ \;
	@$(PYTHON) tools/htmllinks.py $(OUT)/test/*.html && echo "smoke: links resolve"
	@cp $(STYLE) $(XREF)/pluk.css
	@$(PYTHON) tools/htmllinks.py $(XREFHTML) && echo "smoke: xref links resolve"
	@o=$$($(PYTHON) tools/opscheck.py $(PLUK) $(OPTESTMD)); \
	  echo "$$o" | grep -q '^--- operator reference' || { echo "$$o"; exit 1; }; \
	  if echo "$$o" | grep -e 'signature of' -e 'is not a pluk operator'; then exit 1; fi; \
	  echo "smoke: operator entries as opscheck reads them"
	@$(PYTHON) tools/doccheck.py $(PLUK) $(OPTESTMD)

# The operator table (OPS, defined above).
$(OPS): $(PLUK) tools/mkops.py | $(OUT)
	$(PLUK) --list-ops-tsv < /dev/null | $(PYTHON) -I tools/mkops.py > $@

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

# azmlint.py: prose lines of the sources that would start Markdown syntax (item 6).
# htmllinks.py: the relative links of all pages, those of split documents included,
# resolve to files and ids (items 8 and 9, decision 8).
check: all
	$(PYTHON) tools/azmlint.py $(PARTS)
	@for f in $(MAN); do \
	  w=$$(groff -t -ww -z -Tutf8 -man $$f 2>&1); \
	  if [ -n "$$w" ]; then echo "$$f: $$w"; exit 1; fi; \
	done; echo "check: groff clean ($(words $(MAN)) man pages)"
	@for f in $(HTML); do tidy -q -e $$f || exit 1; done; \
	  echo "check: tidy clean ($(words $(HTML)) pages)"
	$(PYTHON) tools/htmllinks.py $(HTML)
	$(PYTHON) tools/doccheck.py $(PLUK) $(MD)
	$(PYTHON) tools/opscheck.py $(PLUK) $(MD)
	$(PYTHON) tools/optcheck.py --strict $(PLUK) $(MD)

# The round trip of the conversion (docstep3 item 5): PLUK-MANUAL.md is the
# Markdown manual before the conversion, until the generated one replaces it
# (docstep4). Differences are listed, not an error.
roundtrip: $(MD)
	-$(PYTHON) tools/mdcompare.py $(DATA)/PLUK-MANUAL.md $(MD)

# The update step (docstep1 item 7): the expected output of failing examples
# rewritten in the .azm sources from pluk's actual output. azmupdate.py pairs the
# examples of the manual's Markdown with those of the parts, taken in the order of
# pluk-manual.azm (PARTS; docstep3 item 6). The Markdown is remade first, so that it
# matches the parts; then make again for the outputs.
update: $(MD)
	$(PYTHON) tools/azmupdate.py $(PLUK) $(MD) $(PARTS)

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
