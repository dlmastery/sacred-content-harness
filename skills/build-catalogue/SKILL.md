---
name: build-catalogue
description: Makes and orders the long to-do list of prayers, hymns, names and readings. Use when planning what to make, when the list is short, or when totals look too small.
---
# Build the catalogue

1. Sweep by **figure**, then by **kind**, then by **number** (3, 8, 12, 16, 108, 1000 names; short and long forms; morning and evening forms). Three separate sweeps find what one misses (CAT-VARIANTS).
2. `add ITEM --title --kind --figure --reference --count --series` for each. Item names are short, plain and permanent. Kinds and figures come from the tradition file (CAT-KINDS).
3. Give items that belong together one `--series`, so a person can approve them together.
4. Take out doubles by comparing texts, not only titles: the same hymn has many names, and different hymns share one.
5. Leave `--priority` empty unless the owner gave an order. The tradition's order decides, taking turns between figures.
6. Keep enough listed for weeks of work (SRC-NINETY; `keep_ahead` in `project.toml`). When it runs low, start **find-sources** as a separate agent.
7. Report totals honestly: listed, proven, finished. Never let "ready to make" pass for "all" (CAT-HONEST).

Done when each sweep has a written count and `audit` shows no SRC-NINETY.
