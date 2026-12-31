---
name: privacy-in-texts
description: Use it when you write or check a sentence about what a product keeps, sends, fetches or logs, or build a choice the visitor makes (a setting, a menu, a filter). How to say exactly what happens, and how to keep a choice from being seen outside.
---

# Privacy in texts

The checks themselves are P1 to P7 and M9 in `team/checklists/accessibility-and-privacy.md`. This is how to write the
sentence, and how to build what makes it true.

## The sentence

1. **Run it first, then write.** Look at what the server receives, what the log says and what the browser keeps.
   *Why:* a sentence written from memory describes what was planned, not what runs.
2. **Name four things:** what, where to, when or how often, and for how long.
   Not "we log little", but "a visitor's address is written to the log at most once a minute for each limit".
3. **Fetching counts as well as sending.** A picture, a font or a file that is asked for tells the server something.
4. **No "never", "nothing" or "only"** unless a test holds it. Otherwise name the exception in the same sentence.
5. **The same words everywhere:** the README, the privacy page and the screen. They change in the same change as the
   code (rule 10).

## The choice

6. **A choice must not be visible from outside.** Somebody who switches on a help for weak eyes tells nobody.
   Compare the page with and without the choice: the same requests, addresses, headers and cookies, in the same order.
   *How:* what only one choice needs is fetched by every page, whatever was chosen.
7. **It is kept in the browser,** not in the address, a cookie or the log. If it has to be in the address, so that it
   can be shared, say so beside it.
8. **Reset removes it,** and the text says that too.

## What people told us

9. **Write what was wrong with the thing, not how somebody felt.** A remark about body, health, mood, family or money is
   private, also without a name: "the operator" of a public repository is one person whom others can find. Not
   how somebody felt, but what the page did: "the list jumped back to its beginning".
10. **No word-for-word quotes** of the operator or a user in a public file, a commit message or a test, unless they asked
    for it. A test branch is public too.

## Check

- Count at the server, not in the page: a browser does not report every request to the page
  (`team/skills/tests-that-hold-anywhere/SKILL.md`).
- Read each sentence and ask "how do I know?". The answer is a test or a line of code. If it is neither, the sentence goes.
- Whether the law asks for more is a question for the `legal-advisor`.
