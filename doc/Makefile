# The pluk documentation, written in zoem with the aephea2/pud2 macros
# (zoem/plan/docstep3.txt, docstep4.txt). Sources in src/; zoem works in build/.
#
#   make         pluk-manual.md, the all-in-one manual in Markdown (committed, so that
#                pluk's make test needs no zoem); html/, the six HTML pages with the
#                stylesheet beside them and the data files in html/data; man/, man1/pluk.1 and
#                man7/pluk-*.7 (man -M doc/man pluk-sam)
#   make check   lint the sources for Markdown (tools/azmlint.py), the man pages
#                through groff and mandoc, the HTML pages through tidy and their links
#                (tools/htmllinks.py); on pluk-manual.md: the console examples, the
#                operator and option references against pluk (pluk/test's doccheck.py,
#                opscheck.py, optcheck.py --strict, as pluk's make test runs them)
#   make update  write the actual output of failing examples back into the parts
#                (tools/azmupdate.py); then make
#   make clean   remove build/, html/ and man/ (not pluk-manual.md)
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

# The manual (docstep3 decisions 2 and 6): five man pages, each a wrapper
# src/<page>.azm around its text src/parts/<page>.azm, and the all-in-one
# src/pluk-manual.azm, which inputs every part. The all-in-one is made first, in all
# three devices: the wrappers load its reference table for their device
# (pluk-manual.<device>.zmr), for references to the other pages. Its Markdown is
# pluk-manual.md, its HTML the all-in-one web page; its roff output only feeds the
# table.
PAGES    = pluk.1 pluk-sam.7 pluk-pick.7 pluk-options.7 pluk-ops.7
NAMES    = $(basename $(PAGES))
PARTS    = $(NAMES:%=src/parts/%.azm)
MANUAL   = $(BUILD)/pluk-manual
MACROS   = $(wildcard $(MACDIR)/*/*.zmm) src/pluk.zmm
STAMP    = $(BUILD)/stamp.version

# The operator table of pluk (docstep3 item 3): the signatures of \op (pluk.zmm),
# generated from the pluk binary at build time, remade when pluk is.
OPS      = $(BUILD)/ops.zmm

DATA     = $(wildcard data/*)
MD       = pluk-manual.md
HTML     = $(NAMES:%=html/%.html) html/pluk-manual.html
MAN      = $(foreach p,$(PAGES),man/man$(subst .,,$(suffix $(p)))/$(p))

.PHONY: all check update clean FORCE

# A failed zoem run (e.g. a reference to an unknown id) leaves its output file; make
# must not take that for up to date.
.DELETE_ON_ERROR:

# The outputs in build/ are copied to their places; make must not remove them as
# intermediate files.
.SECONDARY:

all: $(MD) $(HTML) html/pluk.css $(DATA:%=html/%) $(MAN)

# The version, from pluk's Cargo.toml. Rewritten only when it changes, so that the
# outputs are not rebuilt for nothing.
$(STAMP): FORCE | $(BUILD)
	@v=$$(sed -n 's/^version *= *"\(.*\)"/\1/p' $(CARGO) | head -n 1); \
	if [ -z "$$v" ]; then echo "no version in $(CARGO)" >&2; exit 1; fi; \
	if [ "$$(cat $@ 2>/dev/null)" != "$$v" ]; then echo "$$v" > $@; echo "version $$v"; fi

$(BUILD) html html/data man/man1 man/man7:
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

$(MANUAL).html: src/pluk-manual.azm $(DEPS)
	cd $(BUILD) && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(MANUAL).md: src/pluk-manual.azm $(DEPS)
	cd $(BUILD) && $(RUNZOEM) md $(CURDIR)/$< $(notdir $@)

# The man pages, after the all-in-one of their device.
$(BUILD)/%.1: src/%.azm $(DEPS) $(MANUAL).7
	cd $(BUILD) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(BUILD)/%.7: src/%.azm $(DEPS) $(MANUAL).7
	cd $(BUILD) && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(BUILD)/%.html: src/%.azm $(DEPS) $(MANUAL).html
	cd $(BUILD) && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

# The outputs, from build/ to their places.
$(MD): $(MANUAL).md
	cp $< $@

html/%.html: $(BUILD)/%.html | html
	cp $< $@

html/pluk.css: src/pluk.css | html
	cp $< $@

$(DATA:%=html/%): html/%: % | html/data
	cp -p $< $@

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
	$(PYTHON) -B $(CHECKS)/optcheck.py --strict $(PLUK) $(MD)

# The expected output of failing examples rewritten in the parts from pluk's actual
# output. azmupdate.py pairs the examples of pluk-manual.md with those of the parts,
# taken in the order of pluk-manual.azm (PARTS). pluk-manual.md is remade first, so
# that it matches the parts; then make again for the outputs.
update: $(MD)
	$(PYTHON) -B tools/azmupdate.py $(PLUK) --in data $(MD) $(PARTS)

clean:
	rm -rf $(BUILD) html man
