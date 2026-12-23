
Take a look at the machinery in ../usTests

It takes simple files that specify multiple choice test questions, and spins a variety of products. Specifically, versioned tests scrambled according to clear delimiters, printable answer keys and machine-readable answer keys. 

There's also a marking section that combines the machine readable answer keys with outputs from an old scantron-scanning machine.

The directories ../1MTests and (../3Tests and ../3Mark) have older machinery, but with some additional functionality. Specifically, they allow for short answer questions and for an additional product of marking rubrics. 

The ../3Tests directory also has additional versioning machinery that changes numbers instead of question order. Let's leave that out for now.

The goal is to build something like this that could be used by civilians meaning people who have MacOS or Windows and limited familiarity with command lines (none with Makefiles).

There are hard design questions here. Should we try to do this locally with some sort of universal scripting language or some sort of web framework? GitHub actions occurs to me but I have no idea if it's possible to make that secure enough. 

The other big design question is templates. Word is what civilians use, but I'm worried that a Word template can get mangled. The alternative would to ask people to prepare Word documents that can be cleanly  converted to plain text files, and keep markdown language similar to what we have now.

Let me know your thoughts.


