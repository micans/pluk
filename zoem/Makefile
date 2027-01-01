# The working copy of the next aephea release (aephea2, pud2 in mac/; plan/docstep2.txt)
# and its tests. They need zoem, groff, tidy and python3, not pluk (docstep5 item 2).
# The pluk manual written with these macros is in ../doc.
#
#   make smoke   test/*.azm as man pages through groff (no warnings allowed), as HTML
#                through tidy (no errors or warnings allowed) and the link check, and
#                as Markdown (zoem must run without errors); the references between
#                man pages (test/xref); simpledocument (test/simpledoc, HTML only);
#                the documentation of aephea2/pud2 (mac/doc), with the web index
#   make webindex  mac/doc/webindex.azm (contrib2/leftcolumn.css) as out/doc/webindex.html
#   make csstest   test/csstest.azm as out/test/csstest.html: edit test/csstest.css to
#                try css added to the style of a page
#   make oldnew  documents of another distribution built with the old macros (pud,
#                aephea) and the new (pud2, aephea2), out of tree, and compared
#                (tools/oldnew.sh; docstep2 item 2); e.g.
#                make oldnew SRC=../mcl/mcl-22-282/doc NAMES="mcl mcxio"
#   make clean   remove out/

ZOEM     = zoem
PYTHON   = python3
OUT      = out

# mac/ only: our copy of the aephea macros shadows the installed aephea (decision 1).
export ZOEMSEARCHPATH := $(CURDIR)/mac
export ZOEM

MACROS   = $(wildcard mac/*/*.zmm) $(wildcard mac/*/*.css)
STYLE    = mac/aephea2/base.css

.PHONY: smoke xref simpledoc webindex csstest oldnew clean

# A failed zoem run (e.g. a reference to an unknown id) leaves its output file; make
# must not take that for up to date.
.DELETE_ON_ERROR:

$(OUT):
	mkdir -p $@

# zoem writes its auxiliary files (<name>.<device>.zmt, .zmr) in its working
# directory; runzoem.sh reruns it until they are stable. htmllinks.py: the relative
# links of HTML pages resolve to files and ids. (Copies of the pluk manual's tools in
# ../doc/tools, docstep5 item 2.)
RUNZOEM  = sh $(CURDIR)/tools/runzoem.sh
LINKS    = $(PYTHON) -I tools/htmllinks.py

# Smoke test of the macros: test/*.azm as man pages, through groff with all warnings
# and the terminal device (-Tutf8; the default device ps has a font C, so that
# \fC passes there but not in man). The test pages link base.css, copied beside them.
SMOKE     = $(patsubst test/%.azm,$(OUT)/test/%.7,$(wildcard test/*.azm))
SMOKEHTML = $(SMOKE:.7=.html)
SMOKEMD   = $(SMOKE:.7=.md)

# The documentation of aephea2/pud2 (docstep2 item 5): mac/doc/<page>.azm, built out
# of tree in out/doc/, with mac/doc on the search path (aephea2.shared) and its stamp
# files copied there (aephea2.shared inserts them from the working directory).
DOC2     = aephea2-base aephea2-ref aephea2-simpledocument pud2 pud2-man pud2-faq \
           buzzz
DOC2MAN  = $(DOC2:%=$(OUT)/doc/%.7)
DOC2HTML = $(DOC2:%=$(OUT)/doc/%.html)
DOCPATH  = $(ZOEMSEARCHPATH):$(CURDIR)/mac/doc

# The HTML checks take every page in out/test/, including the further pages of a
# split document. The pages of out/doc/ get groff and tidy, not the link check: they
# link to sibling pages of the old documentation and to aephea's web site (webindex),
# which are not built here.
smoke: $(SMOKE) $(SMOKEHTML) $(SMOKEMD) $(OUT)/test/base.css $(DOC2MAN) $(DOC2HTML) xref simpledoc webindex
	@for f in $(SMOKE) $(DOC2MAN) $(XREFMAN); do \
	  w=$$(groff -t -ww -z -Tutf8 -man $$f 2>&1); \
	  if [ -n "$$w" ]; then echo "$$f: $$w"; exit 1; fi; \
	done; echo "smoke: groff clean ($(words $(SMOKE) $(DOC2MAN) $(XREFMAN)) page(s))"
	@n=0; for f in $(OUT)/test/*.html $(DOC2HTML) $(XREFHTML) $(SDHTML) $(WEBINDEX); do \
	  tidy -q -e $$f || exit 1; n=$$((n + 1)); \
	done; echo "smoke: tidy clean ($$n page(s))"
	@$(LINKS) $(OUT)/test/*.html && echo "smoke: links resolve"
	@$(LINKS) $(XREFHTML) && echo "smoke: xref links resolve"
	@$(LINKS) $(SDHTML) && echo "smoke: simpledocument links resolve"
	@echo "smoke: Markdown made ($(words $(SMOKEMD) $(XREF)/xref-all.md) page(s))"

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

xref: $(XREFMAN) $(XREFHTML) $(XREF)/xref-all.md $(XREF)/base.css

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

$(XREF)/base.css: $(STYLE) | $(OUT)
	@mkdir -p $(XREF)
	cp $< $@

# simpledocument (HTML only): test/simpledoc/*.azm into out/test/simpledoc/; the
# stylesheet is embedded.
SD       = $(OUT)/test/simpledoc
SDHTML   = $(patsubst test/simpledoc/%.azm,$(SD)/%.html,$(wildcard test/simpledoc/*.azm))

simpledoc: $(SDHTML)

$(SD)/%.html: test/simpledoc/%.azm $(MACROS) | $(OUT)
	@mkdir -p $(SD)
	cd $(SD) && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

# aephea's web index (simpledocument, HTML only; docstep5 item 3), styled by
# contrib2/leftcolumn.css. It calls \system{date}: zoem runs with -allow date.
WEBINDEX = $(OUT)/doc/webindex.html

webindex: $(WEBINDEX)

$(WEBINDEX): mac/doc/webindex.azm mac/doc/aephea2.shared $(MACROS) $(OUT)/doc/stamp.year
	cd $(OUT)/doc && ZOEMSEARCHPATH=$(DOCPATH) ZOEMFLAGS='-allow date' $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(OUT)/doc/stamp.year: mac/doc/stamp.year | $(OUT)
	@mkdir -p $(OUT)/doc
	cp mac/doc/stamp.* $(OUT)/doc/

$(OUT)/doc/%.7: mac/doc/%.azm mac/doc/aephea2.shared $(MACROS) $(OUT)/doc/stamp.year
	cd $(OUT)/doc && ZOEMSEARCHPATH=$(DOCPATH) $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(OUT)/doc/%.html: mac/doc/%.azm mac/doc/aephea2.shared $(MACROS) $(OUT)/doc/stamp.year
	cd $(OUT)/doc && ZOEMSEARCHPATH=$(DOCPATH) $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(OUT)/test/%.7: test/%.azm $(MACROS) | $(OUT)
	@mkdir -p $(OUT)/test
	cd $(OUT)/test && $(RUNZOEM) roff $(CURDIR)/$< $(notdir $@)

$(OUT)/test/%.html: test/%.azm $(MACROS) | $(OUT)
	@mkdir -p $(OUT)/test
	cd $(OUT)/test && $(RUNZOEM) html $(CURDIR)/$< $(notdir $@)

$(OUT)/test/%.md: test/%.azm $(MACROS) | $(OUT)
	@mkdir -p $(OUT)/test
	cd $(OUT)/test && $(RUNZOEM) md $(CURDIR)/$< $(notdir $@)

$(OUT)/test/base.css: $(STYLE) | $(OUT)
	@mkdir -p $(OUT)/test
	cp $< $@

# csstest adds test/csstest.css, a file to experiment with, to the style of its page
# (css_append). zoem reads it from its working directory.
csstest: $(OUT)/test/csstest.html $(OUT)/test/base.css

$(OUT)/test/csstest.7 $(OUT)/test/csstest.html $(OUT)/test/csstest.md: $(OUT)/test/csstest.css

$(OUT)/test/csstest.css: test/csstest.css | $(OUT)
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
