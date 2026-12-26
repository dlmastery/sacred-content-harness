# Sacred Content Harness

Skills and programs that let an AI agent build an accurate, beautiful library of prayers and readings for **any** religious tradition: illustrated books, recited films and a website with a full index, a daily-practice page and a festival page.

It was drawn from the making of a real library of Hindu prayers in Telugu, with several hundred films. Every mistake its owner had to point out is now a rule here, and most rules are checked by a program.

**What changes between religions is one settings file.** What may be shown, who may recite, which edition is allowed and how meanings are made are all settings. Anything not decided starts at the careful choice.

| Setting file | Text | Pictures | Recitation |
|---|---|---|---|
| `hindu-telugu` | two agreeing sources, or one the owner accepted | figures, by traditional description | one approved voice |
| `christian` | two agreeing sources, named translation | landscape and buildings; figures if your church agrees | a human reader; a machine voice only if your church agrees |
| `islam` | letter for letter from a canonical edition | writing, pattern, architecture; no living beings | a human reciter |
| `judaism` | letter for letter from a canonical edition | no living beings | a human reader |
| `sikh` | letter for letter from a canonical edition | no people, following the SGPC directive | a human reciter |
| `buddhist` | two agreeing sources, published translation | no living beings until a teacher agrees | a human chanter |

These are careful starting points, not rulings. Communities differ. Each library asks a learned person of its own community before anything is published; the research behind each file, with links and disagreements, is in [`docs/research`](docs/research).

## Start

You need Python 3.11 or newer. Films need ffmpeg and Chrome or Chromium; the website test needs Node 22 or newer. There is nothing else to install.

```bash
git clone https://github.com/dlmastery/sacred-content-harness
cd sacred-content-harness
python3 -m harness doctor
python3 -m harness init ../my-library --tradition christian --title "Psalms for Every Day"
```

Then open the folder with your AI agent (Claude Code, or any agent that can read files and run commands) and say:

> Read skills/start-here/SKILL.md and build my library in ../my-library.

To use the skills by name in Claude Code, copy the folders in `skills/` into `.claude/skills/` of the project you open.

## How it stays honest

An item moves through ten stages. A **gate**, a small program, looks at the work itself before letting it pass; nobody can write "done".

`found → sourced → meant → reviewed → pictured → voiced → filmed → booked → shared → published`

- The sacred text is copied by a program from a page it opened. No model writes scripture.
- A program checks each site's robots file and refuses blocked sites, also behind a redirect.
- A second model reviews the first. A checker who did not make a picture looks at it. A learned person approves each series, and the approval covers only what they saw.
- Change a text, and its meaning, film and book stop passing until they are made again.
- Files are the only memory. After a power cut, run it again.

```bash
python3 -m harness -C ../my-library next       # the next jobs and the skill for each
python3 -m harness -C ../my-library status     # where every item stands, and why
python3 -m harness -C ../my-library audit      # everything an owner would have to complain about
```

## A small example, from live sources

```bash
H="python3 -m harness -C ../my-library"
$H add psalm-23 --title "Psalm 23" --kind psalm --figure psalms --reference "Psalm 23, World English Bible" --count 6
$H source psalm-23 "https://bible-api.com/psalm%2023?translation=web" --base --json-path "verses.*.text" --edition "World English Bible" --licence "Public domain"
$H source psalm-23 "https://ebible.org/eng-web/PSA023.htm" --licence "Public domain"
$H gate psalm-23 sourced
```

[`examples/psalms`](examples/psalms) is the finished result: two psalms proven by two sites, meanings by one model, reviewed by another, a painting, a silent film, a book and a website. It was made only to show the parts working: it leaves out the community person, the learned reader and the reciter, and says so in its settings. A real library should not.

## What is inside

| Folder | What it holds |
|---|---|
| `skills/` | 17 skills, one for each job. Begin with `start-here`. |
| `rules/rules.toml` | 84 rules: what, why, and who checks it (58 by program, 5 by a second model, 21 by a person) |
| `traditions/` | the settings for each religion, on top of careful defaults |
| `harness/` | the gates, the planner, the book, film and site makers. Python only. |
| `prompts/` | the tasks given to writing, reviewing and checking models |
| `templates/site/` | the website: no libraries, works on phones, up to 10 things at a level |
| `tools/` | a bridge to other models over the Agent Client Protocol, and a tapping test for the site |
| `tests/` | the mistakes that must never return: `python3 -m unittest discover tests` |

## Add your tradition

Copy `traditions/_defaults.toml`, follow `skills/set-up-tradition/SKILL.md`, and run `doctor`. Corrections from people of each tradition are especially welcome: open an issue that says who holds the view and where it is written.

## What it does not do

It does not decide religious questions, replace a teacher, or stand in for worship. It brings no models, voices or pictures of its own, and it does not upload for you: connect the services you use and keep to their rules. Check the licence of every text, translation, picture and recording you add.

MIT licence for the code, skills and settings. Quoted texts keep their own terms.
