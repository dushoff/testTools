# Writing tests with test.format

This describes the commands in `../test.format`, for writing `.mc` files. For how the machinery works, see `dmu.md`.

## File layout

A `.mc` file is a header block followed by question blocks, separated by lines of dashes:

```
TITLE Midterm 1

INSTRUCTION Answer all questions.

CODE
options(digits=3)
set.seed(version)

----------------------------------------------------------------------

Q _Per capita_ refers to rates that apply

at densities near the carrying capacity

at very low densities

* to each individual

----------------------------------------------------------------------

Q ...
```

- The header stays first; question blocks are shuffled in numbered versions.
- Paragraphs are separated by blank lines. The first word of a paragraph is its command.
- Text is markdown: `_emphasis_`, `**bold**`, `$math$`, `` `code` ``. Characters like `%`, `<` and `_` inside math need no escaping.
- LaTeX commands pass through to the pdf (but not the html).

## What each output shows

`test` is for students; `key` adds answers and the rubric; `rub` also adds secret marking notes.

| Command | Purpose | test | key | rub |
|---------|---------|------|-----|-----|
| `TITLE` | title, with version number | ✓ | ✓ (answer key) | ✓ (marking rubric) |
| `HEAD` | section heading; at the start of a block, nothing is shuffled past it | ✓ | ✓ | ✓ |
| `INSTRUCTION` | instructions for students | ✓ | | |
| `COMMENT` | italic text | ✓ | ✓ | ✓ |
| `SCOMMENT` | `COMMENT`, with space before (pdf) | ✓ | ✓ | ✓ |
| `NOTE` | note to yourself | | | |
| `PAGE` | page break (pdf) | ✓ | | |
| `Q` | question, numbered 1, 2, … | ✓ | ✓ | ✓ |
| _(no command)_ | MC option, lettered A, B, … | ✓ | ✓ | ✓ |
| `*` | correct MC option | ✓ (plain) | ✓ (bold, marked) | ✓ (bold, marked) |
| `KEY` | answer, when `*` isn't enough (e.g., several correct options) | | ✓ | ✓ |
| `ALT` | points for an alternative option (e.g., `ALT D 0.6`; `ALT D` gives 1); can't be a correct option | | ✓ | ✓ |
| `SQ` | question part, lettered a), b), … | ✓ | ✓ | ✓ |
| `ASPACE` | space to write an answer (e.g., `ASPACE 1.5in`) | ✓ | | |
| `ANS` | model answer | | ✓ | ✓ |
| `RUB` | how marks are given (can be shared with students) | | ✓ | ✓ |
| `MARK` | secret marking notes | | | ✓ |
| `FIG` | figure from a file (e.g., `FIG plot.pdf`) | ✓ | ✓ | ✓ |

Every paragraph that isn't a known command is an MC option, so explanatory text after a question needs a command (`COMMENT`, or put it in the `Q` paragraph).

## R code

Code is run by knitr. Each command takes the rest of its paragraph (no blank lines inside):

| Command | Runs | Shows code | Shows output |
|---------|------|------------|--------------|
| `CODE` | ✓ | | |
| `SHOWCODE` | | ✓ | |
| `SSCODE` | | ✓ | |
| `DOCODE` | ✓ | ✓ | ✓ |
| `OUTCODE` | ✓ | | ✓ |

`SSCODE` is `SHOWCODE` with space before it in the pdf. These appear in all three outputs. Text in code paragraphs is never changed (no `{R}` or `____` replacement).

Use inline R for numbers in text: `` $N_0 = `r x0`$ ``. Inline R inserts the value of the expression; don't use `print()`.

The variable `version` is set for you (0 for unscrambled), so questions can change between versions:

```
CODE
r <- c(0.1, 0.2, 0.3, 0.4)[version %% 4 + 1]

Q A population grows at rate $r = `r r`$/year. ...
```

Code in the header runs first; code in a question block runs where the block lands in that version, so a block should define what it uses.

## Inline shortcuts

| Write | Get |
|-------|-----|
| `____` (four or more underscores) | a blank to fill in |
| `{blank}` | a blank to fill in |
| `{R}` | $\mathcal{R}$ |

Add new ones to `test.format` as `{name} replacement`.

## A short-answer question

```
CODE
x0 <- 50

Q (3 points) A population starts at $N_0 = `r x0`$ ...

SQ What is $N$ after 10 years? Show your work.

ASPACE 1.5in

ANS $N_{10} = `r x0*exp(2)`$

RUB One point for the formula, one for the number.

MARK Half off for arithmetic errors.

SQ What is the doubling time?

ASPACE 1in

ANS ...
```
