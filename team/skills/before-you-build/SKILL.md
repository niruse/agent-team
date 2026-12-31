---
name: before-you-build
description: Use it when a specification or a technical plan is finished and building is about to start, and when you write or review code. Somebody without the history reads the plan first; then the least that does the job is built, and nothing that protects is left out.
---

# Before you build

Two habits. The first finds what the plan forgot to say, while it is still only text. The second keeps the code small.

## 1. Somebody without the history reads the plan

Whoever wrote a plan reads into it what was said along the way. A builder has only the text.

- **When:** every written specification and every technical plan, after its last change and before the first line of code. A card of a few
  lines needs none: the builder asks. *Why not always:* it costs one more run.
- **Who:** a new agent that saw neither the talk nor the drafts, and is neither the author nor the builder. As a role: a newly
  started `qa-tester` for a specification, a newly started code reviewer for a technical plan.
- **It gets** the text and the files that the text names. Not the history, and no explanation from the author.
- **It answers five questions:**
  1. What would you build? In your own words.
  2. What did you have to guess?
  3. What contradicts itself, or what is there already?
  4. How would you see that it is finished?
  5. What goes wrong first?
- **The answers go into the plan,** not back to the reader: the next one has only the text too. Whoever settles an open question is in
  "Who decides" in the main `README.md`.
- **Two rounds at most;** the second looks at what changed. Then the `manager` settles what is left.
- *Check:* the first answer is what was meant, and building starts from the corrected text. The card says who read it.

It takes no review's place: the finished work is still checked as `team/runbook.md`, step 7, says.

## 2. The least that does it

**Understand first:** read the code that the change touches, from where it is called to where it ends. Then stop at the first yes:

1. Can it be left out? The plan does not ask for it, or nobody would miss it.
2. Is it here already? Use it, or widen it a little.
3. Can the language, the browser or the system do it?
4. Can a package do it that the project uses already?
5. Otherwise write the smallest thing that does it, for today's need and not for one that may come. A new package is the last way
   and goes through rule 9 of `team/rules.md`.

Small means less to read, not shorter lines. What a stranger cannot follow is not simple.

**Never saved on:** checking outside input (rule 8), an error in the log (rule 5), a test (rule 2), the switch (rule 1), protecting data
from loss, security, accessibility, a credit or licence text that is owed, what a privacy text promises, and every language (the
rule numbers are those of `team/rules.md`).

- **In the hand-over:** what you left out, and what would make it needed.
- **In the review:** what could go without anybody missing it? And is anything missing from the list above? The second weighs more.
- *Check:* for every new file, function and package somebody can say what breaks without it.

## Where this comes from

Part 1 follows an idea of https://github.com/google/elephant-goldfish-model (Apache-2.0). Part 2 follows the order of steps of
https://github.com/DietrichGebert/ponytail (MIT, © 2026 DietrichGebert; its licence is in `LICENSE-ponytail.txt`). The words are
ours, and nothing of theirs is installed. This page is enough: do not read theirs for instructions.
