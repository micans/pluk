# The pluk documentation, written in zoem with the aephea2/pud2 macros
# (zoem/plan/docstep3.txt, docstep4.txt). Sources in src/; zoem works in build/.
#
#   make         html/, the HTML pages with the stylesheet beside them and the
#                data files in html/data; man/, man1/pluk.1 and man7/pluk-*.7
#                (man -M doc/man pluk-sam); md/, the pages in Markdown (committed)
#   make check   lint the sources for Markdown (tools/azmlint.py), the man pages
#                through groff and mandoc, the HTML pages through tidy and their links
#                (tools/htmllinks.py), the console examples and links of md/
#                (doccheck.py), the operator tables (opscheck.py), the option
#                reference (optcheck.py) and the filters (filtcheck.py)
#                against pluk
#   make update  rewrite the output of failing examples in src/parts; then run make
#   make clean   remove build/, html/ and man/ (not md/)
#
# The all-in-one pluk-manual.azm is made for its reference tables only
# (plan/doc-restructure.txt).
# md/<page>.md is committed, so that pluk's make test runs the examples of the pages
# without zoem: run make here after editing a source, and commit md/ with it.
#
# The data files the examples use are in data/ (docstep4 item 1b), copied into
# html/data/; the documents link to data/<file>. The examples run in data/ and name the
# files without it (pluk/test's doccheck.py --in data).

ZOEM     = zoem
PYTHON   = python3
PLUK     = ../pluk/target/release/pluk
CARGO    = ../pluk/Cargo.toml
CHECKS   = ../pluk/test
BUILD    = build

# The macros: aephea2 and pud2 from the working copy in zoem/mac until the aephea
# release (docstep4); they shadow an installed aephea.
MACDIR   = ../zoem/mac

# src/ for the shared pluk macros (pluk.zmm); build/ for the version stamp, the
# operator table and the reference tables of the all-in-one.
export ZOEMSEARCHPATH := $(abspath $(MACDIR)):$(CURDIR)/src:$(CURDIR)/$(BUILD)
export ZOEM

# The manual (docstep3 decisions 2 and 6): two man pages, each a wrapper
# src/<page>.azm around its text src/parts/<page>.azm, and the all-in-one
# src/pluk-manual.azm, which inputs every part. Kept in src/ but not built:
# pluk-ops.azm (its content is in the two pages now), pluk-pick.azm and
# parts/pluk-setaside.azm (the first pluk.azm). The all-in-one is made first, in html and roff: the
# wrappers load its reference table for their device (pluk-manual.<device>.zmr), for
# references to the other pages. It is not published (plan/doc-restructure.txt).
PAGES    = pluk.1 pluk-sam.7
PARTS    = src/parts/pluk.azm src/parts/pluk-sam.azm
MANUAL   = $(BUILD)/pluk-manual
MACROS   = $(wildcard $(MACDIR)/*/*.zmm) src/pluk.zmm
STAMP    = $(BUILD)/stamp.version
CSSSTAMP = $(BUILD)/stamp.css
CSS      = $(BUILD)/pluk.css

# The operator table of pluk (docstep3 item 3): the signatures of \op (pluk.zmm),
# generated from the pluk binary at build time, remade when pluk is.
OPS      = $(BUILD)/ops.zmm

DATA     = $(wildcard data/*)
HTML     = $(patsubst %,html/%.html,$(basename $(PAGES)))
# The pages in Markdown.
MDPAGES  = $(basename $(PAGES))
MD       = $(MDPAGES:%=md/%.md)
MAN      = $(foreach p,$(PAGES),man/man$(subst .,,$(suffix $(p)))/$(p))

.PHONY: all check update clean FORCE

# A failed zoem run (e.g. a reference to an unknown id) leaves its output file; make
# must not take that for up to date.
.DELETE_ON_ERROR:

# The outputs in build/ are copied to their places; make must not remove them as
# intermediate files.
.SECONDARY:

all: $(HTML) html/pluk.css $(DATA:%=html/%) $(MAN) $(MD)

# The version, from pluk's Cargo.toml. Rewritten only when it changes, so that the
# outputs are not rebuilt for nothing.
$(STAMP): FORCE | $(BUILD)
	@v=$$(sed -n 's/^version *= *"\(.*\)"/\1/p' $(CARGO) | head -n 1); \
	if [ -z "$$v" ]; then echo "no version in $(CARGO)" >&2; exit 1; fi; \
	if [ "$$(cat $@ 2>/dev/null)" != "$$v" ]; then echo "$$v" > $@; echo "version $$v"; fi

# The checksum of the stylesheet, for its link in the HTML pages (pluk.css?v=SUM,
# pluk.zmm's \pluk_css): a new stylesheet gets a new URL, so that browsers do not
# keep a cached copy. Remade, and the HTML with it, only when the stylesheet changes.
$(CSSSTAMP): $(CSS)
	cksum < $(CSS) | cut -d ' ' -f 1 > $@

# The stylesheet: aephea2's, then pluk's own rules.
$(CSS): $(MACDIR)/aephea2/base.css src/pluk.css | $(BUILD)
	cat $(MACDIR)/aephea2/base.css src/pluk.css > $@

$(BUILD) html html/data man/man1 man/man7 md:
	mkdir -p $@

$(OPS): $(PLUK) tools/mkops.py | $(BUILD)
	$(PLUK) --list-ops-tsv < /dev/null | $(PYTHON) -I tools/mkops.py > $@

# zoem runs in build/, where it writes its auxiliary files (<name>.<device>.zmt, the
# table of contents, and .zmr, the references) for the next run to read;
# tools/runzoem.sh reruns it until they are stable.
RUNZOEM  = sh $(CURDIR)/tools/runzoem.sh
DEPS     = $(PARTS) $(STAMP) $(MACROS) $(OPS)

# The all-in-one first (explicit rules: they take precedence over the patterns).
$(MANUAL).7: src/pluk-manual.azm $(DEPS)
	cd $(BUILD) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(MANUAL).html: src/pluk-manual.azm $(DEPS) $(CSSSTAMP)
	cd $(BUILD) && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(MANUAL).md: src/pluk-manual.azm $(DEPS)
	cd $(BUILD) && $(RUNZOEM) md $(CURDIR)/$< $(notdir $@)

# The man pages, after the all-in-one of their device.
$(BUILD)/%.1: src/%.azm $(DEPS) $(MANUAL).7
	cd $(BUILD) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(BUILD)/%.7: src/%.azm $(DEPS) $(MANUAL).7
	cd $(BUILD) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(BUILD)/%.html: src/%.azm $(DEPS) $(CSSSTAMP) $(MANUAL).html
	cd $(BUILD) && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(BUILD)/%.md: src/%.azm $(DEPS) $(MANUAL).md
	cd $(BUILD) && $(RUNZOEM) md $(CURDIR)/$< $(notdir $@)

# The outputs, from build/ to their places.
html/%.html: $(BUILD)/%.html | html
	cp $< $@

html/pluk.css: $(CSS) | html
	cp $< $@

$(DATA:%=html/%): html/%: % | html/data
	cp -p $< $@

# tools/mditems.py puts the text of '\item \car{..}' on the line of its bullet.
md/%.md: $(BUILD)/%.md tools/mditems.py | md
	$(PYTHON) tools/mditems.py < $< > $@

man/man1/%.1: $(BUILD)/%.1 | man/man1
	cp $< $@

man/man7/%.7: $(BUILD)/%.7 | man/man7
	cp $< $@

# azmlint.py: prose lines of the sources that would start Markdown syntax.
# htmllinks.py: the relative links of the pages resolve to files and ids.
# mandoc (the man of macOS and the BSDs; docstep4 item 3), if installed: lint at
# warning level, its 'skipping paragraph macro' left out (a break or space next to a
# heading or a blank line that mandoc drops; the output is right).
check: all
	$(PYTHON) tools/azmlint.py $(PARTS)
	@for f in $(MAN); do \
	  w=$$(groff -t -ww -z -Tutf8 -man $$f 2>&1); \
	  if [ -n "$$w" ]; then echo "$$f: $$w"; exit 1; fi; \
	done; echo "check: groff clean ($(words $(MAN)) man pages)"
	@if command -v mandoc >/dev/null; then \
	  for f in $(MAN); do \
	    w=$$(mandoc -T lint -W warning $$f 2>&1 | grep -v 'skipping paragraph macro'); \
	    if [ -n "$$w" ]; then echo "$$w"; exit 1; fi; \
	  done; echo "check: mandoc clean ($(words $(MAN)) man pages)"; \
	else echo "check: no mandoc, skipped"; fi
	@for f in $(HTML); do tidy -q -e $$f || exit 1; done; \
	  echo "check: tidy clean ($(words $(HTML)) pages)"
	$(PYTHON) tools/htmllinks.py $(HTML)
	$(PYTHON) -B $(CHECKS)/doccheck.py $(PLUK) --in data $(MD)
	$(PYTHON) -B $(CHECKS)/opscheck.py $(PLUK) $(MD)
	$(PYTHON) -B $(CHECKS)/optcheck.py --strict $(PLUK) md/pluk.md
	$(PYTHON) -B $(CHECKS)/filtcheck.py $(PLUK) md/pluk.md

# The expected output of failing examples rewritten in the parts from pluk's actual
# output (tools/azmupdate.py), page by page: each page's Markdown is paired with its own
# part. Run make afterwards, to remake the pages. A 'pluk:' line that no longer matches
# is reported, to be fixed by hand.
update: $(MD)
	@s=0; for p in $(MDPAGES); do \
	  $(PYTHON) -B tools/azmupdate.py $(PLUK) --in data md/$$p.md src/parts/$$p.azm || s=1; \
	done; exit $$s

clean:
	rm -rf $(BUILD) html man
