---
name: make-pictures
description: Makes, checks and corrects devotional pictures within a tradition's rules. Use for any item at stage "pictured", for book paintings, or when a picture looks wrong.
---
# Make the pictures

1. Read `[pictures]` in the tradition file. It decides what may be shown at all (PIC-POLICY). With `no_living_beings`, think light, architecture, landscape, pattern. Sacred words are set as real type, never drawn.
2. Is there an approved picture of this figure in `pictures/`? Use it (PIC-ONCE).
3. `delegate ITEM picture --role writer` gives a brief with counts and sides. Find two or three real reference pictures with a free licence and give them to the image model (PIC-REFERENCE).
4. Take it in: `take ITEM picture FILE --by MODEL --figure NAME --shows "person,lotus,river" --ai yes`. List everything in the picture honestly; the gate reads that list. Never one figure for another (PIC-FIGURE).
5. An independent checker who can see pictures follows `prompt ITEM picture-check` (PIC-JUDGE). `take ITEM check out.json --by CHECKER`. The check belongs to that exact file (PIC-SAME).
6. FAIL: edit the same picture with the checker's exact instruction, take it in, check again. After six rounds the program stops you: start afresh with better references and add `--another` (PIC-REDRAW). Large faults (whole pose, wrong clothing) start afresh at once.
7. `audit` lists pictures nobody checked (PIC-FORGOTTEN). It must list none.

See [checking.md](checking.md) for what goes wrong most.

Show the owner the first picture of each style and wait for approval: `approve pictures --who "NAME"`. After that, the checker is enough.
