# Introduction to pluk

| **In a nutshell** |
| :--- |
| `pluk` is akin to a **column-name** and **column-type aware** `grep` married with `cut` and `sed`, firmly in the family of Unix text streaming/filter tools. |
| Using column names as variables `pluk` filters rows, updates and computes new columns or constructs formatted output from the rows. |
| The `pluk` domain specific language (DSL) is command-line only and designed for brevity and expressiveness. |
| Reduce simple Python or R programs involving transformation of tabular data to short, scriptless command lines that parse only the columns they use, in minimal memory. |
| Convert brittle and opaque `awk` command lines to robust and readable `pluk` invocations. |

Everything is specified on the command line.
The DSL naturally types and reads from left to right, using a stack-based syntax for new columns.
The syntax is idiosyncratic but simple and effective, or possibly simple and effective but idiosyncratic.
In most cases no quoting is needed as `pluk` syntax avoids white space and sparingly uses a few select
characters that have no meaning to the shell.


## Command line interface

These examples illustrate the interface, omitting output. See [a quick tour below](#a-quick-tour) for fully worked examples.
Files for all examples are in [directory doc/data](doc/data).

Select columns in various ways.
```
   pluk -Ah     < data.txt      # all columns, drop headers
   pluk -k 2 3  < data.txt      # columns 2 and 3 from input without headers
   pluk foo bar < data.txt      # columns foo and bar, with headers
```

Filter rows on columns `bar` (greater than ten) and `zut` (value 'done', column `zut` not output).
```
   pluk foo bar @bar/gt/10 @zut=done < data.txt
```

Join the table in file `annot.txt` on the values in input column `foo`, output joined columns `annot1` and `annot2`.
```
   pluk --join^foo=annot.txt foo annot1 annot2     < data.txt
```

Compute new column `ratio` and select rows by its value.
```
   pluk bar tim ratio::bar:tim,div @ratio/gt/1.0   < data.txt
```

Compute new value `ratio` without outputting it, select rows by its value (use `:=` rather than `::`).
```
   pluk bar tim ratio:=bar:tim,div @ratio/gt/1.0   < data.txt
```

Use a dictionary for membership test.
```
   pluk --kdict-SET=list.txt foo bar @zut~isin~SET < data.txt
```


## Execution model

`pluk`'s execution model is simple and useful as a mental map.

- **Setup:** set modalities and load lookup sets, maps, and annotation tables into memory.
- **Header:** read the header row (unless in headerless mode) to obtain column names.
- **Stream (line by line):**
  - join annotation onto the input row.
  - run pre-filters (`@@`) and pre-assertions on input and joined values.
  - run compute expressions (`::` / `:=`) to create or update values.
  - run post-filters (`@`) and post-assertions on all availabe values (input, joined, computed).
  - emit output (to stdout or demuxed files) or increment row count.
- **Summary:** print diagnostic tallies to `stderr` (such as `NA` events or join misses, if any).


## Where pluk fits

| Compared&nbsp;to | Why pluk |
| --- | --- |
| `awk` | Column names, type inference, and table joins without brittle `$1 $2` indexing and quote headaches. |
| `mlr` (miller) | Much terser, quote-free command lines for everyday filtering and column math, and parses only the columns it needs. |
| `xsv` / `qsv` | Goes beyond fast CSV slicing and summary stats to offer an inline stack language for computed columns, dictionary mapping, and row assertions. |
| `bioawk` | Upgrades awk's bioinformatics convenience variables with full column-name awareness, type safety, and built-in alignment operators. |
| `samtools` | Ideal for short-reference workflows (amplicons, plasmids, transgenes), trail/mismatch/indel quantification, alignments and excised alignments. |

See the [Miller (`mlr`) comparison](#miller-mlr-comparison) below for how `pluk` compares to `mlr`, including a speed and memory benchmark.


## Features

`pluk` distinguishes strings, integers and floats, infers types from operators and filters, and issues appropriate conversions
and warnings as necessary.  Errors propagate to `NA` and are summarised in diagnostic messages.
It processes the input line by line and **munches through large data fast using almost no memory**.
Only the columns referenced on the command line are parsed; all others are passed through
untouched (100k × 90 table: 0.03 s / 5 MB vs. mlr's 2.39 s / 366 MB, [see below](#speed-and-memory)).
In addition to the above `pluk` supports

-  filters and assertions over input data and output data
-  joining annotation tables onto the input data, considered part of the input data
-  in-place editing of columns
-  tables without headers, including ragged data
-  SAM/BAM input with compute operators to extract alignment information
-  splitting a table into files
-  a large set of data operations and further conveniences


## Install

Cargo install coming soon. For now,
```sh
git clone https://github.com/micans/pluk && cd pluk
cargo build --release     # the program: target/release/pluk
make test                 # build, unit tests, the test suite, the manual's examples
make test-int128          # the same with 128-bit integers; binary target/release/pluk7
```

On MacOS I've used brew for installing rust:
```sh
brew install rustup-init
rustup-init
rustup update stable
```

On Linux I've used the scary `curl`-pipe-to-`sh` command line that seems the installation
advice front, right and center everywhere. It does lead to a lingering feeling of queasiness.


## A quick tour

This table is in file [`doc/data/harvest.txt`](doc/data/harvest.txt). The
examples run from the top of the repository, with pluk found in PATH:

```text
picker  fruit   tree  kg    bruised  ripeness
Annie   apple   A12   14.5  2        0.92
Bert    pear    P03   9.0   0        0.75
Chen    apple   A07   22.1  5        0.88
Dora    plum    U11   6.4   11       0.99
Eamon   cherry  C02   3.2   0        0.61
Fenna   apple   A12   18.0  1        0.95
Gus     pear    P08   12.7  3        0.80
Hilde   plum    U02   7.9   0        0.70
```

**Pick columns by name**, in the order specified.

```console
$ pluk picker kg < doc/data/harvest.txt
picker  kg
Annie   14.5
Bert    9.0
...
```

**Specify rows to keep.** Filters start with `@`. Below selects apple rows with a weight minimum.

```console
$ pluk -A @fruit=apple @kg/gt/15 < doc/data/harvest.txt
picker  fruit   tree  kg    bruised  ripeness
Chen    apple   A07   22.1  5        0.88
Fenna   apple   A12   18.0  1        0.95
```

```console
$ pluk -c @fruit=apple < doc/data/harvest.txt
3
```

**Make new columns.** A compute is `NAME::` followed by a small stack program: `:` pushes a
column, `^` a constant, `,` applies an operator. Here, pounds (to one decimal) and
bruises per kilo (to two decimals). No quotes are needed: `:` `^` `,` `@` and `/` are not special to
the shell. An argument with `*`, `?`, `[`, `\`, `(`, `$` or a space does need them.

```console
$ pluk picker kg lb::kg^2.20462,mul^1,dd bpk::bruised:kg,div^2,dd < doc/data/harvest.txt
picker  kg    lb    bpk
Annie   14.5  32.0  0.14
Bert    9.0   19.8  0.00
Chen    22.1  48.7  0.23
...
```

**Look things up.** A dictionary (in the file `doc/data/prices.txt`), and the revenue per row:

```console
$ pluk --fd-PRICE=doc/data/prices.txt picker fruit kg 'eur::fruit^PRICE,map:kg,mul^2,dd' < doc/data/harvest.txt
picker  fruit  kg    eur
Annie   apple  14.5  30.45
Bert    pear   9.0   22.50
...
```

**Join a table**: its columns are appended to each row, looked up by key. A failed look-up yields NA.

```console
$ pluk --join^tree=doc/data/trees.txt picker tree planted row < doc/data/harvest.txt
picker  tree  planted  row
Annie   A12   2009     1
Bert    P03   2011     2
...
Hilde   U02   NA       NA
```

**Edit in place**, `sed`-style but per column (`-i`; `__` is the column being changed).

```console
$ pluk -i -A fruit::__,uc picker::__^e^3,edg < doc/data/harvest.txt
picker  fruit  tree  kg    bruised  ripeness
Anni3   APPLE  A12   14.5  2        0.92
B3rt    PEAR   P03   9.0   0        0.75
Ch3n    APPLE  A07   22.1  5        0.88
...
```

**Leave column names out**, by name or by pattern (`+` starts a regular expression that must
match the whole name).

```console
$ pluk -x tree '+r.*' < doc/data/harvest.txt
picker  fruit   kg    bruised
Annie   apple   14.5  2
...
```

**Sort the harvest into crates**: one file per fruit, each with the header (`-q` silences the tally pluk writes to stderr).

```console
$ mkdir crates
$ pluk -q --demux=fruitfile --demux-dir=crates -A fruitfile:=fruit^.txt < doc/data/harvest.txt
$ ls crates
apple.txt
cherry.txt
pear.txt
plum.txt
```

**Validate the data.** An assertion, if failed, stops the run. Eamon's cherries
fail the ripeness threshold.

```console
$ pluk -A @assert@ripeness/ge/0.65 < doc/data/harvest.txt
picker  fruit   tree  kg    bruised  ripeness
Annie   apple   A12   14.5  2        0.92
...
Dora    plum    U11   6.4   11       0.99
pluk: assertion @assert@ripeness/ge/0.65 failed: column ripeness value [0.61] at line 6
```

`pluk -l` lists the operators by category (184 of them, and 34 filter operators), and
`pluk -l TERM` finds them by name.


## Miller (mlr) comparison

Excluding `pluk`'s SAM/BAM support, `mlr` (Miller) is its closest peer. While `mlr` is a far broader, general-purpose data
engine, `pluk` targets a narrower tabular streaming niche where concise syntax and lazy column evaluation give it distinct
advantages. First, by focusing on everyday tabular transformations rather than general-purpose relational or nested formats, its
implicit data model eliminates boilerplate. Second, `pluk` only parses the columns it needs—pass-through columns are
copied directly from the input without parsing, and unreferenced columns are never touched at all.

### Brevity

Computing a new column and filtering on two others in `mlr` vs. `pluk`:
```
mlr --tsv put '$lb = $kg * 2.20462' then filter '$fruit == "apple" && $kg > 15' then cut -f picker,lb harvest.txt

pluk picker lb::kg^2.20462,mul @fruit=apple @kg/gt/15 < harvest.txt
```

Joining tables onto the input:
```
# miller (inner join, filter, compute, select)
mlr --tsv join -j tree -f trees.txt then filter '$planted > 2010'   \
  then put '$yield = $kg / $expected' then cut -f picker,yield harvest.txt

# pluk (exact equivalent)
pluk --join-inner^tree=trees.txt picker yield::kg:expected,div      \
   @planted/gt/2010 < harvest.txt
```

For a straightforward inner join, miller requires chaining four separate subcommands (`join`, `filter`, `put`, and `cut`)
connected with `then`, alongside explicit `$` variable sigils and single-quoted expressions. `pluk` trades away `mlr`'s broader
relational flexibility such as multi-way joins or nested JSON reshaping in exchange for an implicit execution order:
joined columns immediately enter the row namespace, allowing column selection, stack-based math, and filtering to happen
in a single flat, quote-free pass.

### Speed and memory

To illustrate `pluk`'s lazy evaluation, [`pluk/test/mkdata.py`](pluk/test/mkdata.py) was used to construct a table with 100k rows
and 90 columns (`./mkdata.py 100000 90`). Timing a simple count of rows subject to two filters (`mlr` version 6.11):

```
$ zcat tempest-100000x90.txt.gz | /usr/bin/time -v mlr --tsv --headerless-csv-output filter '$c50 > 50 && $c70 < 50' then count
24320
        User time (seconds): 2.39
        System time (seconds): 0.16
        Elapsed (wall clock) time (h:mm:ss or m:ss): 0:01.75
        Maximum resident set size (kbytes): 375164

$ zcat tempest-100000x90.txt.gz | /usr/bin/time -v pluk -c @c50/gt/50 @c70/lt/50
24320
        User time (seconds): 0.03
        System time (seconds): 0.00
        Elapsed (wall clock) time (h:mm:ss or m:ss): 0:00.19
        Maximum resident set size (kbytes): 5336
```

Because `pluk` only parses the columns actually referenced on the command line rather than materializing full row maps,
filtering 100,000 rows × 90 columns takes ~0.03s of CPU time and ~5 MB of RAM (compared to ~2.39s and ~366 MB in mlr).
`pluk`'s wall clock time is mostly `zcat`'s decompression.


## SAM and BAM support

pluk reads SAM and BAM. Given the reference sequences it computes the trailing and aligned parts of both
query and reference, counts edits, and supports similar quantification and output of sub-regions of aligned parts.
It is intended for relatively short non-genomic references such as transcripts, transgenes, plasmids and amplicons.
Here is [one read](doc/data/reads.sam) against a [53-base transgene](doc/data/transgene.fa) in this case showing
the full alignment.  Below, `aln_nedit` counts the edits and `aln_posinfo` lists the mismatch and indel positions,
with indel sequences up to length 10 (argument 0 would report all indels).

```console
$ pluk --sam/doc/data/transgene.fa 1 6 n::,aln_nedit p::^10,aln_posinfo < doc/data/reads.sam
read1   3S22M3I8M3D9M   7   x=21,c=CA:i=31,n=3,s=TTT:d=39,n=3,s=CCA
```

```console
$ pluk -q --sam/doc/data/transgene.fa a::,aln_all < doc/data/reads.sam
 10        20        30           40        5
GCTTAACGGTACCATGAGCTAG---CTAAGGTTCCATGCAATTCG
||||||||||||x|||||||||~~~||||||||---|||||||||
GCTTAACGGTACAATGAGCTAGTTTCTAAGGTT---TGCAATTCG
```

A ruler, the reference, the alignment (`|` match, `x` mismatch, `~` insertion, `-`
deletion) and the read. Alignment context can be narrowed or widened. Below shows
the context along the clipped bases with `--sam-aln-context=5`:

````console
$ pluk -q --sam/doc/data/transgene.fa --sam-aln-context=5 a::,aln_all < doc/data/reads.sam
      10        20        30           40        50
TACAGGCTTAACGGTACCATGAGCTAG---CTAAGGTTCCATGCAATTCGAGG
``...||||||||||||x|||||||||~~~||||||||---|||||||||```
--CCAGCTTAACGGTACAATGAGCTAGTTTCTAAGGTT---TGCAATTCG---
````

Or zoom in on a region and tally what happens there (positions 20 to 35: one mismatch,
three inserted bases):

```console
$ pluk -q --sam/doc/data/transgene.fa --sam-rbt-region=20,35 e::,rbt_nedit < doc/data/reads.sam
4
```


## Implementation notes

This software is a Rust reimplementation of [pick](https://github.com/micans/pick),
a Perl program I developed to wrangle tabular data including SAM format and heavily used for years.
This Rust port was tightly scoped, planned, implemented and documented in sessions with Claude, preserving the syntax
and behaviour of `pick` while gaining standalone binary distribution and Rust's performance.
All code was written by Claude from Anthropic in dialogue with me.  The work was staged into steps, each a set of related items.
Every step was discussed and its decisions written down, then implemented item by item and tested against pick.
The `plan/` directory retains that history.  Corner cases in pick
were settled and sometimes fixed, syntax was made cleaner in a few places, tests and features were added.  Some
rarely-used pick options were dropped or renamed in pluk to improve interface consistency.  Nearly all pick command
lines are also valid pluk invocations.


## Where next

- [pluk(1)](doc/md/pluk.md): the manual, everything above in detail, and the rest.
- [pluk-sam(7)](doc/md/pluk-sam.md): SAM and BAM input, and the operators for it.
- `pluk --help` for the options, `pluk -l` for the operators.
- [NA in SAM processing](doc/md/pluk-sam.md#na): what happens when a SAM value cannot be
  computed.
