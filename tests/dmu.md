# Tests through markdown: the framework

This directory holds the machinery for making tests, answer keys and marking rubrics from plain-text `.mc` files. Make co-ordinates everything (rules in `../tests.mk`); Python scripts do the text work; knitr runs R code; pandoc makes pdf and html.

The idea is the same as the old `3Tests` flow (command words at the start of paragraphs, a format file that says what each command becomes in each output), but everything goes through markdown instead of straight to LaTeX. So you can write `_emphasis_`, `$x_4 = 2$`, `<` and `%` without escaping anything.

For the commands available in `.mc` files, see `test.md`.

## Pipeline

```
midterm1.mc                     source (you write this)
  → midterm1.2.smc              version 2: question blocks shuffled   (scramble.py)
  → midterm1.2.key.rmd          command words → Rmarkdown             (lect.py + key.fmt)
  → midterm1.2.key.MD           R code run                            (knitr)
  → midterm1.2.key.pdf / .html                                        (pandoc)
```

`test.format` → `test.fmt`, `key.fmt`, `rub.fmt` (`fmt.py`) supplies the rules for each output.

Outputs are `test`, `key` and `rub` (rubric). So, for example:

```
make midterm1.test.pdf       ## unscrambled test
make midterm1.2.test.pdf     ## version 2
make midterm1.2.key.pdf      ## its answer key
make midterm1.2.rub.html     ## its rubric, as a web page
```

Intermediate files (`.smc`, `.rmd`, `.MD`, `.fmt`) are kept, so you can look at any stage to see what went wrong. They are read-only, so you don't edit them by mistake; edit the `.mc` or `.format` file instead.

## Adding a test

Write `name.mc` in the main directory, and add a versioning rule to the `Makefile`:

```make
.PRECIOUS: name.%.smc
name.%.smc: name.mc tests/scramble.py
	$(PITHSTARRO)
```

`name.smc` (no version number) needs no rule; `tests.mk` handles it. The `.PRECIOUS` line is needed because make only keeps intermediate files whose rule pattern is listed _exactly_ (`%.smc` does not cover `name.%.smc`).

## The scripts

All are run through `$(PITHRO)` / `$(PITHSTARRO)` (makestuff's `$(PITH)` / `$(PITHSTAR)`, then made read-only; defined in `makestuff/python.def`): the script is the `.py` prerequisite, the other prerequisites are its arguments, and standard output becomes the target.

### scramble.py

`python scramble.py <version> <file.mc>`

- Splits the file into blocks at separator lines (30 or more `-`).
- The first block is the header; it stays first.
- A block starting with `HEAD` starts a section: it stays put, and other blocks are shuffled only within their section.
- The other blocks are shuffled, using the version number as the random seed, so a version is always the same.
- Version 0 (the stem has no number, as in `name.smc`) is not shuffled.
- Adds a `VERSION n` paragraph at the top. The format file turns this into an R chunk setting `version`, so R code in the test can vary with the version (e.g., `set.seed(version)`).

Only whole blocks move; MC options are not shuffled. So a question that depends on the one before (e.g., "Use the picture above") must be in the same block.

### fmt.py

`python fmt.py <output> <file.format>`

Picks the rules for one output from a `.format` file, giving a `.fmt` file with one line per command. The `.fmt` files are there so you can see exactly what rules an output is using.

### lect.py

`python lect.py <file.smc> <file.fmt>`

Turns command words into Rmarkdown, by search-replace (not parsing):

1. Split into blocks at `!SEP`, then into paragraphs at blank lines.
2. The first word of a paragraph is its command, if the `.fmt` file has a rule for it. A paragraph starting with `*` is a `STAR` paragraph. Anything else uses `DEFCOMM`.
3. Unless the command is listed in `!RAW`, replace inline commands (`{name}`) and runs of four or more underscores (`!BLANK`) in the text.
4. Put the text into the command's pattern.
5. Write the results separated by blank lines.

## Format files

A `.format` file has rules for all outputs. Lines starting with `#` are comments; blank lines don't matter.

```
!NAME value             special setting
CMD pattern             general rule for CMD
test key: pattern       specific rule for CMD (the line above), for these outputs
```

A specific-rule line starts with lower-case output names and a colon. Command words are upper case (or `{name}` for inline commands), so patterns can contain colons.

### Patterns

| Code | Meaning |
|------|---------|
| `%%` | the text of the paragraph (after the command word) |
| `%!` | discard the paragraph |
| `^CMD …` | format with CMD's rule instead, using the rest of this pattern as text |
| `\n` | newline (write `\n ` with a space before a letter, so `\newpage` is safe) |
| `@Q` | next question number (resets `@A` and `@a`) |
| `@A` | next option letter (A, B, …) |
| `@a` | next part letter (a, b, …) |

Counters advance only when a rule that uses them produces output (discarded paragraphs don't count).

User text is never re-processed: `%%`, `@Q` and `\n` in your `.mc` file are left alone (which matters for R code like `version %% 4`).

### Specials

| Special | Meaning |
|---------|---------|
| `!SEP regex` | block separator (default `-{30,}`) |
| `!BLANK text` | replacement for `____` (four or more underscores) |
| `!RAW CMD …` | commands whose text is left alone (code) |

### Inline commands

A rule whose command is in braces, like `{R} $\mathcal{R}$`, is replaced wherever `{R}` appears in text (except in `!RAW` commands). Specific rules work for these too.

## Knitting and output

`.rmd` files are knitted with `knitr::knit` into `.MD` files (made markdown is `.MD`; `.md` is kept for files we edit, so `Sources += *.md` is safe), so R chunks and inline `` `r expr` `` work. Inline R inserts the _value_ of the expression; `` `r print(x)` `` gives nothing, because `print` returns invisibly. Use `` `r x` ``.

pandoc makes pdf through LaTeX (`pdfvars` in `tests.mk` sets margins and font size) and html with MathJax. Raw LaTeX in the text (like `\vspace`) works in pdf and is dropped from html.

## Limitations (for now)

- A code paragraph can't contain blank lines (they end the paragraph).
- MC options are not shuffled within questions.
- No cover pages, formula sheets or Avenue files yet.
- Scantron keys need all of the multiple choice to come before any short answer.
- No banks; tests start from `.mc` files.
