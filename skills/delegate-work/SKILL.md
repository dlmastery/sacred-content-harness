---
name: delegate-work
description: Hands bulk work to other AI models safely and checks it. Use when there is a lot to write, compare or sort, or when setting up helper models.
---
# Delegate work

Hand over: writing meanings, reviewing, tidying contents pages, first page layouts, research with links. Keep: choosing, sampling, policy, anything the owner decided (MODEL-DELEGATE).

1. Set `[models.writer]` and `[models.reviewer]` in `project.toml`. `tools/acp.py` runs any agent that speaks the Agent Client Protocol with the subscription already signed in.
2. Medium effort is enough for writing. Use the strongest model for review.
3. Every task holds: the goal, the full input, the exact output shape, the rules, and real wrong/right examples. One task, one folder, one `out.json`.
4. Give the helper that folder only, and never keys or private details (MODEL-FOLDER). The bridge refuses its requests for other files and commands, but it is not a wall: some agents have file tools of their own. If the computer holds anything private, run helpers in a container or as another user.
5. Check with a program first (shape, numbers, script), then a second model, then your sample.
6. Expect refusals and time-outs. Each finished file is kept; run the same command again and only the missing ones are done. Start with 3 at once and raise it while nothing fails.

Known weakness: a writing model invents web addresses and scripture. Never let one be a source.
