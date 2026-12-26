---
name: build-website
description: Builds the public library site with full indexes, books, sound, daily practice and festivals. Use when making, redesigning or repairing the website.
---
# Build the website

`site` writes a complete static site into `LIB/site`. Build it again whenever something is finished (SITE-COMPLETE). Then design on top of it; keep these fixed whatever the style:

1. **Order.** Groups, then subjects, then kinds, then items. At most 10 at each level (SITE-TEN). More than ten: find a better grouping, not a longer page.
2. **The full index everywhere.** Side bar on wide screens, menu button on phones, and doors to every subject at the top of each section (SITE-INDEX). Check it after every redesign; this is what redesigns lose.
3. **Only finished things.** No counts of what is missing (SITE-WORDS).
4. **Level words, whole pictures.** (SITE-UPRIGHT, SITE-WHOLE)
5. **A tap always answers.** Sound plays in the page, the book opens, and the page moves to what changed (SITE-WORKS, SITE-REACH, SITE-LINKS).
6. **Two living pages.** Daily practice by the clock and festivals by the year, with previous and next (SITE-DAY).
7. **Movement that helps.** Light, water, a turning page, names that appear on a wheel to show it can be tapped. It rests when touched and obeys the visitor's "reduce motion". Music has a clear switch and starts off (SITE-MOTION).

Then test: `node tools/phone_test.mjs LIB/site/index.html` at 360, 390, 820 and 1280 (SITE-FIT), then **criticise-website**.

For beauty: choose one memorable moment for the first visit that belongs to this tradition (a lamp lit, a window filling with light, a page of script writing itself). Study the best current work before designing. One idea done finely beats ten effects.
