---
name: write-meanings
description: Produces faithful meanings in each language for a proven text. Use for any item at stage "meant".
---
# Write the meanings

1. If the setting is `published`: the program takes the named translation from its own address, part by part, and no model touches it (MEAN-PUBLISHED):
   `translation ITEM en "URL" --json-path "verses.*.text" --name "..." --licence "..."`. Never blend two. Go to 5. Notes and explanations are separate items, labelled as such.
2. If it is `written`: `delegate ITEM meaning --role writer`. The program puts the text, the numbers and the rules into the task (MEAN-NUMBERS).
3. No model set up? `prompt ITEM meaning` writes `TASK.md`; do it yourself in a fresh session.
4. `take ITEM meaning out.json --by NAME`. Wrong numbers are refused whole.
5. `gate ITEM meant`. It checks that every part is there, in its own script (MEAN-SCRIPT), with no promises (MEAN-PROMISE).

Faithful means nothing lost and nothing added (MEAN-FAITHFUL). When a reviewer or reader finds a real mistake, add it to `examples` in the tradition file as text, good, wrong, why (MEAN-EXAMPLES). Keep about ten; replace weak ones.

Split texts over 40 parts into runs of 35, then join them by number.
