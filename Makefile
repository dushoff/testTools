## This is testTools

current: target
-include target.mk
Ignore = target.mk

vim_session:
	bash -ic "vmt"

Sources = Makefile

## -include makestuff/perl.def

######################################################################

Sources += $(wildcard *.md)

## claude.md

######################################################################

Ignore += *.docx

## Word to .mc; rules for writing the Word file are in wordmc.py
## Errors stop make; to see the .mc anyway: python wordmc.py exampleTest.docx
-include makestuff/python.def

Ignore += *_media exampleTest.*
## exampleTest.mc: exampleTest.docx wordmc.py
.PRECIOUS: %.mc
%.mc: %.docx wordmc.py
	$(PITHRO)

######################################################################

## Tests, keys, rubrics and scantron files
testnames = exampleTest
versions = 1 2 3 4
-include tests.mk

## exampleTest.test.pdf: exampleTest.docx
## exampleTest.2.test.pdf: exampleTest.docx
## exampleTest.2.key.pdf: exampleTest.docx
## exampleTest.2.rub.pdf: exampleTest.docx
## exampleTest.scantron.csv: exampleTest.docx

######################################################################

### Makestuff

Ignore += makestuff
msrepo = https://github.com/dushoff

## ln -s ../makestuff . ## Do this first if you want a linked makestuff
Ignore += makestuff*.stamp
Makefile: makestuff00.stamp
makestuff%.stamp: | makestuff
	- $(RM) makestuff*.stamp
	cd makestuff && $(MAKE) pull
	touch $@
makestuff:
	git clone --depth 1 $(msrepo)/makestuff

-include makestuff/os.mk

## -include makestuff/pipeR.mk

-include makestuff/git.mk
-include makestuff/visual.mk
