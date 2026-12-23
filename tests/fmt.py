## Make a .fmt file for one output (test, key, rub) from a .format file
## Usage: python fmt.py <output> <file.format>

## .format rules:
## Lines starting with # are comments
## !NAME value   special settings (passed through)
## CMD pattern   general rule for a command (CMD can be an inline {name})
## lines starting with lower-case output names and a colon give specific rules
##    for the preceding command, e.g.:   key rub: **Answer:** %%

import re
import sys

target, formatfile = sys.argv[1], sys.argv[2]

rules = []  ## [command, pattern] in order
with open(formatfile) as f:
	for line in f:
		line = line.rstrip("\n")
		if not line.strip() or line.startswith("#"):
			continue
		spec = re.match(r"\s*([a-z][a-z ]*):\s*(.*)", line)
		if spec:
			if not rules:
				sys.exit("Specific rule with no command: " + line)
			if target in spec.group(1).split():
				rules[-1][1] = spec.group(2)
		else:
			parts = line.split(None, 1)
			rules.append([parts[0], parts[1] if len(parts) > 1 else ""])

for comm, pat in rules:
	print(comm + " " + pat)
