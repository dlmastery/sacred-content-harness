---
name: set-up-tradition
description: Chooses or writes the settings for a religion, church or school. Use when starting a library, adding a new tradition, or changing what may be shown, recited or translated.
---
# Set up a tradition

The tradition file is the only thing that changes between religions. Everything else is shared.

1. Look in `traditions/`. If one fits, use it. If not, copy `_defaults.toml`: every undecided setting is already the strict one (FAITH-STRICT).
2. For a new one, research with **find-sources** care: official bodies, publishers of the texts, scholars. Record who holds which view, with links, in `docs/research/NAME.json`. Report views; never rule on them.
3. Fill in, in this order: names of the kinds and their order; up to 10 groups; canonical editions; blocked sites; meaning mode; picture mode and never-show list; recitation mode; music; daily times; festival rules; colours and fonts that the script needs.
4. Make one library for one community. Name the school in `name` and in the site title (FAITH-VOICE).
5. Ask a real person of that community (FAITH-ASK). Put each question in with `ask`, for example:
   - May people be shown? Which never?
   - May a machine voice recite the sacred text, or only the meaning?
   - Which edition and which translation?
   - What must be written after holy names?
   - When should nothing be published?
6. `python3 -m harness init LIB --tradition NAME --title "..."`. Changes for this library alone go under `[override]` in `project.toml`.

7. When the community person has answered, record it: `approve community --who "NAME" --role "their role"`. Nothing can be shared before that.

Done when `doctor` passes, every question above has an answer in `questions.json`, and that approval is recorded.
