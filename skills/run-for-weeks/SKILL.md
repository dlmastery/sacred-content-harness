---
name: run-for-weeks
description: Keeps work going day and night, through heat, limits and power cuts. Use when planning long runs, restarting, or when the machine is idle, hot or stuck.
---
# Run for weeks

1. Files are the only memory (RUN-FILES). Every step may be stopped at any moment and run again (RUN-RESUME). Never keep a separate list of what is done.
2. One loop for each scarce thing: the graphics chip, each helper model, each upload service. Each loop asks `next` for work it can do (RUN-CHOOSE), so a slow one never stops another (RUN-GAP).
3. On one machine, draw **or** film, never both. Use the chip's video encoder and reuse frames that did not change (FILM-HEAT).
4. Watch the temperature. Above the limit pause the job with the least value, resume when cool, and write one line to a log (RUN-HOT).
5. A start script starts each loop only if it is not running. After a power cut the owner says "resume"; you run it, then `audit`.
6. Twice a day look for silence: a loop with no new file in an hour, a log that repeats, a queue that only grows.

Measure speed from finished files, and give a finishing time only from that.
