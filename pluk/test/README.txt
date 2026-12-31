pluk/test: the test suite
=========================

Everything is run from pluk/ (the directory above this one) through make, which builds
pluk first:

  make test        all tests: invocations, documentation examples, manual references
  make docupdate   rewrite the output shown in the documents for examples that no
                   longer match


Invocation tests
----------------
Each invocation in Makefile writes o.<name>.test, compared with the stored o.<name>.ref.
After a deliberate change in output, check the difference and accept it:

  cd test && make accept T='name1 name2'      (copies o.<name>.test to o.<name>.ref)


Documentation examples
----------------------
The ```console examples in README.md, doc/md/*.md and doc/pluk-manual.md are run and
their output compared (doccheck.py). doc/md/*.md is generated from the zoem sources in
doc/src/ (doc/Makefile) and committed, so that make test needs no zoem;
doc/pluk-manual.md is frozen (plan/doc-restructure.txt). To change an
example in README.md:

  1. edit the command in README.md;
  2. make docupdate                (in pluk/)
  3. git diff ../README.md         review the rewritten output;
  4. make test.

In a manual page: edit the command in doc/src/parts/<page>.azm, then in doc/: make update
(the output rewritten in the parts), make (doc/md/<page>.md regenerated); review with git
diff, then make test here. This needs zoem.

docupdate does not rewrite a 'pluk:' (stderr) line that no longer matches; it reports
it, and you fix it by hand.

Running doccheck.py by hand is rarely needed. If you do, from pluk/test:

  python3 doccheck.py ../target/release/pluk --in ../../doc/data ../../doc/md/pluk.md
  python3 doccheck.py ../target/release/pluk --copy ../../doc/data ../../README.md

The first argument is the pluk binary to test. --in runs the manual's examples in (a
copy of) the data directory, doc/data, where they name harvest.txt; --copy is for
README.md, whose examples say doc/data/harvest.txt. Be careful with --update outside
make: a wrong binary or a wrong --in or --copy gives wrong output, and that output is
then written into the document.


Scripts
-------
  doccheck.py   run the console examples of documents (also checks links, section refs)
  docalign.py   align the example output in columns (used by doccheck.py --update)
  opscheck.py   operator reference of the manual against pluk --list-ops-tsv
  optcheck.py   option reference of the manual against pluk --help
  filtcheck.py  the filter operators in FILTERS of doc/md/pluk.md against pluk
  mkdata.py     write a large random TAB-separated test file
  mkbam.py      write the hand-made BAM test files (run once; the files are committed)

Each script prints its usage when run without arguments.
