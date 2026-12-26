---
name: prove-texts
description: Brings a sacred text in from published sources and proves it. Use for any item at stage "sourced", or when a text, count or reference is doubted.
---
# Prove the text

Never type, complete or repair a sacred text yourself (TEXT-COPY). You choose pages; the program copies.

1. Choose the best clean edition. Check it is not blocked (TEXT-BLOCKED).
2. Take it: `source ITEM URL --base --json-path "verses.*.text"` for data, or `--base --units FILE` for a page. The file holds lines copied from that page; the program refuses any line that is not on it, letter for letter.
   Give the item its full `--count` when you add it: a piece can never pass for the whole. Name `--edition` and `--licence`. Where the setting is exact, only a canonical edition passes (TEXT-EXACT).
3. Prove it with a different site: `source ITEM URL2`. The program finds the same passages and measures agreement (TEXT-TWO, TEXT-LINK).
4. Read the problems it prints:
   - *disagrees at part 7*: open both pages. If they are two recensions, keep one, name it, and find a second source of the same recension. If one has a slip, look for a third.
   - *promises 108 but has 107*: find which one is missing in a published copy. Never fill a gap from another list (TEXT-COUNT).
   - *nobody opened this page*: open it with the command, or drop it.
5. Give the exact reference (TEXT-CITE), and for reported sayings the grading and grader (TEXT-GRADE).
6. Keep hyphens and marks that help learners (TEXT-HYPHEN).

Only the owner can accept a source without a second one. Put its site under `trusted_alone` and note the date.

Done when `gate ITEM sourced` prints `passed`.
