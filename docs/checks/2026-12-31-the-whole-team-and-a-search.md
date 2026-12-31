# Release: the whole team, with key words and a search

- Kind: version
- Tests: run 53002947900 on 2cf655f

| Role | Commit | Verdict | Date |
|---|---|---|---|
| qa-tester | 2cf655f | pass | 2026-12-31 |
| code-reviewers | 2cf655f | pass | 2026-12-31 |
| usability-tester | 2cf655f | pass | 2026-12-31 |
| performance-tester | 2cf655f | pass | 2026-12-31 |
| penetration-tester | 2cf655f | pass | 2026-12-31 |
| documentation-writer | 2cf655f | pass | 2026-12-31 |
| translator | 2cf655f | pass | 2026-12-31 |
| mobile-tester | 2cf655f | pass | 2026-12-31 |
| accessibility-and-privacy | 2cf655f | pass with lows | 2026-12-31 |
| security-defender | 2cf655f | pass | 2026-12-31 |
| vulnerability-researcher | 2cf655f | pass | 2026-12-31 |
| legal-advisor | 2cf655f | pass | 2026-12-31 |

**What changed**

1. The team has 56 public roles, each with key words in both languages. The demo shows all of them, most at work at a desk of their own department.
2. The list page has a search: by name, field, task or key word, with one forgiven letter and plurals. What is typed is not sent, not stored and not logged, and it is taken out of the address. Without script `/?q=` does the same on the server.
3. A held key makes at most one step in 400 ms, on the scene and on the turn buttons, with stopped motion too. Separate presses all count.
4. Rules: what to do when an agent falls, "Look again" for waiting work, nothing flashes (checklist A20), and what somebody said about themselves is never quoted in a public text.

**Blocked and corrected.** The first candidate of this version was read by the twelve roles; six blocked it.

- **The search could keep the server busy.** One sign that unfolds into 18 letters, fifty times in an address, became about 150 words and more than a second of processor time, inside the rate limit. The penetration tester, the security defender and the vulnerability researcher found it independently. Now each word counts once and eight at most, after unfolding, in the server's rule and in the script; `/office` does not search. The dearest address the penetration tester could then build costs about 7 times a plain page (it was about 40 times).
- **A held Shift and arrow turned the view at every key repeat,** 10 to 15 flashes a second by the accessibility reader's count, also with stopped motion. It was so before this version too. Now 1 to 3.5.
- **Texts.** Word-for-word quotes of the operator and a sentence that spoke about a person and not about the thing were in new and older files; they are reworded. The pictures and the alternative text of the README showed the smaller team; all pictures were taken again.
- **This version is one commit.** Its earlier history is not in the repository.

**Left out on purpose.** The page that invites proposals from outside, its issue form and the pull request template wait as a patch until the operator has settled how proposals are handled.

**On Android:** run 53002948001 on 2cf655f, first attempt.

**Known**

- With a held plain arrow the view turns smoothly at 90 degrees a second, as before. The accessibility reader's rough count gives 4 to 5 changes of brightness a second there (windows and walls passing), and 3.5 for a held Shift and arrow. He judges it as movement and not as flashing; it is a judgement, not a measurement with a recognised tool. The next version halves that speed.
- A search of several words finds a person only when every word fits; the hint says that one word works best. In Hebrew two words still lead to the wrong person first (a name that begins with the same letters goes before a key word).
- Sideways on a phone with the keyboard open the first found name is cut by about 17 px; Enter closes the keyboard and shows the list.
- From above, upright, a tap on a figure that stands under somebody else's name opens that other person.

**By hand:** the comparison with the other project, 4 passed.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22). The speed of the search on the live service itself.
