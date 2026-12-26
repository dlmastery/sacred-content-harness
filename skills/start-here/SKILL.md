---
name: start-here
description: Runs a devotional library from first question to published site. Use when someone wants to make religious or scripture videos, books or a website, or says "resume" or "what is next".
---
# Start here

The programs decide what is true; you do the thinking between them. Never write a status by hand: ask the harness.

1. `python3 -m harness doctor`. Fix every PROBLEM. A note only limits what can be made.
2. No library yet? Use **set-up-tradition**, then **build-catalogue**.
3. `python3 -m harness -C LIB audit`. Repair what it reports first; owner answers come before everything (**serve-the-owner**).
4. `python3 -m harness -C LIB next -n 5`. Each job names its stage and its skill. Load that skill, do the job, run `gate ITEM STAGE`. A job is finished only when the gate prints `passed`.
5. Repeat 4. While one job waits (a model, a drawing, an upload), take the next that uses something else.
6. Every ten finished items: `site`, then `audit`, then **share-and-publish**.
7. Before you stop: `audit` prints `Nothing found.` or you have told the owner exactly what is left.

| Stage | Skill | Passed when |
|---|---|---|
| found | build-catalogue | kind, figure and title are valid |
| sourced | prove-texts (new places: find-sources) | enough opened sources agree |
| meant | write-meanings (hand over: delegate-work) | every part, every language |
| reviewed | review-meanings | no open note, a learned reader approved |
| pictured | make-pictures | allowed, right figure, independently checked |
| voiced | record-recitation | right voice for every part |
| filmed | make-films | right length, made from the current work |
| booked | make-books | all parts present, painting whole |
| shared, published | share-and-publish | in the first place, then in all |

Around them: build-website, criticise-website, run-for-weeks, serve-the-owner.

A gate that seems wrong is discussed with the owner or changed in the tradition file. It is never worked around.
