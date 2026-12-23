## Translate a .ssv answer key into a scantron csv (one column of points per option)
## Correct options get 1; alternative options (D:0.6 in the .ssv) get their points
## Usage: python scantron.py <test.ver.ssv>
## Version is the second dot-component of the file name

import sys

ssvfile = sys.argv[1]
ver = ssvfile.split(".")[1]
letters = "ABCDE"

print("Version," + ver + ",,,,")
print("Question:," + ",".join(letters))

with open(ssvfile) as f:
	for line in f:
		q, *a = line.split()
		row = [0]*len(letters)
		for l in a:
			l, _, p = l.partition(":")
			row[letters.index(l)] = p or 1
		print(q + "," + ",".join(map(str, row)))
