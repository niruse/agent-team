# Lessons

What the operator rejected or corrected, what else went wrong and could come back, and what the team does differently since.

## How this file works

- Every role reads the lines of its field, and the lines marked "all", before starting.
- A lesson that repeats twice becomes either a proposal to the operator for a mandatory rule, or a
  line in a skill or in the role's file.
- A lesson that no longer helps is removed. The table holds 30 lines at most.
- A fault that a review or a test run found goes in as well, when it could come back in another project.
- Generic wording only. Private details stay on the private board (rule 13).

## How a correction becomes standing

The operator should never have to say the same thing twice, in this project or in the next. After each correction:

1. **Always, the same day:** the manager adds a line to the table below.
2. **When it holds for more than this one screen or text:** also a line in the skill of its field
   (`skills/<name>/SKILL.md`), in general words, with its reason and how to check it. If no skill fits, a new one is
   made, and every role it concerns names it under "Reads before starting". Somebody who works in that field writes
   the line; somebody else reads it.
3. **When a test can hold it:** the test too, seen to fail on the fault (rule 17).

The report to the operator says where the correction now stands. A skill cannot change or loosen a rule; only the
operator changes the rules.

## The lessons

| Date | Field | What was rejected | Why | What we do now |
|---|---|---|---|---|
| 2026-12-29 | Testing | A screen that passed every test and did not work on a real phone. | The tests ran in one desktop browser engine only. | Test in two engines, one of them WebKit, and walk the journey by touch (rules 14 and 15). |
| 2026-12-29 | Frontend | A 3D space the visitor could not move through properly. | The collision shapes were bigger than what is drawn, so open floor was blocked. | Collision shapes match what is drawn, and a test walks the paths a visitor would take. |
| 2026-12-29 | Writing | A short personal text. | Too many hands: first it was over-processed and joked, then it was cut until it was bland. Nobody asked the one question that mattered. | One agent, one plain and warm version. Ask first when something only the operator knows is missing. |
| 2026-12-29 | Management | Work that started without a deadline. | The deadline was missing at the start. | No task starts without an estimate and a deadline, and the operator is told the deadline at the start. |
| 2026-12-29 | All | Estimates that slipped. | Fix rounds were not counted. | Every estimate includes a fix round, and is compared with the actual time of earlier work in the same field. |
| 2026-12-29 | All | A release that left text in the wrong language after the language was switched. | It was checked only on sample data, which had every text in both languages, and no role owned the language check. | A check on sample data proves the sample. Check also on made-up data shaped like a real board: one language only, missing fields, long texts, more people than the sample (rule 19). |
| 2026-12-30 | Design | A 3D view on a phone held sideways where buttons, joysticks and name tags covered about a quarter of the picture. | Each control was added alone, and nobody counted them together. | Only what is needed now stays on the picture, and a test measures the covered part (`screens-and-controls`, 4 to 6). |
| 2026-12-30 | Design | A window on a phone that did not show whether there was more to read. | It ended neatly at the edge, and nothing marked the end. | Cut content says so, and every list reaches its last line by finger (`screens-and-controls`, 7 and 8). |
| 2026-12-30 | Design | Joysticks in a fixed place that did not suit the hand, a closing button that was hard to find, and a main action shown only by a sign. | The designer decided for every hand and every reader. | Controls at the thumbs that can be moved and reset; an X in one corner; a word on the main button (`screens-and-controls`, 1 to 3). |
| 2026-12-30 | Frontend | A tap that opened the neighbour of the person tapped, and a drag that went the unexpected way. | Tried with a mouse, in a scene with few people. | Tests tap each one in the most crowded place; the drag direction can be inverted (`screens-and-controls`, 9 and 10). |
| 2026-12-30 | Management | A limit written into the code, and product questions put to the operator in a project that runs on its own. | The first number was taken for final, and asking felt safer than deciding. | Numbers are settings from the start. The team decides, writes the reason and reports ("Who decides" in the main `README.md`). |
| 2026-12-30 | Privacy | Choosing an accessibility option made one more request, so the choice could be seen from outside; and a text about the log was not exact. | The request was looked for in the page, not at the server, and the text came from memory. | Every page fetches the same, whatever is chosen; each sentence is checked against what runs (`privacy-in-texts`). |
| 2026-12-30 | Testing | Fourteen tests that passed on one machine and failed on another, though the page was right on both. | They asked for measured numbers, and the other machine had wider letters. | Tests ask for what matters, also in wide letters (`tests-that-hold-anywhere`). |
| 2026-12-30 | Management | A board that showed two people at work while many more were, and for some seconds an unreadable file for a new person. | Agents were started and ended without writing it on the board. The rules asked for it, but nothing held it, and nobody looked at the board as the operator does. | The state is written in the same step as starting or ending an agent, and together with the creation of a new file. The manager looks at the board itself before saying anything about it (`board-format.md`, "When to write"). |
| 2026-12-31 | Testing | New layout tests that passed here and failed in the full run, twice in one evening: a hint that took two lines, a list that showed one person too few. This time the page itself was wrong in wider letters. | The new tests ran only in this machine's letters, and the lesson of the day before was applied to the old ones. | New layout tests run in both sets of letters, this machine's and `LETTERS="DejaVu Sans"`, before a push, by whoever writes them and by whoever checks them (`tests-that-hold-anywhere`, 2; `screens-and-controls`, 6). |
| 2026-12-31 | Documentation | A README that showed no picture of the screens, only of the accessibility menu. | It was checked against the code, line by line, and nobody opened it as somebody who sees the project for the first time. | A README of something people see opens with current pictures of its screens, on a computer and on a phone, taken again when the look changes (`readme-with-pictures`, 1 to 3). |
| 2026-12-31 | Testing | A comparison with another project that failed although no code was alike. | It ran in a clone in which branches had been joined. What such work leaves behind in git, commits that belong to no branch, makes its search of the history fail. | It runs only in a clean clone, made for it with `git clone --no-local` and used for nothing else. |
| 2026-12-31 | Testing | Twenty-six browser tests red after half an hour, all for two names of keys in one new text. | The light test of the same rule had been changed for that text, the browser test beside it had not; and the light one had been made too loose. | A rule about texts stands in one place that both kinds of tests use, and a light test asks it of every text. When a test has to change for a new text, look for the other tests of the same rule (`tests-that-hold-anywhere`). |
| 2026-12-31 | Frontend | A range of numbers on a drawn screen, "1–6 of 45", that stood backwards in Hebrew in one browser engine only. | In text drawn on a canvas WebKit does not follow the marks that keep a piece of text apart (U+2066 and U+2069); Chromium does, and it was looked at there. | Text drawn on a canvas that mixes directions is looked at in WebKit too, as a picture and not only as words. |
| 2026-12-31 | Frontend | An office that was all grey on the live site, once in seven first loads, in WebKit only. | The script read its colours from a stylesheet that was not there yet, took a grey instead, and nothing read them again. The tests start with files that come at once. | A script that reads colours or sizes from a stylesheet waits for it, and a test holds each file back (`tests-that-hold-anywhere`, 10). |
| 2026-12-31 | Management | A release that was checked on the live site and still had a fault that visitors saw. | The answers of the server and the page in an open browser were looked at, not the picture of a first visit. | After each release the picture is looked at in WebKit too, on several first loads, each with a new browser (`runbook.md`, step 10). |
| 2026-12-31 | Management | A run of the tests that was lost because a later commit was pushed to the same branch. | A newer push cancels the older run, and it was not remembered. | Nothing is pushed to a test branch while its run is still needed; another name is free (`docs/parallel-tests.md`). |
| 2026-12-31 | Frontend | An office whose writing was blurred on a quick phone, for good. | The page lowered its own sharpness when an average of 60 pictures was slow, which a few long stops or the first second are enough for, and nothing raised it again. No test looked at how sharp the picture was after a while. | What lowers quality by itself also raises it again, judges by a middle value and not an average, and a picture at rest is always sharp. A test counts the pixels that were drawn, not only a variable. |
| 2026-12-31 | Frontend | For the third time an old picture that stayed on the screen in WebKit after the page had drawn the new one: an empty office, an old page of a list, a blurred room. | Each time the place that was found was corrected, and not the way all pictures are asked for. The page's own state said that all was well. | What comes back a third time gets one rule in one place: whatever asks for a picture, two more follow the resting one. And a test looks at the screen itself soon after the last movement, not at what the page says of itself. |
