## Translate a (scrambled) .smc test file into Rmarkdown, using a .fmt file
## Usage: python lect.py <file.smc> <file.fmt> (any order)

## Input is blocks separated by !SEP; blocks are paragraphs separated by blank lines
## The first word of a paragraph is its command, if the .fmt knows it
## A paragraph starting with * is a STAR paragraph (correct MC answer)
## Anything else is formatted with DEFCOMM

## Patterns:
## %%     the rest of the paragraph
## %1 %2  words of the rest of the paragraph (e.g., ALT D 0.6 has %1=D, %2=0.6)
## ALT paragraphs are filled out to letter, points (default 1), and "point" or "points"
## %!     discard the paragraph
## ^CMD   format with CMD instead (after filling in the rest of the pattern)
## \n     newline (write "\n " before a letter, to avoid \newpage-style collisions)
## @Q @A @a   question number, option letter, part letter (each use advances the counter)

import re
import sys

files = {f.rsplit(".", 1)[-1]: f for f in sys.argv[1:]}
smcfile, fmtfile = files["smc"], files["fmt"]

com, spec = {}, {}
with open(fmtfile) as f:
	for line in f:
		parts = line.rstrip("\n").split(None, 1)
		if not parts:
			continue
		pat = parts[1] if len(parts) > 1 else ""
		if parts[0].startswith("!"):
			spec[parts[0][1:]] = pat
		else:
			com[parts[0]] = pat

sep = spec.get("SEP", r"-{30,}")
raw = spec.get("RAW", "").split()
inline = {c: p for c, p in com.items() if c.startswith("{")}

counts = {"Q": 0, "A": 0, "a": 0}
def counter(m):
	c = m.group(1)
	counts[c] += 1
	if c == "Q":
		counts["A"] = counts["a"] = 0
		return str(counts[c])
	return chr(ord(c) + counts[c] - 1)

## Newlines and counters (patterns only, never user text)
def fill(pat):
	pat = re.sub(r"\\n( |(?![A-Za-z]))", "\n", pat)
	return re.sub(r"@([QAa])", counter, pat)

## User text is held as a placeholder through ^ delegation, so it is never re-processed
def expand(cmd, text):
	if cmd not in com:
		sys.exit("No rule for " + cmd)
	pat = com[cmd]
	if "%!" in pat:
		return None
	words = text.split()
	pat = re.sub(r"%([1-9])", lambda m: words[int(m.group(1))-1] if int(m.group(1)) <= len(words) else "", pat)
	if pat.startswith("^"):
		m = re.match(r"\^(\S+)\s*(.*)", pat, re.S)
		res = expand(m.group(1), fill(m.group(2)).replace("%%", "\0"))
		return None if res is None else res.replace("\0", text)
	return fill(pat).replace("%%", text)

def inlines(text):
	for name, pat in inline.items():
		text = text.replace(name, pat)
	if "BLANK" in spec:
		text = re.sub(r"_{4,}", lambda m: spec["BLANK"], text)
	return text

## Check MC options for each question: warn if none is starred, error if too many
## ALT options must exist, and must not be correct
maxopts = 5
def check(q):
	if q is None or q["opts"] == 0:
		return
	name = smcfile + ": question \"" + q["text"][:50] + "\""
	if q["opts"] > maxopts:
		sys.exit(name + " has " + str(q["opts"]) + " options (max " + str(maxopts) + ")")
	if q["stars"] == 0 and not q["key"]:
		print("WARNING: " + name + " has no starred option", file=sys.stderr)
	for l in q["alts"]:
		if l in q["correct"]:
			sys.exit(name + ": ALT " + l + " is a correct option")
		if len(l) != 1 or not "A" <= l < chr(ord("A") + q["opts"]):
			sys.exit(name + ": ALT " + l + " is not an option")

with open(smcfile) as f:
	blocks = re.split(r"\n" + sep + r"\n", f.read())

out = []
q = None
for block in blocks:
	for par in re.split(r"\n\s*\n", block):
		par = par.strip("\n")
		if not par.strip():
			continue
		m = re.match(r"\s*(\S+)\s*(.*)", par, re.S)
		word, rest = m.group(1), m.group(2)
		if par.startswith("*"):
			cmd, text = "STAR", par[1:].strip()
		elif word in com and not word.startswith("{"):
			cmd, text = word, rest
		else:
			cmd, text = "DEFCOMM", par
		if cmd == "Q":
			check(q)
			q = {"text": text, "opts": 0, "stars": 0, "key": False, "correct": [], "alts": []}
		elif q and cmd in ("DEFCOMM", "STAR"):
			q["opts"] += 1
			if cmd == "STAR":
				q["stars"] += 1
				q["correct"].append(chr(ord("A") + q["opts"] - 1))
		elif q and cmd == "KEY":
			q["key"] = True
			q["correct"] += text.split()
		elif q and cmd == "ALT":
			l, p = (text.split() + ["1"])[:2]
			q["alts"].append(l)
			text = " ".join([l, p, "point" if float(p) == 1 else "points"])
		if cmd not in raw:
			text = inlines(text)
		res = expand(cmd, text)
		if res is not None:
			out.append(res)
check(q)

print("\n\n".join(out))
