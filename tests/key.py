## Make a scantron answer key (.ssv) from a (scrambled) .smc test file
## Usage: python key.py <file.smc> <file.fmt> (any order)
## Output: one line per question: number, then correct letter(s), e.g. "3 B" or "4 A C"
## then any alternative options with their points, e.g. "5 B D:0.6"

## Short-answer questions (no options and no KEY) are left out
## They must come after all of the multiple choice, so that question numbers match the scantron sheet

## Paragraphs are classified as in lect.py (the .fmt tells us which words are commands):
## after a Q, each STAR (*) or DEFCOMM paragraph is an option
## KEY gives the answer letters explicitly (e.g., for multiple correct answers)
## ALT gives points to an alternative option (e.g., ALT D 0.6; default 1); it can't be a correct option

import re
import sys

files = {f.rsplit(".", 1)[-1]: f for f in sys.argv[1:]}
smcfile, fmtfile = files["smc"], files["fmt"]

com, spec = set(), {}
with open(fmtfile) as f:
	for line in f:
		parts = line.rstrip("\n").split(None, 1)
		if not parts:
			continue
		if parts[0].startswith("!"):
			spec[parts[0][1:]] = parts[1] if len(parts) > 1 else ""
		else:
			com.add(parts[0])

sep = spec.get("SEP", r"-{30,}")

with open(smcfile) as f:
	blocks = re.split(r"\n" + sep + r"\n", f.read())

ans, alts, opts = [], [], []
for block in blocks:
	for par in re.split(r"\n\s*\n", block):
		par = par.strip("\n")
		if not par.strip():
			continue
		word = par.split(None, 1)[0]
		if par.startswith("*"):
			cmd = "STAR"
		elif word in com and not word.startswith("{"):
			cmd = word
		else:
			cmd = "DEFCOMM"
		if cmd == "Q":
			ans.append([])
			alts.append({})
			opts.append(0)
		elif ans and cmd in ("DEFCOMM", "STAR"):
			opts[-1] += 1
			if cmd == "STAR":
				ans[-1].append(chr(ord("A") + opts[-1] - 1))
		elif ans and cmd == "KEY":
			ans[-1] += par.split()[1:]
		elif ans and cmd == "ALT":
			try:
				_, l, p = (par.split() + ["1"])[:3]
				float(p)
			except ValueError:
				sys.exit(smcfile + ": can't parse \"" + par + "\" (should be like ALT D 0.6, or ALT D)")
			alts[-1][l] = p

short = None
for i, (a, alt, n) in enumerate(zip(ans, alts, opts), 1):
	name = smcfile + ": question " + str(i)
	if not n and not a:
		short = short or i
		continue
	if short:
		sys.exit(name + ": multiple choice after short answer (question " + str(short) + ")")
	if not a:
		sys.exit(name + ": no answer")
	for l in alt:
		if l in a:
			sys.exit(name + ": ALT " + l + " is a correct option")
		if len(l) != 1 or not "A" <= l < chr(ord("A") + n):
			sys.exit(name + ": ALT " + l + " is not an option")
	print(i, " ".join(a + [l + ":" + p for l, p in alt.items()]))
