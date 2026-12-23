## Rules for tests, keys and rubrics through markdown
## Scripts are in tests/
## Copied from ../usTests 2026 Dec 23 (Wed), without cover pages and shipping
## scramble.py and key.py here also handle sections and short answers

## .mc → .smc (versioned) → .{test,key,rub}.rmd → .MD (knit) → .pdf/.html
## Made markdown is .MD; .md is for files we edit
## Set these in the Makefile, before including this file:
## testnames = sample midterm1 (each test, with a .mc or .docx file)
## versions = 1 2 3 (scrambled versions printed for each test)

Sources += tests.mk test.format $(wildcard tests/*.py tests/*.md tests/*.tex)

## Made text files are read-only (so we don't edit them by mistake)
## PITHRO and PITHSTARRO are in makestuff/python.def

## Unscrambled version
Ignore += *.smc
.PRECIOUS: %.smc
%.smc: %.mc tests/scramble.py
	$(PITHSTARRO)

## Rules that need the test name (versions), made for each test in $(testnames)
define testrules
.PRECIOUS: $(1).%.smc
$(1).%.smc: $(1).mc tests/scramble.py
	$$(PITHSTARRO)
$(1).scantron.csv: $(versions:%=$(1).%.sc.csv)
	$$(cat)
endef
$(foreach t,$(testnames),$(eval $(call testrules,$(t))))

## Format rules for each output
Ignore += *.fmt
test.fmt key.fmt rub.fmt: %.fmt: test.format tests/fmt.py
	$(PITHSTARRO)

## Command words → Rmarkdown
Ignore += *.rmd
.PRECIOUS: %.test.rmd %.key.rmd %.rub.rmd
%.test.rmd: %.smc test.fmt tests/lect.py
	$(PITHRO)
%.key.rmd: %.smc key.fmt tests/lect.py
	$(PITHRO)
%.rub.rmd: %.smc rub.fmt tests/lect.py
	$(PITHRO)

## Knit
Ignore += *.MD figure
.PRECIOUS: %.MD
%.MD: %.rmd
	Rscript -e 'knitr::knit("$<", "$(hiddentarget)", quiet=TRUE)' && $(unhidetarget)
	$(readonly)

## Outputs
## tests/header.tex has LaTeX definitions (e.g., unicode Greek letters)
## 2026 Dec 02: --highlight-style was deprecated in pandoc 3.8 and replaced by --syntax-highlighting
## Older pandoc (< 3.8) rejects --syntax-highlighting; revert to --highlight-style=monochrome if needed
pdfvars = -V geometry:margin=1in -V fontsize=12pt -V pagestyle=empty -H tests/header.tex --syntax-highlighting=monochrome
Ignore += *.test.pdf *.key.pdf *.rub.pdf
%.pdf: %.MD tests/header.tex
	pandoc -f markdown $(pdfvars) -o $@ $<

Ignore += *.test.html *.key.html *.rub.html
%.html: %.MD
	pandoc -f markdown -s --mathjax --metadata pagetitle=$* -o $@ $<

######################################################################

## Scantron keys
## .smc → .ssv (question number and correct letter(s)) → .sc.csv (scantron key)

Ignore += *.ssv
.PRECIOUS: %.ssv
%.ssv: %.smc test.fmt tests/key.py
	$(PITHRO)

Ignore += *.sc.csv
.PRECIOUS: %.sc.csv
%.sc.csv: %.ssv tests/scantron.py
	$(PITHRO)

## <test>.scantron.csv combines the versions for the processors (in testrules above)
Ignore += *.scantron.csv
