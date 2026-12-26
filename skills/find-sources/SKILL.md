---
name: find-sources
description: Discovers trustworthy, reusable collections of sacred texts, including old printed books. Use when more material is needed or a source must be judged.
---
# Find sources

Run this as a separate agent (SRC-AGENT). It delivers a list; it takes no texts.

1. Read what is already used and blocked in the tradition file. Read `robots.txt` and the terms before the first visit. If automated reading is refused, stop, and note that the owner may write and ask.
2. Search in the original script, the local language and Roman spellings, including common misspellings. Search by publisher, series, collection and uploader too: one good collection beats a hundred pages.
3. For old scans (archive.org, HathiTrust, national libraries): open the recognised text, read the **title page**, and note the printed year (TEXT-OLD). Two printings of one book are precious: they prove each other.
4. Record for each: address, evidence of licence, language, quality (clean text, needs proofreading, scan only) and the items inside that are new (SRC-LICENCE).
5. Mark items that appear in two or more sources. Those can be made first.
6. A research helper may search the web (`tools/acp.py --web ...`); a program then opens every address it gives. Never use a writing model to name sources. It may tidy a contents page that a program fetched.

See [old-books.md](old-books.md) when working from scans.

Done when every source has evidence for its licence and a count of genuinely new items.
