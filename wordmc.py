## Convert a Word test to .mc format (see tests/test.md)
## Usage: python wordmc.py <test.docx> > <test.mc>
## Needs pandoc; pictures go in <test>_media/
## Problems are listed on stderr; exit status is 1 if there are any errors (warnings are OK)

## What to write in Word
##
## Questions: use Word's automatic numbering (1. 2. 3.), type the numbers, or start each question with Q
##    If any paragraph starts with Q, then only Q starts a question
## Options: use automatic lettering (or any list inside the question), or type a. b. c.
##    If there are no letters, each paragraph after the question is an option
## Answers: ANS at the start of the correct option, or highlight the whole option
##    (a * with no space also works; it's not in the README, because Word can turn it into a bullet)
##    ANS in a paragraph that's not an option gives the answer to a short-answer question
##
## Scrambling: each question is a block, except for
##    GROUP … ENDGROUP: everything between is one block
##    SECTION name: starts a new section; short-answer sections are a single block
## Anything before the first question stays at the top
## Text and pictures between questions go with the question that follows
##
## Other command words (each starts a paragraph) work as in .mc files; see passed, below

## Output blocks: a section after the first question starts with a HEAD block
## tests/scramble.py shuffles blocks only within sections (the older ../usTests one doesn't)

import json
import re
import subprocess
import sys
import zipfile

maxopts = 5
textwidth = 6.5 ## inches

structure = {"GROUP", "ENDGROUP", "SECTION", "HEAD"}
answering = {"SQ", "ANS", "ASPACE"} ## these make a question short-answer
trailing = {"KEY", "ALT", "MARK", "RUB", "NOTE"} ## these can follow the options
shared = {"COMMENT", "SCOMMENT", "INSTRUCTION", "PAGE", "TITLE"}
passed = answering | trailing | shared
code = {"CODE", "SHOWCODE", "SSCODE", "DOCODE", "OUTCODE", "VERSION"}
commands = structure | passed | code | {"Q", "FIG"}

errors = warnings = 0
def problem(message, error=True):
	global errors, warnings
	if error:
		errors += 1
	else:
		warnings += 1
	print(("ERROR: " if error else "WARNING: ") + message, file=sys.stderr)

######################################################################

## Inlines (pandoc json)

## Plain text, for finding commands and for messages
def plain(x):
	if isinstance(x, list):
		return "".join(plain(i) for i in x)
	if not isinstance(x, dict):
		return ""
	t, c = x["t"], x.get("c")
	if t == "Str":
		return c
	if t in ("Space", "SoftBreak", "LineBreak"):
		return " "
	if t in ("Math", "Code"):
		return c[1]
	if t in ("Note", "Image", "RawInline"):
		return ""
	return plain(c)

def has(x, kind):
	if isinstance(x, list):
		return any(has(i, kind) for i in x)
	if isinstance(x, dict):
		return x["t"] == kind or has(x.get("c"), kind)
	return False

def trim(inl):
	inl = list(inl)
	while inl and inl[0]["t"] in ("Space", "SoftBreak", "LineBreak"):
		inl.pop(0)
	while inl and inl[-1]["t"] in ("Space", "SoftBreak", "LineBreak"):
		inl.pop()
	return inl

## Drop the first n characters (they may be inside bold, etc.), then any space
def drop(inl, n):
	inl = list(inl)
	while n and inl:
		x = inl[0]
		size = len(plain(x))
		if size <= n and not has(x, "Image"):
			n -= size
			inl.pop(0)
		elif x["t"] == "Str":
			inl[0] = {"t": "Str", "c": x["c"][n:]}
			n = 0
		elif isinstance(x.get("c"), list):
			c = x["c"]
			inside = c[-1] if x["t"] in ("Span", "Quoted", "Link") else c
			new = drop(inside, n)
			inl[0] = {"t": x["t"], "c": c[:-1] + [new] if inside is not c else new}
			n = 0
		else:
			break
	return trim(inl)

def isMark(x):
	return x["t"] == "Span" and "mark" in x["c"][0][1]

## (highlighted text, other text)
def highlight(inl):
	hi = other = ""
	for x in inl:
		if isMark(x):
			hi += plain(x)
		elif x["t"] in ("Emph", "Strong", "Underline", "Subscript", "Superscript", "Strikeout", "SmallCaps"):
			h, o = highlight(x["c"])
			hi, other = hi + h, other + o
		elif x["t"] == "Span":
			h, o = highlight(x["c"][1])
			hi, other = hi + h, other + o
		else:
			other += plain(x)
	return hi.strip(), other.strip()

def width(attr):
	for k, v in attr[2]:
		m = re.fullmatch(r"([0-9.]+)in", v)
		if k == "width" and m:
			return min(float(m.group(1)), textwidth)
	return textwidth/2

def raw(s):
	return {"t": "RawInline", "c": ["markdown", s]}

## Get inlines ready for .mc: no highlighting, footnotes or links; _ for emphasis
## (a paragraph starting with * would look like a correct answer)
def clean(inl):
	out = []
	for i, x in enumerate(inl):
		t, c = x["t"], x.get("c")
		if t == "Span":
			keep = [k for k in c[0][1] if k == "underline"]
			inside = clean(c[1])
			out += [{"t": "Span", "c": [["", keep, []], inside]}] if keep else inside
		elif t == "Link":
			out += clean(c[1])
		elif t == "Note":
			problem("footnote dropped", False)
		elif t == "Image":
			## Alt text could give things away (or be printed as a caption)
			out.append({"t": "Image", "c": [["", [], [["width", "%.2fin" % width(c[0])]]], [], [c[2][0], ""]]})
		elif t in ("Emph", "Strong"):
			before = plain(inl[i-1])[-1:] if i else ""
			after = plain(inl[i+1])[:1] if i+1 < len(inl) else ""
			inside = clean(c)
			if before.isalnum() or after.isalnum():
				## _ doesn't work inside words
				new = {"t": t, "c": inside}
				out += [raw("["), new, raw("]{}")] if not i else [new]
			else:
				mark = raw("_" if t == "Emph" else "__")
				out += [mark] + inside + [mark]
		elif t == "Code" and c[1].startswith("r "):
			out.append({"t": "Str", "c": c[1]}) ## Not for knitr
		elif isinstance(c, list) and t in ("Underline", "Strikeout", "Subscript", "Superscript", "SmallCaps"):
			out.append({"t": t, "c": clean(c)})
		elif t == "Quoted":
			out.append({"t": t, "c": [c[0], clean(c[1])]})
		else:
			out.append(x)
	return out

## Join paragraphs with line breaks (.mc paragraphs can't have blank lines)
def join(pars):
	out = []
	for p in pars:
		if p:
			out += [{"t": "LineBreak"}]*bool(out) + p
	return out

######################################################################

## Read the document as a flat list of paragraphs
## kind: number, letter, bullet or para (how Word marked it)

class Par:
	def __init__(self, inl, kind="para", nested=False):
		self.inl, self.kind, self.nested = trim(inl), kind, nested
		word = plain(self.inl).split(None, 1)[:1]
		word = word[0] if word else ""
		## People may type ANS: etc.; if we missed it, students would see the answer
		size = len(word)
		if word.rstrip(":") in ("ANS", "MARK", "RUB"):
			word = word.rstrip(":")
		self.cmd = word if word in commands else None
		## Don't confuse options like "Q fever" with questions
		if self.cmd == "Q" and (nested or kind == "letter"):
			self.cmd = None
		self.rest = drop(self.inl, size) if self.cmd else self.inl
		self.isPicture = has(self.inl, "Image") and not plain(self.inl).strip()

def flatten(blocks, depth=0, inItem=False):
	pars = []
	for b in blocks:
		t, c = b["t"], b.get("c")
		if t in ("Para", "Plain"):
			pars.append(Par(c, nested=depth > 1))
		elif t == "Header":
			p = Par(c[2])
			if p.cmd not in structure and p.cmd != "TITLE":
				problem("heading \"" + plain(c[2])[:50] + "\" is treated as ordinary text; start it with SECTION to make a section", False)
			pars.append(p)
		elif t == "LineBlock":
			pars += [Par(l) for l in c]
		elif t in ("OrderedList", "BulletList"):
			if t == "BulletList":
				kind, items = "bullet", c
			else:
				style = c[0][1]["t"]
				kind, items = ("letter" if "Alpha" in style else "number"), c[1]
			for item in items:
				new = flatten(item, depth+1)
				if new:
					first = new[0]
					new[0] = Par(first.inl, kind, depth > 0)
				pars += new
		elif t == "BlockQuote":
			pars += flatten(c, depth)
		elif t == "Div":
			pars += flatten(c[1], depth)
		elif t == "Table":
			problem("tables are not supported yet; this one was dropped (try a picture)" + (" (after \"" + plain(pars[-1].inl)[:50] + "\")" if pars else ""))
		elif t == "CodeBlock":
			pars.append(Par(join([[{"t": "Str", "c": l}] for l in c[1].split("\n") if l.strip()])))
		elif t != "HorizontalRule":
			problem("unknown content (" + t + ") was dropped")
	## Skip blank paragraphs, and typed lines of dashes, etc.
	return [p for p in pars if (plain(p.inl).strip() or has(p.inl, "Image")) and not re.fullmatch(r"[-=*–—\s]{3,}", plain(p.inl))]

## Things that pandoc drops without saying so
def lost(docfile):
	with zipfile.ZipFile(docfile) as z:
		xml = z.read("word/document.xml").decode("utf-8")
	xml = re.sub(r"<mc:Fallback>.*?</mc:Fallback>", "", xml, flags=re.S)
	last = ""
	for m in re.finditer(r"<w:drawing>.*?</w:drawing>|<w:object[ >]|<w:pict[ >]|<w:t(?: [^>]*)?>([^<]*)</w:t>|<w:p[ >]", xml, re.S):
		s = m.group(0)
		if m.group(1) is not None:
			last += m.group(1)
		elif s.startswith("<w:p ") or s == "<w:p>":
			last = last if len(last) < 30 else last[-30:]
		else:
			drawn = re.search(r"<(wps:wsp|wpg:wgp|wpc:wpc|c:chart|dgm:relIds)[ >]", s)
			if drawn or not s.startswith("<w:drawing"):
				problem("a drawing, chart, text box or embedded object may be lost; paste it as a picture instead (near \"…" + last[-50:].strip() + "\")", False)

######################################################################

## Questions

class Question:
	def __init__(self, num, stem, before):
		self.num, self.stem, self.before = num, stem, before
		self.body = []
		self.lines = [] ## output (command, inlines)
		self.name = "question " + str(num) + " (\"" + plain(stem)[:50].strip() + "\")"

	def err(self, message, error=True):
		problem(self.name + ": " + message, error)

	## Sort out the paragraphs; return any that belong to the next question
	def finish(self):
		body = self.body
		cmds = {p.cmd for p in body}
		listed = [p for p in body if p.cmd is None and p.kind != "para"]
		## ANS is a correct option if it's listed like the other options
		kinds = {p.kind for p in listed}
		correct = [p for p in body if p.cmd == "ANS" and p.kind in kinds]
		typed = self.typed()
		self.short = bool(cmds & answering) and not (
			correct or typed or "letter" in kinds or "KEY" in cmds
		)
		if self.short:
			return self.finishShort()

		if typed:
			opts = typed
		elif listed:
			opts = [p for p in body if p in listed or p in correct]
		else:
			opts = [p for p in body if p.cmd is None and not p.isPicture]

		if listed and not typed:
			bullets = [p for p in opts if p.kind == "bullet"]
			if bullets and len(bullets) < len(opts):
				self.err("bullet among the options (\"" + plain(bullets[0].inl)[:30] + "\"); did Word change a * to a bullet?")

		## Before the last option: part of the question; after: goes to the next one
		last = max((i for i, p in enumerate(body) if p in opts), default=-1)
		stem, after, leftover = [self.stem], [], []
		options = []
		for i, p in enumerate(body):
			if p in opts:
				options.append(p)
			elif leftover:
				leftover.append(p)
			elif p.cmd in trailing:
				after.append(p)
			elif i > last:
				leftover.append(p)
			elif p.cmd is None or p.cmd in ("COMMENT", "SCOMMENT"):
				## In a list item with an option: belongs to that option
				if options and p.nested:
					options[-1].inl = join([options[-1].inl, p.inl])
				else:
					stem.append(p.rest)
			else:
				self.err(p.cmd + " is not expected inside a question")

		self.lines = [("Q", join(stem))]
		self.answers(options, bool(typed), after)
		self.lines += [(p.cmd, p.rest) for p in after]
		return leftover

	## Typed option letters count only if they run a, b, c … (so "E. coli" is safe)
	def typed(self):
		found = []
		for p in self.body:
			if p.cmd in (None, "ANS") and not p.nested and p.kind == "para":
				m = re.match(r"(?:\*|ANS:?\s)?\s*\(?([A-Za-z])[.)]\s*\S", plain(p.inl))
				if m and m.group(1).upper() == chr(ord("A") + len(found)):
					found.append(p)
		return found if len(found) > 1 else []

	def answers(self, options, typed, after):
		if len(options) < 2:
			self.err("fewer than two options (for short answer, add an ANS paragraph; for multiple choice, letter the options)")
		if len(options) > maxopts:
			self.err(str(len(options)) + " options (max " + str(maxopts) + ")")
		stars, marked = set(), set()
		for i, p in enumerate(options):
			letter = chr(ord("A") + i)
			inl = p.inl
			hi, other = highlight(inl)
			if hi and re.sub(r"\bANS\b", "", other).strip("*:. )(" + letter + letter.lower()):
				self.err("option " + letter + " is only partly highlighted")
			elif hi:
				marked.add(letter)
			## ANS (or *) can be before or after a typed letter
			ans = r"(?:\*|ANS(?::|\s|$))\s*"
			for pat in (ans, r"\(?[A-Za-z][.)]\s*" if typed else None, ans):
				m = pat and re.match(pat, plain(inl))
				if m:
					if pat == ans:
						stars.add(letter)
					inl = drop(inl, len(m.group(0).rstrip()))
			if not inl:
				self.err("option " + letter + " is empty")
			self.lines.append(("*" if letter in stars | marked else "", inl))

		correct = stars | marked
		keys = {l for p in after if p.cmd == "KEY" for l in plain(p.rest).split()}
		if stars and marked and stars != marked:
			self.err("ANS (" + " ".join(sorted(stars)) + ") and highlighting (" + " ".join(sorted(marked)) + ") disagree")
		if len(options) > 1 and not correct and not keys:
			self.err("no answer marked")
		if len(correct) > 1:
			self.err("more than one answer marked (" + " ".join(sorted(correct)) + ")", False)
		if highlight(self.stem)[0]:
			self.err("highlighting removed from the question", False)
		letters = [chr(ord("A") + i) for i in range(len(options))]
		for l in keys - set(letters):
			self.err("KEY " + l + " is not an option")
		for p in after:
			if p.cmd == "ALT":
				m = re.fullmatch(r"([A-Z])(\s+[0-9.]+)?", plain(p.rest).strip())
				if not m:
					self.err("ALT should look like ALT D or ALT D 0.6")
				elif m.group(1) not in letters:
					self.err("ALT " + m.group(1) + " is not an option")
				elif m.group(1) in correct | keys:
					self.err("ALT " + m.group(1) + " is a correct option")

	## Short answer: paragraphs before any command are part of the question
	## Later ones continue the last command (each .mc paragraph needs a command)
	def finishShort(self):
		stem, cmd = [self.stem], None
		if "SQ" not in {p.cmd for p in self.body}:
			i = [p.cmd for p in self.body].index("ANS") if "ANS" in {p.cmd for p in self.body} else 0
			near = self.body[i-1:i] + self.body[i+1:i+2] if i else []
			if len(near) == 2 and not any(p.cmd or p.isPicture for p in near):
				self.err("treated as short answer; if it's multiple choice, letter the options", False)
		for p in self.body:
			if p.cmd in passed:
				cmd = p.cmd
				self.lines.append((cmd, p.rest))
			elif p.cmd:
				self.err(p.cmd + " is not expected inside a question")
			elif cmd is None:
				stem.append(p.inl)
			else:
				cont = "COMMENT" if cmd in ("ASPACE", "PAGE") else cmd
				if cont == "SQ" and p.kind != "para":
					self.err("list after SQ; start each part with SQ")
				self.lines.append((cont, p.inl))
		self.lines.insert(0, ("Q", join(stem)))
		if "ANS" not in {c for c, _ in self.lines}:
			self.err("no ANS paragraph", False)
		return []

######################################################################

## Sections and blocks

class Section:
	def __init__(self, head=None):
		self.head = head
		self.lines = [] ## before the first question
		self.blocks = [] ## lists of questions

## Text and pictures shared by the questions that follow
def sharedLines(pars, bare="COMMENT"):
	return [(p.cmd or bare, p.rest) for p in pars]

def parse(pars):
	useQ = any(p.cmd == "Q" for p in pars)
	sections = [Section()]
	block = None ## the current GROUP
	q = None
	waiting = [] ## for the next question
	num = typednum = 0

	def close():
		nonlocal q, waiting
		if q:
			waiting = q.finish()
			q = None

	def orphans(where):
		nonlocal waiting
		if waiting:
			problem("text " + where + " doesn't belong to any question: \"" + plain(waiting[0].inl)[:50] + "\"" + (" (picture)" if waiting[0].isPicture else ""))
		waiting = []

	def endgroup(where):
		nonlocal block
		orphans(where)
		if not block:
			problem("GROUP with no questions " + where)
			sections[-1].blocks.remove(block)
		block = None

	for p in pars:
		if p.cmd in code:
			problem(p.cmd + " is not supported from Word: \"" + plain(p.inl)[:50] + "\"")
			continue

		if p.cmd in ("SECTION", "HEAD"):
			close()
			if block is not None:
				problem("no ENDGROUP before SECTION " + plain(p.rest))
				endgroup("before SECTION")
			orphans("before SECTION " + plain(p.rest))
			sections.append(Section(p.rest))
			continue

		if p.cmd == "GROUP":
			close()
			if block is not None:
				problem("GROUP inside another GROUP (after question " + str(num) + ")")
				continue
			orphans("before GROUP")
			block = []
			sections[-1].blocks.append(block)
			if p.rest:
				waiting.append(Par(p.rest))
			continue

		if p.cmd == "ENDGROUP":
			close()
			if block is None:
				problem("ENDGROUP with no GROUP (after question " + str(num) + ")")
			else:
				endgroup("before ENDGROUP")
			continue

		## Is this a question?
		stem = None
		if useQ:
			if p.cmd == "Q":
				stem = p.rest
		elif p.cmd is None and not p.nested:
			m = re.match(r"([0-9]+)[.)]\s*(?=\S)", plain(p.inl))
			if p.kind == "number":
				stem = p.inl
			elif p.kind == "para" and m and int(m.group(1)) == typednum + 1:
				typednum += 1
				stem = drop(p.inl, len(m.group(0).rstrip()))

		if stem is not None:
			close()
			num += 1
			q = Question(num, stem, waiting)
			waiting = []
			if block is not None:
				block.append(q)
			else:
				sections[-1].blocks.append([q])
		elif q:
			q.body.append(p)
		elif block is None and not sections[-1].blocks:
			if p.isPicture:
				problem("picture before the first question will stay at the top; use GROUP to keep it with a question", False)
			if p.kind in ("letter", "bullet") and highlight(p.inl)[0]:
				problem("highlighted text before the first question: \"" + plain(p.inl)[:50] + "\"")
			sections[-1].lines += sharedLines([p], "INSTRUCTION")
		else:
			waiting.append(p)

	close()
	if block is not None:
		problem("GROUP with no ENDGROUP at the end of the test")
		endgroup("at the end")
	orphans("at the end")
	return sections, num

######################################################################

## Output

## Have pandoc write all of the paragraphs at once; returns a list
def markdown(api, pars):
	if not pars:
		return []
	doc = {"pandoc-api-version": api, "meta": {}, "blocks": [{"t": "Para", "c": p} for p in pars]}
	text = subprocess.run(
		["pandoc", "-f", "json", "-t", "markdown-smart", "--wrap=none"]
		, input=json.dumps(doc), capture_output=True, text=True, check=True, encoding="utf-8"
	).stdout
	out = re.split(r"\n{2,}", text.strip("\n"))
	if len(out) != len(pars):
		sys.exit("wordmc.py: lost track of paragraphs (this is a bug)")
	## Blanks to fill in; and backticks (so that knitr can't see any code)
	out = [re.sub(r"(\\_){3,}", lambda m: "____", s) for s in out]
	return [s.replace("\\`", "&#96;") for s in out]

def write(api, sections):
	blocks = [[]] ## lists of (command, inlines); the first is the header
	for s in sections:
		short = [q.short for b in s.blocks for q in b]
		name = "SECTION " + plain(s.head) if s.head is not None else "the test"
		if any(short) and not all(short):
			problem(name + " mixes multiple choice and short answer; start a new SECTION")
		if s.head is not None and not s.blocks:
			problem(name + " has no questions", False)

		top = ([("HEAD", s.head)] if s.head is not None else []) + s.lines
		if len(blocks) == 1:
			blocks[0] += top
		elif top:
			blocks.append(top)

		new = [[l for q in b for l in sharedLines(q.before) + q.lines] for b in s.blocks]
		if all(short) and new:
			new = [sum(new, [])]
			## Short answers stay with their heading
			if top and len(blocks) > 1:
				new = [blocks.pop() + new[0]]
		blocks += new

	lines = [l for b in blocks for l in b]
	filled = [clean(inl) for _, inl in lines]
	text = iter(markdown(api, [f for f in filled if f]))
	out = []
	for b in blocks:
		pars = []
		for cmd, inl in b:
			s = next(text) if filled[len(pars) + sum(len(x) for x in out)] else ""
			## Option text that looks like a command (e.g., Q fever)
			if cmd in ("", "*") and s.split(None, 1)[:1] and s.split(None, 1)[0] in commands:
				s = "&#" + str(ord(s[0])) + ";" + s[1:]
			if cmd == "" and s.startswith("*"):
				sys.exit("wordmc.py: option looks like a correct answer: " + s[:50] + " (this is a bug)")
			pars.append((cmd + " " + s).strip())
		out.append(pars)
	sep = "\n\n" + "-"*70 + "\n\n"
	return sep.join("\n\n".join(pars) for pars in out) + "\n"

######################################################################

def main():
	if len(sys.argv) != 2 or not sys.argv[1].endswith(".docx"):
		sys.exit("Usage: python wordmc.py <test.docx> > <test.mc>")
	docfile = sys.argv[1]
	media = re.sub(r".*/", "", docfile)[:-len(".docx")] + "_media"

	doc = json.loads(subprocess.run(
		["pandoc", "-f", "docx", "-t", "json", "--extract-media=" + media, docfile]
		, capture_output=True, text=True, check=True, encoding="utf-8"
	).stdout)

	lost(docfile)

	pars = flatten(doc["blocks"])
	## pandoc moves paragraphs with Word's Title style, etc., to metadata
	meta = doc["meta"]
	for field in ("date", "author", "subtitle", "title"):
		m = meta.get(field)
		for x in ((m["c"] if m["t"] == "MetaList" else [m]) if m else []):
			if x["t"] == "MetaInlines":
				p = Par(x["c"])
				if field == "title" and p.cmd is None:
					p.cmd = "TITLE"
				pars.insert(0, p)

	sections, num = parse(pars)
	if not num:
		problem("no questions found")
	text = write(doc["pandoc-api-version"], sections)

	bad = {f for f in re.findall(r"!\[\]\(([^)]*)\)", text) if not re.search(r"\.(png|jpe?g|pdf)$", f, re.I)}
	for f in sorted(bad):
		problem("picture " + f + " needs to be png or jpg")

	sys.stdout.reconfigure(encoding="utf-8")
	print(text, end="")
	ngroups = sum(len(b) > 1 for s in sections for b in s.blocks)
	print("%d questions (%d groups, %d sections); %d errors, %d warnings"
		% (num, ngroups, sum(s.head is not None for s in sections), errors, warnings), file=sys.stderr)
	sys.exit(1 if errors else 0)

main()
