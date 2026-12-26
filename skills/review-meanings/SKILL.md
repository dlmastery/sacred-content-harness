---
name: review-meanings
description: Checks meanings with a second model, a sample by the main agent, and a learned person. Use for any item at stage "reviewed".
---
# Review the meanings

1. `delegate ITEM review --role reviewer`, a different model from the writer (MODEL-SECOND).
2. `take ITEM review out.json --by NAME`. Certain corrections that quote the wording exactly are applied (MODEL-SURE).
3. For each note left open: work out the text yourself, then `settle ITEM INDEX OUTCOME "reason"`: `applied` puts the new wording in (or yours, with `--new`), `declined` keeps the old one, `settled` means the learned reader looked at it and is content. If you cannot decide, it is a question for the learned reader, not a guess.
4. Read a random sample yourself, at least 5 items or 5 percent of the batch (MODEL-SAMPLE). One serious fault: stop the batch, add an example, have that batch written again.
5. Show a series to the learned reader (MODEL-LEARNED). Record it: `approve texts --target SERIES --who "NAME" --role "their role"`. It covers the items they saw, as they were. New or changed ones are shown again.

Done when `gate ITEM reviewed` prints `passed`. Any later change to a meaning undoes the review; that is intended.
