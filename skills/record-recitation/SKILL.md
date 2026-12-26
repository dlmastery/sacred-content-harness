---
name: record-recitation
description: Adds the sound of the sacred text, by a person or one approved voice. Use for any item at stage "voiced" or when choosing a voice.
---
# Record the recitation

1. Read `[recitation] mode`.
   - `human_only`: a person recites (VOICE-HUMAN). Find a reciter or a recording whose licence allows it. `take ITEM voice FOLDER --kind human --by "RECITER" --licence "..." --music no`, with files `1.mp3`, `2.mp3` ...
   - `approved_synthetic`: make three samples, let the owner listen, and set `approved_voice` only after a yes. Then `recite ITEM`. That voice is used for everything and never changed (VOICE-ONE).
   - `none`: skip.
2. Special ways of chanting (Vedic accents, cantillation, tajwid) need a person or no sound at all. Do not pretend (VOICE-LIMITS). For one item without sound: `skip ITEM voiced "reason"` and `skip ITEM filmed "reason"`, then a person approves.
3. Listen to the first item of each kind from beginning to end. Check for swallowed line ends, wrong long and short vowels, and names.
4. The meaning may have its own voice in the listener's language; keep it clearly different from the recitation.
5. Music under the sacred text only if the setting allows it (VOICE-MUSIC).

Done when `gate ITEM voiced` prints `passed`.
