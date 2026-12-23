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
