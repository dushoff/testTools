## Make a version of a test by shuffling the question blocks
## Usage: python scramble.py <stem> <file.mc>
## Version is the last dot-component of stem (sample.2 → 2); no version → unscrambled
## The first block (before the first separator) is the header and stays put
## A block starting with HEAD starts a new section: it stays put, and blocks don't move past it

import re
import sys
import random

stem, mcfile = sys.argv[1], sys.argv[2]

ver = stem.split(".")[-1]
version = int(ver) if ver.isdigit() else 0

sep = "\n" + "-"*70 + "\n"
with open(mcfile) as f:
	blocks = re.split(r"\n-{30,}\n", f.read())

head, body = blocks[0], blocks[1:]
if version:
	rand = random.Random(version)
	sections = [[]]
	for b in body:
		if b.split(None, 1)[:1] == ["HEAD"]:
			sections += [[b], []]
		else:
			sections[-1].append(b)
	## Only the even ones have blocks to shuffle; the odd ones are the HEAD blocks
	for s in sections[::2]:
		rand.shuffle(s)
	body = sum(sections, [])

print("VERSION " + str(version) + "\n\n" + head.strip() + "\n" + sep + sep.join(body))
